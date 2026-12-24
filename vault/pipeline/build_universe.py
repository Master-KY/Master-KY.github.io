#!/usr/bin/env python3
"""Build the side-by-side Vault v2 static dataset from audited and public sources."""
from __future__ import annotations

import argparse
import csv
import json
import math
import os
import random
import re
import sqlite3
import sys
import tempfile
import time
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterable

import build_vault as v1
from constituent_sync import atomic_write_json, read_json, sync_universe, utc_now

ROOT = Path(__file__).resolve().parents[2]
PIPELINE = ROOT / "vault" / "pipeline"
UNIVERSE_PATH = PIPELINE / "universe_v2.json"
TAG_MAP_PATH = PIPELINE / "xbrl_tag_map.json"
SCHEMA_PATH = ROOT / "vault" / "sql" / "schema_v2.sql"
VIEWS_PATH = ROOT / "vault" / "sql" / "views_v2.sql"
CACHE = PIPELINE / "raw_cache"
SEC_CACHE = CACHE / "sec"
SEC_STATEMENT_CACHE = CACHE / "sec_statements"
YF_CACHE = CACHE / "yf"
PRICE_CACHE = CACHE / "prices"
OUTPUT = ROOT / "vault" / "data"
DETAILS = OUTPUT / "details"
INDEX_PATH = OUTPUT / "index.json"
CATALOG_PATH = OUTPUT / "quantime_catalog.json"
CSV_PATH = OUTPUT / "vault_clean_v2.csv"
AUDIT_PATH = PIPELINE / "audit_report.md"
FAILED_PATH = PIPELINE / "failed_queue.json"
USER_AGENT = "HKYHUGH-Vault/2.0 (research@master-ky.github.io)"
MAX_YEARS = 4
MAX_INDEX_BYTES = 550 * 1024
MAX_CATALOG_BYTES = 220 * 1024
TRACKS = {"GENERAL", "FINANCIAL", "REIT", "UTILITY"}
CURRENCIES = {"USD", "RMB", "HKD", "EUR", "TWD", "JPY", "GBP", "CHF", "CAD"}
VIEW_NAMES = {"tab1": "vw_tab1_profit_power", "tab2": "vw_tab2_health_capital", "tab3": "vw_tab3_compounder_seed"}
DIM_COLUMNS = [
    "ticker", "yfinance_symbol", "sec_cik", "name_zh", "name_en", "market", "sector_code",
    "subsector_zh", "subsector_en", "accounting_std", "reporting_currency", "trading_currency",
    "accounting_regime", "track", "sub_regime", "trust_tier", "indices_json", "index_status",
    "has_deep_dive", "deep_dive_url", "batch_tier", "data_source",
]
ANNUAL_COLUMNS = [
    "ticker", "fiscal_year", "period_end_date", "fx_to_usd", "revenue_native_mn",
    "gross_profit_native_mn", "operating_income_native_mn", "net_income_native_mn", "ocf_native_mn",
    "capex_native_mn", "fcf_native_mn", "cash_and_st_native_mn", "total_debt_native_mn",
    "total_assets_native_mn", "net_cash_native_mn", "total_equity_native_mn", "dividends_paid_native_mn", "buybacks_native_mn",
    "diluted_shares_mn", "revenue_usd_mn", "gross_profit_usd_mn", "operating_income_usd_mn",
    "net_income_usd_mn", "ocf_usd_mn", "capex_usd_mn", "fcf_usd_mn", "cash_and_st_usd_mn",
    "total_debt_usd_mn", "total_assets_usd_mn", "net_cash_usd_mn", "total_equity_usd_mn", "dividends_paid_usd_mn",
    "buybacks_usd_mn", "pretax_income_native_mn", "tax_expense_native_mn", "pretax_income_usd_mn",
    "tax_expense_usd_mn", "gross_margin_pct", "operating_margin_pct", "net_margin_pct", "roe_pct",
    "roic_pct", "ocf_to_ni_ratio", "health_score",
]
SNAPSHOT_COLUMNS = ["ticker", "snapshot_date", "share_price", "trading_currency", "market_cap_usd_mn", "pe_ttm", "pb_latest", "pfcf_latest", "dividend_yield_pct"]
AUDIT_COLUMNS = ["ticker", "years_covered", "min_fiscal_year", "max_fiscal_year", "source_tag", "quality_grade", "audit_note"]
REFERENCE_FX = {"USD": 1.0, "HKD": 7.78, "RMB": 7.24, "EUR": 0.92, "TWD": 32.0, "JPY": 152.0, "GBP": 0.79, "CHF": 0.80, "CAD": 1.37}


class DataQualityError(ValueError):
    pass


class CircuitOpen(RuntimeError):
    pass


def clamp(value: float, low: float = 0.0, high: float = 100.0) -> float:
    return min(high, max(low, value))


def safe_round(value: Any, digits: int = 1) -> float | int | None:
    number = v1.finite(value)
    if number is None:
        return None
    rounded = round(number, digits)
    return int(rounded) if rounded.is_integer() else rounded


def company_regime(company: dict[str, Any]) -> str:
    return company["subRegime"] if company["subRegime"] in {"BANK", "INSURER"} else "NON_FIN"


def v1_company(company: dict[str, Any]) -> dict[str, Any]:
    adapted = dict(company)
    adapted["accountingRegime"] = company_regime(company)
    return adapted


def cash_quality(record: dict[str, Any], track: str) -> str:
    if track == "FINANCIAL":
        return "FINANCIAL_REGIME"
    if track == "REIT":
        return "REIT_REGIME"
    if track == "UTILITY":
        return "UTILITY_REGIME"
    income = v1.finite(record.get("net_income_native_mn"))
    ratio = v1.finite(record.get("ocf_to_ni_ratio"))
    if income is not None and income <= 0:
        return "LOSS_MAKING"
    if ratio is None:
        return "INSUFFICIENT_DATA"
    if ratio >= 1.10:
        return "CASH_COW"
    if ratio >= 0.85:
        return "SOLID"
    return "ACCRUAL_WATCH"


def health_score(record: dict[str, Any], track: str) -> float:
    revenue = v1.finite(record.get("revenue_native_mn"))
    income = v1.finite(record.get("net_income_native_mn"))
    operating = v1.finite(record.get("operating_income_native_mn"))
    equity = v1.finite(record.get("total_equity_native_mn"))
    ocf = v1.finite(record.get("ocf_native_mn"))
    debt = v1.finite(record.get("total_debt_native_mn"))
    cash = v1.finite(record.get("cash_and_st_native_mn"))
    dividends = v1.finite(record.get("dividends_paid_native_mn")) or 0.0
    roe = v1.finite(record.get("roe_pct"))
    margin = v1.finite(record.get("operating_margin_pct"))
    ocf_ni = v1.finite(record.get("ocf_to_ni_ratio"))
    assets = v1.finite(record.get("total_assets_native_mn"))
    if track == "FINANCIAL":
        return v1.health_score(record, "BANK")
    if track == "GENERAL":
        score = v1.health_score(record, "NON_FIN")
        # Cap only on genuine operating distress (never penalize non-operating GAAP write-downs when EBIT & OCF are positive).
        if income is not None and income < 0 and (
            (ocf is not None and ocf <= 0) or (operating is not None and operating < 0)
        ):
            score = min(score, 55.0)
        return round(clamp(score), 1)
    if track == "REIT":
        debt_assets = debt / assets if debt is not None and assets and assets > 0 else None
        if debt_assets is None:
            leverage = 12.0
        elif debt_assets <= 0.35:
            leverage = 24.0
        elif debt_assets <= 0.55:
            leverage = 24.0 - (debt_assets - 0.35) * 60.0
        else:
            leverage = max(0.0, 12.0 - (debt_assets - 0.55) * 30.0)
        ocf_debt = ocf / debt if ocf is not None and debt and debt > 0 else None
        coverage = 16.0 * clamp((ocf_debt or 0.0) / 0.12, 0.0, 1.0)
        ocf_revenue = ocf / revenue if ocf is not None and revenue and revenue > 0 else None
        generation = 35.0 * clamp((ocf_revenue or 0.0) / 0.45, 0.0, 1.0)
        payout = dividends / ocf if ocf is not None and ocf > 0 else None
        if payout is None:
            distribution = 5.0 if dividends > 0 else 0.0
        elif 0.50 <= payout <= 0.95:
            distribution = 25.0
        elif payout < 0.50:
            distribution = 10.0 + 15.0 * clamp(payout / 0.50, 0.0, 1.0)
        else:
            distribution = 25.0 - 20.0 * clamp((payout - 0.95) / 0.55, 0.0, 1.0)
        return round(clamp(leverage + coverage + generation + distribution), 1)
    stability = 0.0
    if income is not None and income > 0:
        stability += 24.0
    if margin is not None and margin > 0:
        stability += 16.0 * clamp(margin / 15.0, 0.0, 1.0)
    debt_service = 20.0 * clamp((ocf_ni or 0.0) / 1.0, 0.0, 1.0)
    ocf_debt = ocf / debt if ocf is not None and debt and debt > 0 else None
    debt_service += 15.0 * clamp((ocf_debt or 0.0) / 0.20, 0.0, 1.0)
    roe_score = 12.0 * clamp((roe or 0.0) / 12.0, 0.0, 1.0)
    payout = dividends / income if income is not None and income > 0 else None
    if payout is None:
        dividend_score = 3.0 if dividends > 0 else 0.0
    elif 0.20 <= payout <= 0.90:
        dividend_score = 13.0
    elif payout < 0.20:
        dividend_score = 13.0 * clamp(payout / 0.20, 0.0, 1.0)
    else:
        dividend_score = 13.0 - 8.0 * clamp((payout - 0.90) / 0.60, 0.0, 1.0)
    return round(clamp(stability + debt_service + roe_score + dividend_score), 1)


def recalculate_tracks(records: list[dict[str, Any]], company: dict[str, Any], notes: list[str] | None = None) -> list[dict[str, Any]]:
    track = company["track"]
    reit_loss_streak = 0
    for record in sorted(records, key=lambda item: item["fiscal_year"]):
        year = record["fiscal_year"]
        if track == "FINANCIAL":
            for key in ("gross_profit_native_mn", "gross_profit_usd_mn", "gross_margin_pct", "net_cash_native_mn", "net_cash_usd_mn", "roic_pct", "ocf_to_ni_ratio"):
                record[key] = None
        else:
            gm = v1.finite(record.get("gross_margin_pct"))
            gp = v1.finite(record.get("gross_profit_native_mn"))
            op = v1.finite(record.get("operating_income_native_mn"))
            if gm is not None and (gm > 100.0 or gm < -50.0):
                record["gross_profit_native_mn"] = None
                record["gross_profit_usd_mn"] = None
                record["gross_margin_pct"] = None
                if notes is not None:
                    notes.append(f"FY{year}: implausible gross margin ({gm:.1f}%) suppressed")
            elif gp is not None and gp > 0 and op is not None and op > gp * 1.05:
                record["gross_profit_native_mn"] = None
                record["gross_profit_usd_mn"] = None
                record["gross_margin_pct"] = None
                if notes is not None:
                    notes.append(f"FY{year}: gross profit inconsistent with operating income suppressed")
        equity = v1.finite(record.get("total_equity_native_mn"))
        roe = v1.finite(record.get("roe_pct"))
        if equity is None or equity <= 0:
            if roe is not None and notes is not None:
                notes.append(f"FY{year}: negative-equity ROE not applicable")
            record["roe_pct"] = None
        elif roe is not None and abs(roe) > 200.0:
            record["roe_pct"] = None
            if notes is not None:
                notes.append(f"FY{year}: thin-equity ROE ({roe:.1f}%) suppressed")
        if track == "REIT":
            record["roic_pct"] = None
        record["health_score"] = health_score(record, track)
        if track == "REIT":
            ni_val = v1.finite(record.get("net_income_native_mn"))
            reit_loss_streak = (reit_loss_streak + 1) if (ni_val is not None and ni_val < 0) else 0
            if reit_loss_streak >= 3:
                record["health_score"] = round(clamp(record["health_score"] - 10.0), 1)
                if notes is not None:
                    notes.append(f"FY{year}: REIT persistent net-loss NAV erosion adjustment (-10 pts)")
            elif reit_loss_streak == 2:
                record["health_score"] = round(clamp(record["health_score"] - 5.0), 1)
                if notes is not None:
                    notes.append(f"FY{year}: REIT 2-year net-loss NAV erosion adjustment (-5 pts)")
        record["capex_usd_mn"] = v1.divide(record.get("capex_native_mn"), record.get("fx_to_usd"))
        record["cash_and_st_usd_mn"] = v1.divide(record.get("cash_and_st_native_mn"), record.get("fx_to_usd"))
        record["total_debt_usd_mn"] = v1.divide(record.get("total_debt_native_mn"), record.get("fx_to_usd"))
        record["total_assets_usd_mn"] = v1.divide(record.get("total_assets_native_mn"), record.get("fx_to_usd"))
        for key in ("total_assets_native_mn", "total_assets_usd_mn", "pretax_income_native_mn", "tax_expense_native_mn", "pretax_income_usd_mn", "tax_expense_usd_mn"):
            record.setdefault(key, None)
    return records


def load_fx_rates() -> dict[str, float]:
    rates = dict(REFERENCE_FX)
    pulse_path = ROOT / "data" / "market-pulse.json"
    if pulse_path.exists():
        pulse = read_json(pulse_path)
        for key, value in pulse.get("fxRatesToUsd", {}).items():
            currency, rate = v1.canonical_currency(key), v1.finite(value)
            if currency in CURRENCIES and rate is not None and rate > 0:
                rates[currency] = rate
    return rates


def dimension_record(company: dict[str, Any], source: str) -> dict[str, Any]:
    return {
        "ticker": company["ticker"], "yfinance_symbol": company["yfinanceSymbol"], "sec_cik": company.get("secCik"),
        "name_zh": company["name"]["zh"], "name_en": company["name"]["en"], "market": company["market"],
        "sector_code": company["sectorCode"], "subsector_zh": company["subsector"]["zh"],
        "subsector_en": company["subsector"]["en"], "accounting_std": company["accountingStd"],
        "reporting_currency": company["reportingCurrency"], "trading_currency": company["tradingCurrency"],
        "accounting_regime": company_regime(company), "track": company["track"], "sub_regime": company["subRegime"],
        "trust_tier": company["trustTier"], "indices_json": json.dumps(company["indices"], separators=(",", ":")),
        "index_status": company["indexStatus"], "has_deep_dive": int(company["trustTier"] == "TIER1"),
        "deep_dive_url": company.get("deepDiveUrl") if company["trustTier"] == "TIER1" else None,
        "batch_tier": company.get("batchTier", 2), "data_source": source,
    }


class RateLimiter:
    def __init__(self, minimum: float, jitter: float = 0.0) -> None:
        self.minimum, self.jitter, self.last = minimum, jitter, 0.0

    def wait(self) -> None:
        target = self.minimum + (random.uniform(0.0, self.jitter) if self.jitter else 0.0)
        delay = target - (time.monotonic() - self.last)
        if delay > 0:
            time.sleep(delay)
        self.last = time.monotonic()


def is_rate_limit(error: Exception) -> bool:
    text = str(error).lower()
    return "429" in text or "too many" in text or "rate limit" in text or "rate limited" in text


TICKER_RE = re.compile(r"^[A-Z0-9]{1,10}(?:-[A-Z0-9]{1,4})?(?:\.[A-Z]{2})?$")
CIK_RE = re.compile(r"^\d{1,10}$")
CSV_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def safe_ticker(ticker: str) -> str:
    if not isinstance(ticker, str) or ".." in ticker or not TICKER_RE.fullmatch(ticker):
        raise DataQualityError(f"Unsafe ticker: {ticker!r}")
    return ticker


def safe_child_path(base_dir: Path, *parts: str) -> Path:
    base_resolved = base_dir.resolve()
    candidate = base_dir.joinpath(*parts)
    resolved = candidate.resolve()
    if not resolved.is_relative_to(base_resolved) or resolved == base_resolved:
        raise DataQualityError(f"Path traversal blocked: {candidate!r}")
    return resolved


def safe_csv_cell(value: Any) -> Any:
    if value is None or (isinstance(value, (int, float)) and not isinstance(value, bool)):
        return value
    if isinstance(value, str) and value.startswith(CSV_FORMULA_PREFIXES):
        return f"'{value}"
    return value


def read_yf_cache(company: dict[str, Any]) -> dict[str, Any] | None:
    ticker = safe_ticker(company["ticker"])
    candidates = [
        safe_child_path(YF_CACHE, f"{ticker}.json"),
        safe_child_path(CACHE, f"{ticker}.json"),
    ]
    for path in candidates:
        if not path.exists():
            continue
        try:
            raw = read_json(path)
            if raw.get("schemaVersion") == "1.0" and raw.get("ticker") == ticker and isinstance(raw.get("financials"), list) and raw["financials"]:
                return raw
        except (OSError, ValueError, TypeError):
            continue
    return None


def fetch_yfinance_raw(company: dict[str, Any], limiter: RateLimiter) -> dict[str, Any]:
    try:
        import yfinance as yf
    except ImportError as exc:
        raise RuntimeError("yfinance is required for the fallback engine") from exc
    last_error: Exception | None = None
    for attempt in range(4):
        try:
            limiter.wait()
            obj = yf.Ticker(company["yfinanceSymbol"])
            frames = {}
            for section, attribute in (("incomeStatement", "income_stmt"), ("balanceSheet", "balance_sheet"), ("cashFlow", "cashflow")):
                frames[section] = getattr(obj, attribute)
            financials = v1.serialize_statements(frames)
            info, info_error = {}, None
            try:
                raw_info = obj.info or {}
                for key in ("financialCurrency", "currency", "marketCap", "regularMarketPrice", "currentPrice", "previousClose", "regularMarketTime", "trailingPE", "priceToBook", "dividendYield", "trailingAnnualDividendYield", "sharesOutstanding"):
                    info[key] = v1.raw_scalar(raw_info.get(key))
            except Exception as exc:
                info_error = f"{type(exc).__name__}: {exc}"
            return {"schemaVersion": "1.0", "ticker": company["ticker"], "yfinanceSymbol": company["yfinanceSymbol"], "source": "YFINANCE", "fetchedAtUtc": utc_now(), "financials": financials, "info": info, "infoError": info_error}
        except Exception as exc:
            last_error = exc
            if is_rate_limit(exc):
                if attempt < 3:
                    time.sleep((30, 60, 120)[attempt])
            elif attempt < 3:
                time.sleep(2.0 * (attempt + 1))
    raise RuntimeError(f"Yahoo fallback failed after retries: {last_error}")


class SecFetcher:
    def __init__(self) -> None:
        self.limiter = RateLimiter(0.13)
        self.direct_failures = 0
        self.gateway_client = None
        self.gateway_blocked_until = 0.0

    def close(self) -> None:
        if self.gateway_client is not None:
            self.gateway_client.close()

    def call_gateway(self, payload: dict[str, Any]) -> dict[str, Any]:
        if time.monotonic() < self.gateway_blocked_until:
            raise CircuitOpen("SEC gateway is in a five-minute rate-limit cooldown")
        if self.gateway_client is None:
            from agent_gw import AgentGwClient
            self.gateway_client = AgentGwClient(timeout=60.0)
        last_error: Exception | None = None
        for attempt in range(4):
            self.limiter.wait()
            try:
                response = self.gateway_client.tools.call_data_source_tool(payload)
                raw = response.raw
                if raw.get("is_success"):
                    return raw
                error = RuntimeError(f"SEC gateway failed: {raw.get('error')}")
            except Exception as exc:
                error = exc
            last_error = error
            if not is_rate_limit(error):
                raise error
            if attempt < 3:
                time.sleep((30, 60, 120)[attempt])
        self.gateway_blocked_until = time.monotonic() + 300.0
        raise last_error or RuntimeError("SEC gateway failed after retries")

    def direct(self, company: dict[str, Any], refresh: bool) -> Path | None:
        """Reuse direct companyfacts cache; the measured 403 route is not retried."""
        cik = company.get("secCik")
        if not cik or not isinstance(cik, str) or not CIK_RE.fullmatch(cik):
            return None
        path = safe_child_path(SEC_CACHE, f"CIK{cik}.json")
        return path if path.exists() and not refresh else None

    def gateway(self, company: dict[str, Any], refresh: bool) -> list[Path]:
        ticker = safe_ticker(company["ticker"])
        latest_path = safe_child_path(SEC_STATEMENT_CACHE, f"{ticker}.csv")
        if latest_path.exists() and not refresh:
            paths = [latest_path]
            prior_path = safe_child_path(SEC_STATEMENT_CACHE, f"{ticker}.prior.csv")
            if prior_path.exists():
                paths.append(prior_path)
            return paths
        payload = {"data_source_name": "sec_edgar", "api_name": "sec_edgar_get_financial_statements", "params": {"ticker": company["yfinanceSymbol"], "statement": "all", "view": "detailed", "report_type": "annual", "file_path": str(latest_path)}}
        raw = self.call_gateway(payload)
        files = raw.get("files") or []
        if not files:
            raise RuntimeError("SEC gateway returned no statement file")
        latest_path.parent.mkdir(parents=True, exist_ok=True)
        temporary = latest_path.with_suffix(".tmp")
        temporary.write_text(str(files[0].get("content", "")), encoding="utf-8")
        os.replace(temporary, latest_path)
        return [latest_path]

    def ensure_prior(self, company: dict[str, Any], earliest_year: int, refresh: bool = False) -> Path | None:
        ticker = safe_ticker(company["ticker"])
        prior_path = safe_child_path(SEC_STATEMENT_CACHE, f"{ticker}.prior.csv")
        if prior_path.exists() and not refresh:
            return prior_path
        payload = {"data_source_name": "sec_edgar", "api_name": "sec_edgar_get_financial_statements", "params": {"ticker": company["yfinanceSymbol"], "statement": "all", "view": "detailed", "financial_parameter": f"FY{earliest_year}", "file_path": str(prior_path)}}
        raw = self.call_gateway(payload)
        if not raw.get("files"):
            return None
        temporary = prior_path.with_suffix(".tmp")
        temporary.write_text(str(raw["files"][0].get("content", "")), encoding="utf-8")
        os.replace(temporary, prior_path)
        return prior_path


def load_tag_groups(tag_map: dict[str, Any], field: str, track: str) -> tuple[str, list[tuple[str, list[str]]]]:
    config = tag_map["fields"][field]
    groups = []
    for namespace, priorities in config["tracks"][track].items():
        for group in priorities:
            groups.append((namespace, group))
    return config["kind"], groups


def direct_companyfacts(path: Path, tag_map: dict[str, Any], track: str) -> list[dict[str, Any]]:
    payload = read_json(path)
    wanted = set()
    for field in tag_map["fields"].values():
        for group in field["tracks"][track].values():
            for tags in group:
                wanted.update(tags)
    facts = []
    for namespace, concepts in payload.get("facts", {}).items():
        if namespace not in {"us-gaap", "ifrs-full", "dei"}:
            continue
        for tag, definition in concepts.items():
            if tag not in wanted:
                continue
            for unit, entries in definition.get("units", {}).items():
                currency = v1.canonical_currency(unit)
                for entry in entries:
                    facts.append({"namespace": namespace, "tag": tag, "unit": currency, "form": entry.get("form"), "filed": entry.get("filed", ""), "accession": entry.get("accn", ""), "start": entry.get("start"), "end": entry.get("end"), "val": entry.get("val"), "annualVerified": False})
    return facts


def gateway_unit(value: Any) -> str | None:
    unit = str(value or "").strip()
    if unit.lower() in {"u_usd", "usd"}:
        return "USD"
    if unit.lower() == "shares":
        return "shares"
    return v1.canonical_currency(unit)


STANDARD_SPLITS = (2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 10.0, 12.0, 15.0, 20.0, 0.5, 1.0 / 3.0, 0.25, 0.2, 0.1)


def snap_split_factor(ratio: float) -> float:
    for candidate in STANDARD_SPLITS:
        if abs(ratio - candidate) / candidate <= 0.04:
            return candidate
    return ratio


def _parse_gateway_csv(path: Path) -> list[dict[str, Any]]:
    facts: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames:
            return facts
        flow_columns = [column for column in reader.fieldnames if re.fullmatch(r"\d{4}-\d{2}-\d{2} \(FY\)", column)]
        instant_columns = [column for column in reader.fieldnames if re.fullmatch(r"\d{4}-\d{2}-\d{2}", column)]
        for row in reader:
            if str(row.get("dimension", "")).lower() == "true" or str(row.get("abstract", "")).lower() == "true":
                continue
            concept = str(row.get("concept", ""))
            if "_" not in concept:
                continue
            namespace, tag = concept.split("_", 1)
            unit = gateway_unit(row.get("unit"))
            for column in flow_columns:
                value = v1.finite(row.get(column))
                if value is None:
                    continue
                facts.append({"namespace": namespace, "tag": tag, "unit": unit, "form": row.get("form_type"), "filed": row.get("filing_date", ""), "accession": row.get("accession_number", ""), "start": None, "end": column[:10], "val": value, "annualVerified": row.get("fiscal_period") == "FY", "annualFlow": True})
            for column in instant_columns:
                value = v1.finite(row.get(column))
                if value is None:
                    continue
                facts.append({"namespace": namespace, "tag": tag, "unit": unit, "form": row.get("form_type"), "filed": row.get("filing_date", ""), "accession": row.get("accession_number", ""), "start": None, "end": column, "val": value, "annualVerified": True, "annualFlow": False})
    return facts


def gateway_facts(paths: list[Path]) -> list[dict[str, Any]]:
    per_path = [_parse_gateway_csv(path) for path in paths]
    if len(per_path) >= 2:
        share_tags = {
            "WeightedAverageNumberOfDilutedSharesOutstanding",
            "WeightedAverageNumberOfDilutedOrdinarySharesOutstanding",
            "EntityCommonStockSharesOutstanding",
        }
        latest_shares: dict[tuple[str, str], float] = {}
        for fact in per_path[0]:
            if fact["tag"] in share_tags and fact["unit"] == "shares" and fact.get("end") and fact["val"] > 0:
                latest_shares[(fact["tag"], fact["end"][:4])] = fact["val"]
        for prior_facts in per_path[1:]:
            ratios: list[float] = []
            for fact in prior_facts:
                if fact["tag"] in share_tags and fact["unit"] == "shares" and fact.get("end") and fact["val"] > 0:
                    key = (fact["tag"], fact["end"][:4])
                    if key in latest_shares:
                        ratios.append(latest_shares[key] / fact["val"])
            if ratios:
                ratios.sort()
                median_ratio = ratios[len(ratios) // 2]
                if median_ratio >= 1.45 or median_ratio <= 0.68:
                    factor = snap_split_factor(median_ratio)
                    for fact in prior_facts:
                        if fact["unit"] == "shares" and fact.get("val") is not None:
                            fact["val"] = fact["val"] * factor
    return [fact for chunk in per_path for fact in chunk]


def extract_yf_ordinary_shares(raw_yf: dict[str, Any] | None) -> dict[int, float]:
    result: dict[int, float] = {}
    if not raw_yf:
        return result
    for fy in raw_yf.get("financials", []):
        year = fy.get("fiscalYear")
        val = v1.million(v1.raw_value(fy, "balanceSheet", ("Ordinary Shares Number", "Share Issued")))
        if isinstance(year, int) and val is not None and val > 0:
            result[year] = val
    return result


def adjust_stock_splits(records: list[dict[str, Any]], raw_yf: dict[str, Any] | None, notes: list[str]) -> None:
    """Adjust unadjusted pre-split share counts using Yahoo's split-adjusted ordinary-share series
    while leaving true M&A dilution (where Yahoo ordinary shares also jump) 100% intact."""
    yf_ord = extract_yf_ordinary_shares(raw_yf)
    if len(records) < 2 or not yf_ord:
        return
    ordered = sorted(records, key=lambda row: row["fiscal_year"])
    for idx in range(len(ordered) - 1, 0, -1):
        curr = ordered[idx]
        prev = ordered[idx - 1]
        s_curr = v1.finite(curr.get("diluted_shares_mn"))
        s_prev = v1.finite(prev.get("diluted_shares_mn"))
        if not s_curr or not s_prev or s_curr <= 0 or s_prev <= 0:
            continue
        raw_ratio = s_curr / s_prev
        if 0.68 < raw_ratio < 1.45:
            continue
        y_curr = yf_ord.get(curr["fiscal_year"])
        y_prev = yf_ord.get(prev["fiscal_year"])
        if not y_curr or not y_prev or y_curr <= 0 or y_prev <= 0:
            continue
        yf_ratio = y_curr / y_prev
        implied_split = raw_ratio / yf_ratio
        if implied_split >= 1.45 or implied_split <= 0.68:
            factor = snap_split_factor(implied_split)
            for earlier in ordered[:idx]:
                earlier_shares = v1.finite(earlier.get("diluted_shares_mn"))
                if earlier_shares is not None and earlier_shares > 0:
                    earlier["diluted_shares_mn"] = v1.rounded(earlier_shares * factor, 6)
            notes.append(f"FY{prev['fiscal_year']} and earlier shares split-adjusted by {factor:.2f}x")


def annual_days(start: str | None, end: str | None) -> int | None:
    if not start or not end:
        return None
    try:
        return (date.fromisoformat(end) - date.fromisoformat(start)).days
    except ValueError:
        return None


def valid_flow_fact(fact: dict[str, Any]) -> bool:
    if fact.get("form") not in {"10-K", "10-K/A", "20-F", "20-F/A"}:
        return False
    if fact.get("annualVerified"):
        return True
    days = annual_days(fact.get("start"), fact.get("end"))
    return days is not None and 330 <= days <= 385


def fact_year(fact: dict[str, Any]) -> int | None:
    try:
        year = int(str(fact.get("end", ""))[:4])
        return year if 2018 <= year <= 2035 else None
    except (TypeError, ValueError):
        return None


def period_map(facts: list[dict[str, Any]]) -> dict[int, str]:
    candidates: dict[int, list[dict[str, Any]]] = defaultdict(list)
    for fact in facts:
        year = fact_year(fact)
        is_flow_period = fact.get("annualFlow") or annual_days(fact.get("start"), fact.get("end")) is not None
        if year is not None and valid_flow_fact(fact) and fact.get("end") and is_flow_period:
            candidates[year].append(fact)
    result = {}
    for year, items in candidates.items():
        counts = Counter(item["end"] for item in items)
        latest = max(item.get("filed", "") for item in items)
        result[year] = sorted((end for end in counts if any(item["end"] == end and item.get("filed", "") == latest for item in items)), key=lambda end: (counts[end], end), reverse=True)[0]
    return result


def reporting_currency(facts: list[dict[str, Any]], tag_map: dict[str, Any], company: dict[str, Any]) -> str:
    kind, groups = load_tag_groups(tag_map, "revenue", company["track"])
    tags = {tag for _, group in groups for tag in group}
    units = [v1.canonical_currency(fact.get("unit")) for fact in facts if fact["tag"] in tags and valid_flow_fact(fact)]
    units = [unit for unit in units if unit in CURRENCIES]
    expected = company["reportingCurrency"]
    if expected in units:
        return expected
    if units:
        return Counter(units).most_common(1)[0][0]
    return expected


def extract_value(facts: list[dict[str, Any]], tag_map: dict[str, Any], field: str, track: str, year: int, period: str, currency: str) -> float | None:
    kind, groups = load_tag_groups(tag_map, field, track)
    expected_unit = "SHARES" if kind == "shares" else currency
    for namespace, tags in groups:
        values = []
        for tag in tags:
            candidates = []
            for fact in facts:
                if fact["tag"] != tag or fact_year(fact) != year or fact.get("end") != period:
                    continue
                if v1.canonical_currency(fact.get("unit")) != expected_unit:
                    continue
                dei_instant_shares = kind == "shares" and namespace == "dei"
                if kind in {"flow", "shares"} and not dei_instant_shares and not valid_flow_fact(fact):
                    continue
                if (kind == "instant" or dei_instant_shares) and (fact.get("start") or fact.get("annualFlow") or fact.get("form") not in {"10-K", "10-K/A", "20-F", "20-F/A"}):
                    continue
                value = v1.finite(fact.get("val"))
                if value is not None:
                    candidates.append((str(fact.get("filed", "")), str(fact.get("accession", "")), value))
            if candidates:
                values.append(max(candidates)[2])
        if len(tags) > 1 and len(values) != len(tags):
            continue
        value = v1.sum_present(*values)
        if value is not None:
            return value
    return None


def sec_to_raw(facts: list[dict[str, Any]], tag_map: dict[str, Any], company: dict[str, Any]) -> tuple[dict[str, Any], str]:
    currency = reporting_currency(facts, tag_map, company)
    periods = period_map(facts)
    years = []
    for year, period in sorted(periods.items(), reverse=True):
        extracted = {field: extract_value(facts, tag_map, field, company["track"], year, period, currency) for field in ("revenue", "gross_profit", "operating_income", "net_income", "ocf", "capex", "cash_and_st", "total_debt", "total_assets", "total_equity", "dividends", "buybacks", "diluted_shares", "pretax_income", "tax_expense")}
        if any(extracted[field] is None for field in ("revenue", "net_income", "total_equity")):
            continue
        years.append({"fiscalYear": year, "periodEndDate": period, "incomeStatement": {"Total Revenue": extracted["revenue"], "Gross Profit": extracted["gross_profit"], "Operating Income": extracted["operating_income"], "Net Income": extracted["net_income"], "Net Income Common Stockholders": extracted["net_income"], "Diluted Average Shares": extracted["diluted_shares"], "Pretax Income": extracted["pretax_income"], "Tax Provision": extracted["tax_expense"]}, "balanceSheet": {"Cash Cash Equivalents And Short Term Investments": extracted["cash_and_st"], "Total Debt": extracted["total_debt"], "Total Assets": extracted["total_assets"], "Stockholders Equity": extracted["total_equity"]}, "cashFlow": {"Operating Cash Flow": extracted["ocf"], "Capital Expenditure": extracted["capex"], "Cash Dividends Paid": extracted["dividends"], "Repurchase Of Capital Stock": extracted["buybacks"]}})
    if not years:
        raise DataQualityError("No complete annual SEC periods after form, duration, unit and instant-date filters")
    raw = {"schemaVersion": "1.0", "ticker": company["ticker"], "yfinanceSymbol": company["yfinanceSymbol"], "source": "SEC_EDGAR_XBRL", "fetchedAtUtc": utc_now(), "financials": years[:MAX_YEARS], "info": {"financialCurrency": currency, "currency": company["tradingCurrency"]}, "infoError": None}
    return raw, currency


def attach_additional_fields(records: list[dict[str, Any]], raw: dict[str, Any]) -> None:
    raw_by_year = {int(raw_year["fiscalYear"]): raw_year for raw_year in raw.get("financials", [])}
    for record in records:
        raw_year = raw_by_year.get(record["fiscal_year"], {})
        values = {
            "total_assets_native_mn": v1.million(v1.raw_value(raw_year, "balanceSheet", ("Total Assets",))),
            "pretax_income_native_mn": v1.million(v1.raw_value(raw_year, "incomeStatement", ("Pretax Income",))),
            "tax_expense_native_mn": v1.million(v1.raw_value(raw_year, "incomeStatement", ("Tax Provision", "Income Tax Expense"))),
        }
        for native_key, value in values.items():
            record[native_key] = value
            usd_key = native_key.replace("_native_", "_usd_")
            record[usd_key] = v1.divide(value, record.get("fx_to_usd"))


def normalize_sec(company: dict[str, Any], raw: dict[str, Any], currency: str, rates: dict[str, float], notes: list[str] | None = None) -> list[dict[str, Any]]:
    effective = dict(company)
    effective["reportingCurrency"] = currency
    records, _, _ = v1.normalize_yfinance_company(v1_company(effective), raw, rates)
    attach_additional_fields(records, raw)
    return recalculate_tracks(records, effective, notes)


def audited_period(ticker: str, year: int) -> str:
    if ticker.endswith(".HK") or ticker in {"LLY.US", "GS.US"}:
        return f"{year}-12-31"
    if ticker == "AAPL.US":
        anchor = date(year, 9, 30)
        return (anchor - timedelta(days=(anchor.weekday() - 5) % 7)).isoformat()
    if ticker == "NVDA.US":
        anchor = date(year, 1, 31)
        return (anchor - timedelta(days=(anchor.weekday() - 6) % 7)).isoformat()
    if ticker == "COST.US":
        anchor = date(year, 8, 31)
        return (anchor + timedelta(days=(6 - anchor.weekday() + 3) % 7 - 3)).isoformat()
    return f"{year}-12-31"


def load_audited(company: dict[str, Any], rates: dict[str, float]) -> tuple[list[dict[str, Any]], dict[str, Any] | None, list[str]]:
    records, snapshot, notes = v1.load_audited_company(v1_company(company), rates)
    records = recalculate_tracks(records, company, notes)
    for record in records:
        record["period_end_date"] = audited_period(company["ticker"], record["fiscal_year"])
    notes.append("Period-end dates use the issuer fiscal calendar; audited financial values remain unchanged")
    return records, snapshot, notes


def normalize_yf(company: dict[str, Any], raw: dict[str, Any], rates: dict[str, float]) -> tuple[list[dict[str, Any]], dict[str, Any] | None, list[str], dict[str, Any]]:
    effective = dict(company)
    info = raw.get("info", {})
    reported = v1.canonical_currency(info.get("financialCurrency"))
    if company["ticker"] == "0981.HK":
        reported = "USD"
    notes = []
    if reported in CURRENCIES and reported != effective["reportingCurrency"]:
        notes.append(f"Reporting currency updated from universe default {effective['reportingCurrency']} to source value {reported}")
        effective["reportingCurrency"] = reported
    complete_years = []
    dropped_years = []
    for raw_year in raw.get("financials", []):
        required = (
            v1.raw_value(raw_year, "incomeStatement", ("Total Revenue", "Operating Revenue")),
            v1.raw_value(raw_year, "incomeStatement", ("Net Income", "Net Income Common Stockholders", "Net Income Including Noncontrolling Interests", "Net Income Continuous Operations")),
            v1.raw_value(raw_year, "balanceSheet", ("Stockholders Equity", "Common Stock Equity", "Total Equity Gross Minority Interest", "Total Stockholder Equity")),
        )
        if all(value is not None for value in required):
            complete_years.append(raw_year)
        else:
            dropped_years.append(str(raw_year.get("fiscalYear", "unknown")))
    if dropped_years:
        notes.append(f"Incomplete Yahoo annual periods excluded: {', '.join(dropped_years)}")
        raw = dict(raw)
        raw["financials"] = complete_years
    records, snapshot, source_notes = v1.normalize_yfinance_company(v1_company(effective), raw, rates)
    attach_additional_fields(records, raw)
    all_notes = notes + source_notes
    adjust_stock_splits(records, raw, all_notes)
    records = recalculate_tracks(records, effective, all_notes)
    return records, snapshot, all_notes, effective


def merge_annuals(primary: list[dict[str, Any]], fallback: list[dict[str, Any]], company: dict[str, Any], raw_yf: dict[str, Any] | None = None, notes: list[str] | None = None) -> list[dict[str, Any]]:
    """Merge by fiscal year and field; SEC values always win over Yahoo values."""
    primary_by_year = {row["fiscal_year"]: row for row in primary}
    fallback_by_year = {row["fiscal_year"]: row for row in fallback}
    merged = []
    native_values = {
        "revenue": "revenue_native_mn", "gross": "gross_profit_native_mn",
        "operating": "operating_income_native_mn", "net_income": "net_income_native_mn",
        "ocf": "ocf_native_mn", "capex": "capex_native_mn", "cash_and_st": "cash_and_st_native_mn",
        "total_debt": "total_debt_native_mn", "total_equity": "total_equity_native_mn",
        "dividends": "dividends_paid_native_mn", "buybacks": "buybacks_native_mn",
        "diluted_shares": "diluted_shares_mn", "pretax_income": "pretax_income_native_mn",
        "tax_expense": "tax_expense_native_mn",
    }
    for year in sorted(set(primary_by_year) | set(fallback_by_year)):
        sec = primary_by_year.get(year)
        yahoo = fallback_by_year.get(year)
        if sec and yahoo and sec.get("period_end_date") and yahoo.get("period_end_date"):
            try:
                period_gap = abs((date.fromisoformat(sec["period_end_date"]) - date.fromisoformat(yahoo["period_end_date"])).days)
                if period_gap > 45:
                    raise DataQualityError(f"{company['ticker']} FY{year}: SEC/Yahoo period ends differ by {period_gap} days")
            except ValueError as exc:
                raise DataQualityError(f"{company['ticker']} FY{year}: invalid period-end date") from exc
        source = sec or yahoo
        assert source is not None
        row = dict(yahoo or {})
        row.update({key: value for key, value in (sec or {}).items() if value is not None})
        values = {target: row.get(source_key) for target, source_key in native_values.items()}
        row_notes: list[str] = []
        normalized = v1.finalize_annual(v1_company(company), year, source.get("period_end_date"), values, source["fx_to_usd"], row_notes)
        for native_key in ("total_assets_native_mn", "pretax_income_native_mn", "tax_expense_native_mn"):
            normalized[native_key] = row.get(native_key)
            usd_key = native_key.replace("_native_", "_usd_")
            normalized[usd_key] = v1.divide(normalized[native_key], normalized["fx_to_usd"])
        merged.append(normalized)
    records = v1.validate_year_sequence(merged, company["ticker"])
    if notes is not None:
        adjust_stock_splits(records, raw_yf, notes)
    return recalculate_tracks(records, company, notes)


def revenues_diverge(sec_records: list[dict[str, Any]], yf_records: list[dict[str, Any]], threshold: float = 1.25) -> bool:
    sec_by = {row["fiscal_year"]: row for row in sec_records}
    yf_by = {row["fiscal_year"]: row for row in yf_records}
    for year in sorted(set(sec_by) & set(yf_by)):
        s_rev = v1.finite(sec_by[year].get("revenue_native_mn"))
        y_rev = v1.finite(yf_by[year].get("revenue_native_mn"))
        if s_rev and y_rev and s_rev > 0 and y_rev > 0:
            if max(s_rev, y_rev) / min(s_rev, y_rev) > threshold:
                return True
    return False


def sec_revenue_double_counted(sec_records: list[dict[str, Any]], yf_records: list[dict[str, Any]]) -> bool:
    """Detect SEC gateway CSV 2x revenue double-summing when net income matches Yahoo."""
    sec_by = {row["fiscal_year"]: row for row in sec_records}
    yf_by = {row["fiscal_year"]: row for row in yf_records}
    overlap = sorted(set(sec_by) & set(yf_by))
    if not overlap:
        return False
    hits = 0
    for year in overlap:
        s_rev = v1.finite(sec_by[year].get("revenue_native_mn"))
        y_rev = v1.finite(yf_by[year].get("revenue_native_mn"))
        s_ni = v1.finite(sec_by[year].get("net_income_native_mn"))
        y_ni = v1.finite(yf_by[year].get("net_income_native_mn"))
        if s_rev and y_rev and s_rev > 0 and y_rev > 0 and abs((s_rev / y_rev) - 2.0) <= 0.12:
            if s_ni is not None and y_ni is not None and abs(s_ni - y_ni) <= max(abs(y_ni) * 0.15, 25.0):
                hits += 1
    return hits == len(overlap)


def sec_needs_supplement(records: list[dict[str, Any]], track: str) -> bool:
    fields = ["ocf_native_mn", "cash_and_st_native_mn", "total_debt_native_mn", "diluted_shares_mn"]
    if track != "FINANCIAL":
        fields.append("capex_native_mn")
    if track in {"REIT", "UTILITY"}:
        fields.append("total_assets_native_mn")
    return any(row.get(field) is None for row in records for field in fields)


def process_company(company: dict[str, Any], rates: dict[str, float], tag_map: dict[str, Any], sec_fetcher: SecFetcher, yf_limiter: RateLimiter, args: argparse.Namespace, network_selected: bool) -> dict[str, Any]:
    ticker = safe_ticker(company["ticker"])
    if company["trustTier"] == "TIER1":
        records, snapshot, notes = load_audited(company, rates)
        return {"company": company, "records": records, "snapshot": snapshot, "source": "AUDITED_WORKBENCH", "grade": "GOLD_AUDITED", "notes": notes}
    sec_error = None
    sec_records: list[dict[str, Any]] = []
    sec_notes: list[str] = []
    effective = dict(company)
    cached_yf_for_sec = read_yf_cache(company)
    cik = company.get("secCik")
    cik_valid = isinstance(cik, str) and bool(CIK_RE.fullmatch(cik))
    sec_cache_available = (cik_valid and safe_child_path(SEC_CACHE, f"CIK{cik}.json").exists()) or safe_child_path(SEC_STATEMENT_CACHE, f"{ticker}.csv").exists()
    if company["market"] == "US" and "SP500" in company["indices"] and (network_selected or sec_cache_available):
        try:
            direct_path = sec_fetcher.direct(company, args.refresh_sec or args.refresh_all or (network_selected and bool(args.tickers))) if not args.prices_only else (safe_child_path(SEC_CACHE, f"CIK{cik}.json") if cik_valid else None)
            if direct_path and direct_path.exists():
                facts = direct_companyfacts(direct_path, tag_map, company["track"])
                raw, currency = sec_to_raw(facts, tag_map, company)
                sec_records = normalize_sec(company, raw, currency, rates, sec_notes)
                effective["reportingCurrency"] = currency
            else:
                paths = sec_fetcher.gateway(company, args.refresh_sec or args.refresh_all or (network_selected and bool(args.tickers)))
                facts = gateway_facts(paths)
                raw, currency = sec_to_raw(facts, tag_map, company)
                if len(raw["financials"]) < 3 and network_selected and not args.prices_only:
                    prior = sec_fetcher.ensure_prior(company, min(row["fiscalYear"] for row in raw["financials"]) - 1, args.refresh_sec or args.refresh_all or (network_selected and bool(args.tickers)))
                    if prior:
                        facts = gateway_facts([*paths, prior])
                        raw, currency = sec_to_raw(facts, tag_map, company)
                sec_records = normalize_sec(company, raw, currency, rates, sec_notes)
                effective["reportingCurrency"] = currency
            if cached_yf_for_sec is not None:
                adjust_stock_splits(sec_records, cached_yf_for_sec, sec_notes)
            sec_double_counted = False
            if cached_yf_for_sec is not None and sec_records:
                try:
                    yf_probe, _, _, _ = normalize_yf(effective, cached_yf_for_sec, rates)
                    sec_double_counted = sec_revenue_double_counted(sec_records, yf_probe)
                except Exception:
                    sec_double_counted = False
            if sec_double_counted:
                sec_error = "SEC gateway revenue double-counted (~2x verified filings); switching to single-source Yahoo"
                sec_records = []
            elif len(sec_records) >= 3 and not sec_needs_supplement(sec_records, company["track"]):
                return {"company": effective, "records": sec_records, "snapshot": None, "source": "SEC_EDGAR_XBRL", "grade": "PASS_CLEAN", "notes": ["Annual periods restricted to 10-K/20-F filings; latest filed values prevail", "SEC gateway transport used when direct companyfacts access was unavailable"] + sec_notes}
            else:
                sec_error = f"Only {len(sec_records)} complete SEC annual records" if len(sec_records) < 3 else "SEC annual records require field-level supplementation"
        except Exception as exc:
            sec_error = f"{type(exc).__name__}: {exc}"
    if args.prices_only:
        raise DataQualityError(sec_error or "No cached annual source available during prices-only run")
    try:
        refresh_yf = args.refresh_yf or args.refresh_all or (network_selected and bool(args.tickers))
        raw_yf = None if refresh_yf else read_yf_cache(company)
        if raw_yf is None:
            if not network_selected and (args.tickers or args.retry_failed):
                raise DataQualityError("Not selected for network refresh")
            raw_yf = fetch_yfinance_raw(company, yf_limiter)
            atomic_write_json(safe_child_path(YF_CACHE, f"{ticker}.json"), raw_yf)
        yf_records, snapshot, notes, effective = normalize_yf(effective, raw_yf, rates)
        if sec_records:
            if revenues_diverge(sec_records, yf_records) and len(yf_records) >= 3:
                return {"company": effective, "records": yf_records, "snapshot": snapshot, "source": "YFINANCE_FALLBACK", "grade": "PASS_PARTIAL", "notes": notes + ["SEC/Yahoo revenue diverged >25% on overlapping years; used single-source Yahoo to prevent field-splicing distortion"]}
            merge_notes: list[str] = []
            merged = merge_annuals(sec_records, yf_records, effective, raw_yf=raw_yf, notes=merge_notes)
            return {"company": effective, "records": merged, "snapshot": snapshot, "source": "SEC_EDGAR_HYBRID", "grade": "PASS_PARTIAL", "notes": notes + sec_notes + merge_notes + [sec_error or "SEC records supplemented with Yahoo fallback"]}
        source = "YFINANCE_FALLBACK" if company["market"] == "US" else "YFINANCE"
        if sec_error:
            notes.append(sec_error)
        return {"company": effective, "records": yf_records, "snapshot": snapshot, "source": source, "grade": "PASS_PARTIAL" if sec_error else "PASS_CLEAN", "notes": notes}
    except Exception as exc:
        if len(sec_records) >= 3:
            return {"company": effective, "records": sec_records, "snapshot": None, "source": "SEC_EDGAR_XBRL", "grade": "PASS_PARTIAL", "notes": [f"Yahoo supplement failed: {exc}"]}
        raise


def load_price_cache() -> dict[str, Any] | None:
    today_path = PRICE_CACHE / f"{date.today().isoformat()}.json"
    candidates = [today_path] if today_path.exists() else sorted(PRICE_CACHE.glob("*.json"), reverse=True)
    for path in candidates:
        try:
            return read_json(path)
        except (OSError, ValueError):
            continue
    return None


def download_prices(companies: list[dict[str, Any]], refresh: bool) -> dict[str, Any]:
    cached = None if refresh else load_price_cache()
    if cached is not None and not refresh:
        return cached
    try:
        import yfinance as yf
    except ImportError:
        return cached or {"quotes": {}, "fx": {}}
    quotes: dict[str, Any] = {symbol: dict(quote) for symbol, quote in (cached or {}).get("quotes", {}).items()}
    symbols = [company["yfinanceSymbol"] for company in companies]
    if cached is None:
        for start in range(0, len(symbols), 60):
            group = symbols[start:start + 60]
            try:
                frame = yf.download(group, period="5d", interval="1d", auto_adjust=False, progress=False, threads=True)
                if frame is None or frame.empty:
                    continue
                close = frame["Close"]
                for symbol in group:
                    try:
                        series = close[symbol] if hasattr(close, "columns") else close
                        series = series.dropna()
                        if series.empty:
                            continue
                        timestamp = series.index[-1]
                        quotes[symbol] = {"price": float(series.iloc[-1]), "date": timestamp.date().isoformat() if hasattr(timestamp, "date") else str(timestamp)[:10]}
                    except Exception:
                        continue
            except Exception:
                continue
    info_limiter = RateLimiter(0.25, 0.10)
    info_fields = ("marketCap", "sharesOutstanding", "trailingPE", "priceToBook", "dividendYield", "trailingAnnualDividendYield")
    for company in companies:
        symbol = company["yfinanceSymbol"]
        quote = quotes.get(symbol)
        if not quote:
            continue
        cached_raw = read_yf_cache(company)
        cached_info = cached_raw.get("info", {}) if cached_raw else {}
        for key in info_fields:
            value = v1.finite(cached_info.get(key))
            if value is not None:
                quote[key] = value
        if v1.finite(quote.get("marketCap")) is not None and v1.finite(quote.get("sharesOutstanding")) is not None:
            continue
        try:
            info_limiter.wait()
            raw_info = yf.Ticker(symbol).info or {}
            for key in info_fields:
                value = v1.finite(raw_info.get(key))
                if value is not None:
                    quote[key] = value
        except Exception as exc:
            quote["infoError"] = f"{type(exc).__name__}: {exc}"
    fx = dict((cached or {}).get("fx", {}))
    if cached is None:
        fx_symbols = {"HKD": "HKD=X", "RMB": "CNY=X", "TWD": "TWD=X", "JPY": "JPY=X", "CHF": "CHF=X", "CAD": "CAD=X", "EUR": "EURUSD=X", "GBP": "GBPUSD=X"}
        try:
            frame = yf.download(list(fx_symbols.values()), period="5d", interval="1d", auto_adjust=False, progress=False, threads=True)
            close = frame["Close"] if frame is not None and not frame.empty else None
            for currency, symbol in fx_symbols.items():
                try:
                    series = close[symbol].dropna()
                    value = float(series.iloc[-1])
                    if value > 0:
                        fx[currency] = 1.0 / value if currency in {"EUR", "GBP"} else value
                except Exception:
                    continue
        except Exception:
            pass
    payload = {"quotes": quotes, "fx": fx, "fetchedAtUtc": (cached or {}).get("fetchedAtUtc", utc_now())}
    atomic_write_json(safe_child_path(PRICE_CACHE, f"{date.today().isoformat()}.json"), payload)
    return payload


def infer_shares(result: dict[str, Any], quote: dict[str, Any] | None = None) -> float | None:
    quote = quote or {}
    shares = v1.finite(quote.get("sharesOutstanding"))
    if shares is not None and shares > 0:
        return shares / 1_000_000.0
    raw = read_yf_cache(result["company"])
    if raw:
        shares = v1.finite(raw.get("info", {}).get("sharesOutstanding"))
        if shares is not None and shares > 0:
            return shares / 1_000_000.0
    market_cap = v1.finite(quote.get("marketCap"))
    price = v1.finite(quote.get("price"))
    if market_cap is not None and market_cap > 0 and price is not None and price > 0:
        return market_cap / price / 1_000_000.0
    latest = result["records"][-1]
    shares = v1.finite(latest.get("diluted_shares_mn"))
    return shares if shares is not None and shares > 0 else None


def apply_snapshots(results: list[dict[str, Any]], price_payload: dict[str, Any], rates: dict[str, float]) -> None:
    quotes = price_payload.get("quotes", {})
    for result in results:
        company = result["company"]
        quote = quotes.get(company["yfinanceSymbol"], {})
        latest = result["records"][-1]
        shares = infer_shares(result, quote)
        if shares is not None and shares > 0:
            result["currentSharesMn"] = shares
        price = v1.finite(quote.get("price"))
        trading_fx = v1.fx_rate(rates, company["tradingCurrency"])
        if price is not None and price > 0 and shares is not None:
            raw_market_cap = v1.finite(quote.get("marketCap"))
            market_cap = raw_market_cap / 1_000_000.0 / trading_fx if raw_market_cap is not None and raw_market_cap > 0 else price * shares / trading_fx
            # Align trading-class-equivalent share count for Quantime Reverse DCF when ADR ratios
            # (e.g. TSM 1 ADR = 5 ord shares) or multi-class structures (e.g. BRK-B) diverge >35% from mcap.
            implied_mcap = price * shares / trading_fx
            if raw_market_cap is not None and raw_market_cap > 0 and market_cap > 0 and implied_mcap > 0:
                if abs(implied_mcap - market_cap) / market_cap > 0.35:
                    result["currentSharesMn"] = raw_market_cap / price / 1_000_000.0
                    result.setdefault("notes", []).append("Quantime share count normalized to trading-class equivalent (marketCap / sharePrice)")
            dividend_yield = v1.finite(quote.get("dividendYield"))
            if dividend_yield is None:
                trailing_yield = v1.finite(quote.get("trailingAnnualDividendYield"))
                dividend_yield = trailing_yield * 100.0 if trailing_yield is not None else v1.percentage(latest["dividends_paid_usd_mn"], market_cap)
            pe = v1.finite(quote.get("trailingPE"))
            pb = v1.finite(quote.get("priceToBook"))
            snapshot = {"ticker": company["ticker"], "snapshot_date": quote["date"], "share_price": price, "trading_currency": company["tradingCurrency"], "market_cap_usd_mn": market_cap, "pe_ttm": pe, "pb_latest": pb, "pfcf_latest": v1.divide(market_cap, latest["fcf_usd_mn"]) if (latest.get("fcf_usd_mn") or 0) > 0 else None, "dividend_yield_pct": dividend_yield}
            result["snapshot"] = snapshot
        # Uniform plausibility sanitization for ALL snapshots (including yf_cache fallback snapshots).
        snap = result.get("snapshot")
        if snap:
            mcap = v1.finite(snap.get("market_cap_usd_mn"))
            sp = v1.finite(snap.get("share_price"))
            cur_sh = v1.finite(result.get("currentSharesMn"))
            if mcap is not None and mcap > 0 and sp is not None and sp > 0 and cur_sh is not None and cur_sh > 0:
                imp = sp * cur_sh / trading_fx
                if imp > 0 and abs(imp - mcap) / mcap > 0.35:
                    result["currentSharesMn"] = mcap * trading_fx / sp
            if latest["net_income_usd_mn"] <= 0:
                snap["pe_ttm"] = None
            else:
                pe_val = v1.finite(snap.get("pe_ttm"))
                if pe_val is None or pe_val <= 0:
                    snap["pe_ttm"] = v1.divide(mcap, latest["net_income_usd_mn"]) if mcap else None
            if latest["total_equity_usd_mn"] <= 0:
                snap["pb_latest"] = None
            else:
                pb_val = v1.finite(snap.get("pb_latest"))
                pb_calc = v1.divide(mcap, latest["total_equity_usd_mn"]) if mcap else None
                if pb_val is None or pb_val <= 0:
                    snap["pb_latest"] = pb_calc
                elif pb_calc is not None and pb_calc > 0 and (pb_val / pb_calc > 3.5 or pb_calc / pb_val > 3.5):
                    snap["pb_latest"] = pb_calc


def insert_rows(conn: sqlite3.Connection, table: str, columns: list[str], rows: list[dict[str, Any]]) -> None:
    if not rows:
        return
    placeholders = ",".join("?" for _ in columns)
    conn.executemany(f"INSERT INTO {table} ({','.join(columns)}) VALUES ({placeholders})", [[row.get(column) for column in columns] for row in rows])


def build_database(dimensions: list[dict[str, Any]], annuals: list[dict[str, Any]], snapshots: list[dict[str, Any]], audits: list[dict[str, Any]]) -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8-sig"))
    conn.executescript(VIEWS_PATH.read_text(encoding="utf-8-sig"))
    with conn:
        insert_rows(conn, "dim_companies", DIM_COLUMNS, dimensions)
        insert_rows(conn, "fact_annual_financials", ANNUAL_COLUMNS, annuals)
        insert_rows(conn, "market_valuation_snapshots", SNAPSHOT_COLUMNS, snapshots)
        insert_rows(conn, "etl_quality_audit", AUDIT_COLUMNS, audits)
    for view in VIEW_NAMES.values():
        conn.execute(f"SELECT * FROM {view} LIMIT 1").fetchall()
    return conn


def query_dicts(conn: sqlite3.Connection, sql: str) -> list[dict[str, Any]]:
    cursor = conn.execute(sql)
    return [dict(zip((column[0] for column in cursor.description), row)) for row in cursor.fetchall()]


def extract_view_sources() -> dict[str, str]:
    sql = VIEWS_PATH.read_text(encoding="utf-8-sig")
    sources = {}
    for key, view in VIEW_NAMES.items():
        match = re.search(rf"CREATE\s+VIEW\s+{re.escape(view)}\b.*?;", sql, re.DOTALL | re.IGNORECASE)
        if not match:
            raise DataQualityError(f"Cannot extract {view}")
        sources[key] = re.sub(r"\s+", " ", match.group(0)).strip()
    return sources


def atomic_write_text(path: Path, text: str, encoding: str = "utf-8") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(descriptor, "w", encoding=encoding, newline="\n") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    except Exception:
        try:
            os.unlink(temporary)
        except OSError:
            pass
        raise


def annual_detail(row: dict[str, Any]) -> dict[str, Any]:
    mapping = {
        "fiscalYear": "fiscal_year", "periodEndDate": "period_end_date", "fxToUsd": "fx_to_usd",
        "revenueNativeMn": "revenue_native_mn", "grossProfitNativeMn": "gross_profit_native_mn",
        "operatingIncomeNativeMn": "operating_income_native_mn", "netIncomeNativeMn": "net_income_native_mn",
        "ocfNativeMn": "ocf_native_mn", "capexNativeMn": "capex_native_mn", "fcfNativeMn": "fcf_native_mn",
        "cashAndStNativeMn": "cash_and_st_native_mn", "totalDebtNativeMn": "total_debt_native_mn",
        "totalAssetsNativeMn": "total_assets_native_mn", "netCashNativeMn": "net_cash_native_mn", "totalEquityNativeMn": "total_equity_native_mn",
        "dividendsPaidNativeMn": "dividends_paid_native_mn", "buybacksNativeMn": "buybacks_native_mn",
        "dilutedSharesMn": "diluted_shares_mn", "revenueUsdMn": "revenue_usd_mn",
        "grossProfitUsdMn": "gross_profit_usd_mn", "operatingIncomeUsdMn": "operating_income_usd_mn",
        "netIncomeUsdMn": "net_income_usd_mn", "ocfUsdMn": "ocf_usd_mn", "capexUsdMn": "capex_usd_mn",
        "fcfUsdMn": "fcf_usd_mn", "cashAndStUsdMn": "cash_and_st_usd_mn", "totalDebtUsdMn": "total_debt_usd_mn",
        "totalAssetsUsdMn": "total_assets_usd_mn", "netCashUsdMn": "net_cash_usd_mn", "totalEquityUsdMn": "total_equity_usd_mn",
        "dividendsPaidUsdMn": "dividends_paid_usd_mn", "buybacksUsdMn": "buybacks_usd_mn",
        "grossMarginPct": "gross_margin_pct", "operatingMarginPct": "operating_margin_pct",
        "netMarginPct": "net_margin_pct", "roePct": "roe_pct", "roicPct": "roic_pct",
        "ocfToNiRatio": "ocf_to_ni_ratio", "healthScore": "health_score",
    }
    result = {}
    for output_key, source_key in mapping.items():
        value = row.get(source_key)
        if output_key in {"fiscalYear", "periodEndDate"}:
            result[output_key] = value
        elif output_key == "healthScore":
            result[output_key] = safe_round(value, 1)
        else:
            result[output_key] = safe_round(value, 4 if output_key == "fxToUsd" else 2)
    return result


def snapshot_detail(snapshot: dict[str, Any] | None) -> dict[str, Any] | None:
    if not snapshot:
        return None
    return {"snapshotDate": snapshot["snapshot_date"], "sharePrice": safe_round(snapshot["share_price"], 4), "tradingCurrency": snapshot["trading_currency"], "marketCapUsdMn": safe_round(snapshot["market_cap_usd_mn"], 1), "peTtm": safe_round(snapshot["pe_ttm"], 2), "pbLatest": safe_round(snapshot["pb_latest"], 2), "pfcfLatest": safe_round(snapshot["pfcf_latest"], 2), "dividendYieldPct": safe_round(snapshot["dividend_yield_pct"], 2)}


def export_csv(path: Path, dimensions: list[dict[str, Any]], annuals: list[dict[str, Any]], snapshots: list[dict[str, Any]], audits: list[dict[str, Any]]) -> None:
    dim_by = {row["ticker"]: row for row in dimensions}
    snap_by = {row["ticker"]: row for row in snapshots}
    audit_by = {row["ticker"]: row for row in audits}
    header = DIM_COLUMNS + ANNUAL_COLUMNS[1:] + [key for key in SNAPSHOT_COLUMNS[1:] if key not in DIM_COLUMNS] + AUDIT_COLUMNS[1:]
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8-sig", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=header, extrasaction="ignore")
            writer.writeheader()
            for annual in sorted(annuals, key=lambda row: (row["ticker"], row["fiscal_year"])):
                ticker = annual["ticker"]
                row = {**dim_by[ticker], **annual, **snap_by.get(ticker, {}), **audit_by[ticker]}
                writer.writerow({key: safe_csv_cell(row.get(key)) for key in header})
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    except Exception:
        try:
            os.unlink(temporary)
        except OSError:
            pass
        raise


def decode_company_rows(payload: dict[str, Any] | None) -> list[dict[str, Any]]:
    if not payload:
        return []
    rows = payload.get("companies", [])
    if payload.get("encoding") == "columnar":
        fields = payload.get("fields", [])
        return [dict(zip(fields, row)) for row in rows]
    return rows


def export_outputs(conn: sqlite3.Connection, universe: dict[str, Any], rates: dict[str, float], results: list[dict[str, Any]], failures: list[dict[str, str]], requested_count: int, previous_index: dict[str, Any] | None) -> dict[str, Any]:
    tab1 = {row["ticker"]: row for row in query_dicts(conn, "SELECT * FROM vw_tab1_profit_power")}
    tab2 = {row["ticker"]: row for row in query_dicts(conn, "SELECT * FROM vw_tab2_health_capital")}
    tab3 = {row["ticker"]: row for row in query_dicts(conn, "SELECT * FROM vw_tab3_compounder_seed")}
    result_by = {result["company"]["ticker"]: result for result in results}
    companies = []
    catalog = []
    for ticker in sorted(tab1):
        safe_t = safe_ticker(ticker)
        one, two, three = tab1[ticker], tab2[ticker], tab3[ticker]
        result = result_by[ticker]
        latest = result["records"][-1]
        snapshot = result.get("snapshot")
        market_folder = "us" if one["market"] == "US" else "hk"
        detail_path = f"details/{market_folder}/{safe_t}.json"
        item = {
            "ticker": ticker, "nameZh": one["name_zh"], "nameEn": one["name_en"], "market": one["market"],
            "indices": json.loads(one["indices_json"]), "indexStatus": one["index_status"], "sector": one["sector_code"],
            "subsectorZh": one["subsector_zh"], "subsectorEn": one["subsector_en"], "track": one["track"],
            "subRegime": one["sub_regime"], "tier": one["trust_tier"], "std": one["accounting_std"],
            "repCurr": one["reporting_currency"], "trdCurr": result["company"]["tradingCurrency"],
            "hasDeepDive": one["has_deep_dive"], "deepDiveUrl": one["deep_dive_url"], "detailPath": detail_path,
            "source": one["data_source"], "grade": result["grade"], "fy": one["latest_fiscal_year"], "years": two["years_count"],
            "revUsdMn": safe_round(one["revenue_usd_mn"], 1), "revNativeMn": safe_round(one["revenue_native_mn"], 1),
            "niUsdMn": safe_round(one["net_income_usd_mn"], 1), "niNativeMn": safe_round(one["net_income_native_mn"], 1),
            "gm": safe_round(one["gross_margin_pct"], 1), "om": safe_round(one["operating_margin_pct"], 1),
            "nm": safe_round(one["net_margin_pct"], 1), "cr": safe_round(one["core_return_pct"], 1),
            "roicPct": safe_round(latest.get("roic_pct"), 1), "ocfNi": safe_round(one["ocf_to_ni_ratio"], 2),
            "cq": one["cash_quality_tier"], "gProfitRank": one["global_profit_rank"], "sProfitRank": one["sector_profit_rank"],
            "hs": safe_round(two["health_score_latest"], 1), "hsDelta": safe_round(two["health_delta_multiyear"], 1),
            "ht": two["health_trend_flag"], "ncUsdMn": safe_round(two["net_cash_usd_mn"], 1),
            "ncNativeMn": safe_round(two["net_cash_native_mn"], 1), "avgCr": safe_round(two["avg_core_return_pct"], 1),
            "scPct": safe_round(two["share_count_change_pct"], 2), "capRetUsdMn": safe_round(two["cum_capital_return_usd_mn"], 1),
            "capRetNiPct": safe_round(two["capital_return_to_ni_pct"], 1), "cmp": two["is_buffett_compounder"],
            "gHealthRank": two["global_health_rank"], "sHealthRank": two["sector_health_rank"],
            "seedProfitUsdMn": safe_round(three["base_compounding_profit_usd_mn"], 1), "sharesMn": safe_round(three["base_shares_mn"], 2),
            "revCagrPct": safe_round(three["hist_revenue_cagr_pct"], 2), "buybackShrinkPct": safe_round(three["hist_annual_buyback_shrink_pct"], 2),
            "price": safe_round(snapshot["share_price"], 4) if snapshot else None,
            "mcapUsdMn": safe_round(snapshot["market_cap_usd_mn"], 1) if snapshot else None,
            "pe": safe_round(snapshot["pe_ttm"], 2) if snapshot else None,
            "pb": safe_round(snapshot["pb_latest"], 2) if snapshot else None,
            "pfcf": safe_round(snapshot["pfcf_latest"], 2) if snapshot else None,
            "divYield": safe_round(snapshot["dividend_yield_pct"], 2) if snapshot else None,
            "snapDate": snapshot["snapshot_date"] if snapshot else None,
        }
        companies.append(item)
        catalog.append({
            "ticker": ticker.removesuffix(".US"), "vaultTicker": ticker, "nameZh": item["nameZh"], "nameEn": item["nameEn"],
            "market": "US" if item["market"] == "US" else "HK", "indices": item["indices"], "indexStatus": item["indexStatus"],
            "sector": item["sector"], "track": item["track"], "subRegime": item["subRegime"], "tier": item["tier"],
            "repCurr": item["repCurr"], "trdCurr": item["trdCurr"], "fy": item["fy"], "gm": item["gm"], "om": item["om"],
            "nm": item["nm"], "cr": item["cr"], "ocfNi": item["ocfNi"], "cq": item["cq"], "hs": item["hs"],
            "hsDelta": item["hsDelta"], "ht": item["ht"], "ncUsdMn": item["ncUsdMn"], "scPct": item["scPct"],
            "cmp": item["cmp"], "sharesMn": safe_round(result.get("currentSharesMn"), 2), "profitUsdMn": item["seedProfitUsdMn"],
            "deepDive": f"https://master-ky.github.io/workbench/?ticker={ticker}" if item["tier"] == "TIER1" else None,
        })
        tier1 = item["tier"] == "TIER1"
        meta = {
            "ticker": ticker, "name": {"zh": item["nameZh"], "en": item["nameEn"]}, "market": item["market"],
            "secCik": result["company"].get("secCik"), "indices": item["indices"], "indexStatus": item["indexStatus"],
            "sector": item["sector"], "subsector": {"zh": item["subsectorZh"], "en": item["subsectorEn"]},
            "track": item["track"], "subRegime": item["subRegime"], "trustTier": item["tier"],
            "accountingStd": item["std"], "reportingCurrency": item["repCurr"], "tradingCurrency": item["trdCurr"],
            "dataSource": item["source"], "qualityGrade": item["grade"], "auditNote": "；".join(dict.fromkeys(result["notes"])),
            "trustBoundary": {"zh": "逐頁官方年報精審底稿" if tier1 else "自動化財報數據初篩，未逐頁核對附註", "en": "Page-reviewed official annual-report workpapers" if tier1 else "Automated financial-statement screening; notes have not been reviewed page by page"},
        }
        # Strip daily-changing market snapshots from the 599 static detail files to eliminate daily Git churn.
        atomic_write_json(safe_child_path(OUTPUT, "details", market_folder, f"{safe_t}.json"), {"schemaVersion": "2.0", "meta": meta, "annuals": [annual_detail(row) for row in result["records"]]})
    source_counts = Counter(result["source"] for result in results)
    index_breakdown = Counter(label for item in companies for label in item["indices"])
    track_breakdown = Counter(item["track"] for item in companies)
    tier_breakdown = Counter(item["tier"] for item in companies)
    market_breakdown = Counter(item["market"] for item in companies)
    years = [row["fiscal_year"] for result in results for row in result["records"]]
    annual_count = sum(len(result["records"]) for result in results)
    snap_dates = [result["snapshot"]["snapshot_date"] for result in results if result.get("snapshot") and result["snapshot"].get("snapshot_date")]
    payload = {
        "schemaVersion": "2.0", "generatedAtUtc": utc_now(), "snapshotDate": max(snap_dates) if snap_dates else None, "companyCount": len(companies),
        "marketBreakdown": dict(market_breakdown), "indexBreakdown": dict(index_breakdown),
        "trackBreakdown": dict(track_breakdown), "tierBreakdown": dict(tier_breakdown),
        "fiscalYearSpan": [min(years), max(years)] if years else [], "fxRatesToUsd": {key: safe_round(rates[key], 4) for key in ("USD", "HKD", "RMB", "EUR", "TWD", "JPY", "GBP", "CHF", "CAD")},
        "sectors": universe["sectors"], "sqlViewsSource": extract_view_sources(),
        "qualitySummary": {"status": "PASS" if not failures else "PARTIAL", "requestedCount": requested_count, "loadedCount": len(companies), "annualRecordCount": annual_count, "tier1Audited": tier_breakdown["TIER1"], "secXbrlCount": source_counts["SEC_EDGAR_XBRL"], "secHybridCount": source_counts["SEC_EDGAR_HYBRID"], "yfinanceCount": source_counts["YFINANCE"] + source_counts["YFINANCE_FALLBACK"], "excludedCount": len(failures), "dataSources": dict(source_counts)},
        "encoding": "columnar", "fields": list(companies[0]) if companies else [],
        "companies": [[row.get(field) for field in (list(companies[0]) if companies else [])] for row in companies],
    }
    catalog_fields = list(catalog[0]) if catalog else []
    catalog_payload = {"schemaVersion": "2.0", "generatedAtUtc": payload["generatedAtUtc"], "companyCount": len(catalog), "encoding": "columnar", "fields": catalog_fields, "companies": [[row.get(field) for field in catalog_fields] for row in catalog]}
    atomic_write_json(INDEX_PATH, payload)
    atomic_write_json(CATALOG_PATH, catalog_payload)
    for path, limit in ((INDEX_PATH, MAX_INDEX_BYTES), (CATALOG_PATH, MAX_CATALOG_BYTES)):
        if path.stat().st_size >= limit:
            raise DataQualityError(f"{path.name} exceeds {limit} bytes: {path.stat().st_size}")
    return {"index": payload, "catalog": catalog_payload, "companyRows": companies, "tab1": tab1, "tab2": tab2, "tab3": tab3}


def markdown_table(headers: list[str], rows: list[list[Any]]) -> str:
    lines = ["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in headers) + "|"]
    if not rows:
        return "\n".join(lines + ["| " + " | ".join(["無"] + [""] * (len(headers) - 1)) + " |"])
    return "\n".join(lines + ["| " + " | ".join(str(value).replace("|", "\\|") for value in row) + " |" for row in rows])


def generate_audit(path: Path, universe: dict[str, Any], results: list[dict[str, Any]], failures: list[dict[str, str]], exported: dict[str, Any]) -> None:
    index = exported["index"]
    index_rows = exported["companyRows"]
    requested = universe["companies"]
    loaded_tickers = {result["company"]["ticker"] for result in results}
    coverage_rows = []
    for label in ("SP500", "HSI", "CURATED"):
        denominator = sum(label in company["indices"] and company["indexStatus"] == "ACTIVE" for company in requested)
        numerator = sum(label in result["company"]["indices"] for result in results)
        coverage_rows.append([label, numerator, denominator, f"{(numerator / denominator * 100 if denominator else 0):.2f}%"])
    small_years = [[result["company"]["ticker"], len(result["records"]), result["records"][-1]["fiscal_year"], result["source"]] for result in results if len(result["records"]) < 3]
    stale = [[result["company"]["ticker"], result["records"][-1]["fiscal_year"], result["source"]] for result in results if result["records"][-1]["fiscal_year"] <= 2023]
    failure_rows = [[item["ticker"], item["error"]] for item in failures]
    jumps = []
    for result in results:
        records = result["records"]
        if len(records) < 2:
            continue
        previous, latest = records[-2], records[-1]
        for key, label in (("revenue_usd_mn", "Revenue"), ("net_income_usd_mn", "Net income"), ("ocf_usd_mn", "OCF")):
            before, after = v1.finite(previous.get(key)), v1.finite(latest.get(key))
            if before is None or after is None or before == 0:
                continue
            change = (after - before) / abs(before) * 100.0
            if abs(change) > 50.0:
                jumps.append([result["company"]["ticker"], result["company"]["track"], result["source"], label, f"{change:+.1f}%"])
    extremes = []
    for item in index_rows:
        reasons = []
        if item["pe"] is not None and (item["pe"] > 500 or item["pe"] < 0):
            reasons.append(f"PE={item['pe']}")
        if item["revUsdMn"] is not None and item["revUsdMn"] <= 0:
            reasons.append("Non-positive revenue")
        extremes.append([item["ticker"], item["track"], "；".join(reasons)]) if reasons else None
    previous_health = {item["ticker"]: v1.finite(item.get("hs")) for item in decode_company_rows(previous_index_global)}
    health_changes = [[item["ticker"], previous_health[item["ticker"]], item["hs"], f"{item['hs'] - previous_health[item['ticker']]:+.1f}"] for item in index_rows if previous_health.get(item["ticker"]) is not None and item["hs"] is not None and abs(item["hs"] - previous_health[item["ticker"]]) >= 20]
    spot = []
    for ticker in ("TSM.US", "ASML.US", "0700.HK", "9988.HK", "0005.HK", "1299.HK", "0981.HK", "0823.HK", "0002.HK"):
        item = next((row for row in index_rows if row["ticker"] == ticker), None)
        if item:
            spot.append([ticker, item["repCurr"], item["trdCurr"], item["revNativeMn"], item["revUsdMn"], item["mcapUsdMn"]])
    detail_bytes = sum(file.stat().st_size for file in DETAILS.rglob("*.json"))
    summary = [
        "# Vault v2 管線審計報告", "", f"產生時間（UTC）：{index['generatedAtUtc']}", "",
        "## 全局覆蓋與體積看板", "",
        f"- 請求總數：{index['qualitySummary']['requestedCount']}；成功入庫：{index['companyCount']}；年度記錄：{index['qualitySummary']['annualRecordCount']}。",
        f"- Tier 1 精審：{index['qualitySummary']['tier1Audited']} 家；失敗隊列：{len(failures)} 家。",
        f"- 資料來源：{json.dumps(index['qualitySummary']['dataSources'], ensure_ascii=False)}。",
        f"- `index.json`：{INDEX_PATH.stat().st_size:,} bytes；`quantime_catalog.json`：{CATALOG_PATH.stat().st_size:,} bytes。",
        f"- `vault_clean_v2.csv`：{CSV_PATH.stat().st_size:,} bytes；`details/`：{detail_bytes:,} bytes。", "",
        markdown_table(["標的池", "入庫", "請求", "覆蓋率"], coverage_rows), "",
        "## 🔴 異常清單 1：抓取失敗、缺年或缺少最新財年", "",
        "### 抓取失敗", "", markdown_table(["Ticker", "精確原因"], failure_rows), "",
        "### 不足三個完整財年", "", markdown_table(["Ticker", "年數", "最新財年", "來源"], small_years), "",
        "### 最新財年停留於 2023 或更早", "", markdown_table(["Ticker", "最新財年", "來源"], stale), "",
        "## 🔴 異常清單 2：核心指標同比跳變超過 ±50%", "",
        markdown_table(["Ticker", "軌道", "來源", "指標", "同比"], jumps), "",
        "## 🔴 異常清單 3：極端倍數、負收入或健康分跨版本驟變", "",
        "### 極端倍數與非正收入", "", markdown_table(["Ticker", "軌道", "原因"], extremes), "",
        "### 健康分跨版本變化至少 20 分", "", markdown_table(["Ticker", "上一版", "本版", "變化"], health_changes), "",
        "## 跨幣種重點抽檢", "", "原幣與美元金額均為百萬單位；市值採交易幣種匯率折算。", "",
        markdown_table(["Ticker", "財報幣", "交易幣", "原幣營收", "美元營收", "美元市值"], spot), "",
        "## 人工抽查邊界", "",
        "Tier 2 為自動化財報數據初篩，未逐頁核對附註。同比跳讀、極端倍數及健康分驟讀必須回到官方申報與公司行動核實，不應僅憑初篩分數形成投資結論。", "",
    ]
    atomic_write_text(path, "\n".join(summary))


previous_index_global: dict[str, Any] | None = None


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh-sec", action="store_true")
    parser.add_argument("--refresh-yf", action="store_true")
    parser.add_argument("--refresh-all", action="store_true")
    parser.add_argument("--retry-failed", action="store_true")
    parser.add_argument("--prices-only", action="store_true")
    parser.add_argument("--tickers", default="")
    parser.add_argument("--sync-constituents", action="store_true")
    args = parser.parse_args()
    if args.refresh_all:
        args.refresh_sec = args.refresh_yf = True
    return args


def sync_live_tier1(universe: dict[str, Any]) -> bool:
    """Promote any live flagship in data/companies.json to TIER1 in universe_v2."""
    registry_path = ROOT / "data" / "companies.json"
    if not registry_path.exists():
        return False
    doc = read_json(registry_path)
    items = doc.get("companies", doc) if isinstance(doc, dict) else doc
    live = {item["ticker"] for item in items if isinstance(item, dict) and item.get("status") == "live" and item.get("ticker")}
    changed = False
    for company in universe.get("companies", []):
        ticker = company.get("ticker")
        is_live = ticker in live
        target_tier = "TIER1" if is_live else "TIER2"
        target_url = f"../workbench/?ticker={ticker}" if is_live else None
        if company.get("trustTier") != target_tier or bool(company.get("hasDeepDive")) != is_live or company.get("deepDiveUrl") != target_url:
            company["trustTier"] = target_tier
            company["hasDeepDive"] = is_live
            company["deepDiveUrl"] = target_url
            if is_live:
                company["preferredSource"] = "AUDITED_WORKBENCH"
            changed = True
        if ticker == "0388.HK" and (company.get("track") != "FINANCIAL" or company.get("subRegime") != "EXCHANGE"):
            company["track"] = "FINANCIAL"
            company["subRegime"] = "EXCHANGE"
            changed = True
    if changed:
        universe.setdefault("summaryCounts", {})["TIER1"] = sum(item.get("trustTier") == "TIER1" for item in universe.get("companies", []))
        atomic_write_json(UNIVERSE_PATH, universe)
    return changed


def main() -> int:
    global previous_index_global
    args = parse_args()
    if args.sync_constituents or not UNIVERSE_PATH.exists():
        sync_universe(refresh=args.sync_constituents)
    universe = read_json(UNIVERSE_PATH)
    sync_live_tier1(universe)
    tag_map = read_json(TAG_MAP_PATH)
    previous_index_global = read_json(INDEX_PATH) if INDEX_PATH.exists() else None
    previous_failures = {item.get("ticker"): item.get("error") for item in (read_json(FAILED_PATH) if FAILED_PATH.exists() else []) if isinstance(item, dict)}
    selected = {item.strip().upper() for item in args.tickers.split(",") if item.strip()}
    if args.retry_failed:
        if not FAILED_PATH.exists():
            raise DataQualityError("No failed queue is available for retry")
        selected.update(item.get("ticker", "") for item in read_json(FAILED_PATH))
        if not selected:
            raise DataQualityError("Failed queue is empty; no retry is necessary")
    companies = universe["companies"]
    rates = load_fx_rates()
    sec_fetcher = SecFetcher()
    yf_limiter = RateLimiter(1.5, 0.7)
    results, failures = [], []
    circuit_count = 0
    try:
        for position, company in enumerate(companies, 1):
            network_selected = not selected or company["ticker"] in selected
            try:
                result = process_company(company, rates, tag_map, sec_fetcher, yf_limiter, args, network_selected)
                if any(row.get(key) is None for row in result["records"] for key in ("revenue_native_mn", "net_income_native_mn", "total_equity_native_mn")):
                    raise DataQualityError("Required annual fields missing after normalization")
                results.append(result)
                circuit_count = 0
            except Exception as exc:
                error_text = f"{type(exc).__name__}: {exc}"
                if "yfinance is required" in error_text and previous_failures.get(company["ticker"]):
                    error_text = previous_failures[company["ticker"]]
                failures.append({"ticker": company["ticker"], "error": error_text})
                if is_rate_limit(exc):
                    circuit_count += 1
                else:
                    circuit_count = 0
                atomic_write_json(FAILED_PATH, failures)
                if circuit_count >= 3:
                    break
            if position % 25 == 0:
                print(f"Processed {position}/{len(companies)}; loaded={len(results)} failed={len(failures)}", flush=True)
    finally:
        sec_fetcher.close()
    atomic_write_json(FAILED_PATH, failures)
    if selected:
        unselected_failures = [item["ticker"] for item in failures if item["ticker"] not in selected]
        if unselected_failures:
            raise DataQualityError(f"Selected refresh cannot rebuild the full universe because unselected cached companies failed: {unselected_failures[:10]}; existing outputs were not overwritten")
    if not results:
        raise DataQualityError("No companies passed the pipeline")
    price_payload = download_prices([result["company"] for result in results], args.prices_only or args.refresh_all)
    for currency, value in price_payload.get("fx", {}).items():
        if currency in CURRENCIES and v1.finite(value) and value > 0:
            rates[currency] = float(value)
    # Market conversion uses the same dated FX snapshot as annual output.
    for result in results:
        fx = v1.fx_rate(rates, result["company"]["reportingCurrency"])
        if abs(result["records"][-1]["fx_to_usd"] - fx) > 1e-9:
            for record in result["records"]:
                ratio = record["fx_to_usd"] / fx
                record["fx_to_usd"] = fx
                for native_key, usd_key in (("revenue_native_mn", "revenue_usd_mn"), ("gross_profit_native_mn", "gross_profit_usd_mn"), ("operating_income_native_mn", "operating_income_usd_mn"), ("net_income_native_mn", "net_income_usd_mn"), ("ocf_native_mn", "ocf_usd_mn"), ("capex_native_mn", "capex_usd_mn"), ("fcf_native_mn", "fcf_usd_mn"), ("cash_and_st_native_mn", "cash_and_st_usd_mn"), ("total_debt_native_mn", "total_debt_usd_mn"), ("total_assets_native_mn", "total_assets_usd_mn"), ("net_cash_native_mn", "net_cash_usd_mn"), ("total_equity_native_mn", "total_equity_usd_mn"), ("dividends_paid_native_mn", "dividends_paid_usd_mn"), ("buybacks_native_mn", "buybacks_usd_mn")):
                    if record.get(native_key) is not None:
                        record[usd_key] = record[native_key] / fx
    apply_snapshots(results, price_payload, rates)
    dimensions = [dimension_record(result["company"], result["source"]) for result in results]
    annuals = [row for result in results for row in result["records"]]
    snapshots = [result["snapshot"] for result in results if result.get("snapshot")]
    audits = []
    for result in results:
        records = result["records"]
        partial = any(row.get(key) is None for row in records for key in ("ocf_native_mn", "cash_and_st_native_mn", "total_debt_native_mn", "diluted_shares_mn"))
        if result["grade"] != "GOLD_AUDITED" and partial:
            result["grade"] = "PASS_PARTIAL"
        audits.append({"ticker": result["company"]["ticker"], "years_covered": len(records), "min_fiscal_year": records[0]["fiscal_year"], "max_fiscal_year": records[-1]["fiscal_year"], "source_tag": result["source"], "quality_grade": result["grade"], "audit_note": "；".join(dict.fromkeys(result["notes"]))})
    conn = build_database(dimensions, annuals, snapshots, audits)
    exported = export_outputs(conn, universe, rates, results, failures, len(companies), previous_index_global)
    export_csv(CSV_PATH, dimensions, annuals, snapshots, audits)
    generate_audit(AUDIT_PATH, universe, results, failures, exported)
    conn.close()
    print(json.dumps({"loaded": len(results), "failed": len(failures), "annuals": len(annuals), "indexBytes": INDEX_PATH.stat().st_size, "catalogBytes": CATALOG_PATH.stat().st_size, "sources": exported["index"]["qualitySummary"]["dataSources"]}, ensure_ascii=False, indent=2))
    return 0 if not failures else 2


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"Pipeline failed: {type(exc).__name__}: {exc}", file=sys.stderr)
        raise
