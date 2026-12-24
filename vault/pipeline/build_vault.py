#!/usr/bin/env python3
"""Build /vault/ from audited workbench JSON and real yfinance data.

Flagship amounts are already reporting-currency millions. yfinance raw amounts
are cached in original units and normalized to millions later. SQLite is always
in-memory; only raw cache, compact JSON and UTF-8-BOM CSV touch disk.
"""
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
from collections import Counter
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Iterable

ROOT = Path(__file__).resolve().parents[2]
UNIVERSE_PATH = ROOT / "vault" / "pipeline" / "universe.json"
SCHEMA_PATH = ROOT / "vault" / "sql" / "schema.sql"
VIEWS_PATH = ROOT / "vault" / "sql" / "views.sql"
CACHE_DIR = ROOT / "vault" / "pipeline" / "raw_cache"
COMPANY_DIR = ROOT / "data" / "companies"
MARKET_PULSE_PATH = ROOT / "data" / "market-pulse.json"
OUTPUT_DIR = ROOT / "vault" / "data"
DATASET_PATH = OUTPUT_DIR / "vault_dataset.json"
CSV_PATH = OUTPUT_DIR / "vault_clean.csv"
CACHE_SCHEMA_VERSION = "1.0"
MAX_YEARS = 4
MAX_JSON_BYTES = 450 * 1024
REFERENCE_FX = {"USD": 1.0, "HKD": 7.78, "RMB": 7.24, "EUR": 0.92,
                "TWD": 32.0, "JPY": 152.0, "GBP": 0.79}
SCHEMA_CURRENCIES = {"USD", "RMB", "HKD", "EUR", "TWD", "JPY", "GBP"}
VIEW_NAMES = {"tab1": "vw_tab1_profit_power", "tab2": "vw_tab2_health_capital",
              "tab3": "vw_tab3_compounder_seed"}
DIM_COLUMNS = [
    "ticker", "yfinance_symbol", "sec_cik", "name_zh", "name_en", "market",
    "sector_code", "subsector_zh", "subsector_en", "accounting_std",
    "reporting_currency", "trading_currency", "accounting_regime",
    "has_deep_dive", "deep_dive_url", "batch_tier", "data_source",
]
ANNUAL_COLUMNS = [
    "ticker", "fiscal_year", "period_end_date", "fx_to_usd",
    "revenue_native_mn", "gross_profit_native_mn", "operating_income_native_mn",
    "net_income_native_mn", "ocf_native_mn", "capex_native_mn", "fcf_native_mn",
    "cash_and_st_native_mn", "total_debt_native_mn", "net_cash_native_mn",
    "total_equity_native_mn", "dividends_paid_native_mn", "buybacks_native_mn",
    "diluted_shares_mn", "revenue_usd_mn", "gross_profit_usd_mn",
    "operating_income_usd_mn", "net_income_usd_mn", "ocf_usd_mn", "fcf_usd_mn",
    "net_cash_usd_mn", "total_equity_usd_mn", "dividends_paid_usd_mn",
    "buybacks_usd_mn", "gross_margin_pct", "operating_margin_pct", "net_margin_pct",
    "roe_pct", "roic_pct", "ocf_to_ni_ratio", "health_score",
]
SNAPSHOT_COLUMNS = ["ticker", "snapshot_date", "share_price", "trading_currency",
                    "market_cap_usd_mn", "pe_ttm", "pb_latest", "pfcf_latest",
                    "dividend_yield_pct"]
AUDIT_COLUMNS = ["ticker", "years_covered", "min_fiscal_year", "max_fiscal_year",
                 "source_tag", "quality_grade", "audit_note"]

class DataQualityError(ValueError):
    """Real source data cannot satisfy the vault contract."""


TICKER_RE = re.compile(r"^[A-Z0-9]{1,10}(?:-[A-Z0-9]{1,4})?(?:\.[A-Z]{2})?$")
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

def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")

def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8-sig"))

def finite(value: Any) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        if hasattr(value, "item"):
            value = value.item()
        result = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return result if math.isfinite(result) else None

def raw_scalar(value: Any) -> Any:
    if value is None or isinstance(value, (str, bool, int)):
        return value
    return finite(value)

def rounded(value: Any, digits: int = 6) -> float | None:
    number = finite(value)
    return None if number is None else round(number, digits)

def canonical_currency(value: Any) -> str | None:
    if value is None:
        return None
    currency = str(value).strip().upper()
    return "RMB" if currency == "CNY" else currency

def sum_present(*values: Any) -> float | None:
    numbers = [finite(value) for value in values]
    if all(value is None for value in numbers):
        return None
    return sum(value or 0.0 for value in numbers)

def divide(numerator: Any, denominator: Any) -> float | None:
    top, bottom = finite(numerator), finite(denominator)
    if top is None or bottom in (None, 0.0):
        return None
    return top / bottom

def percentage(numerator: Any, denominator: Any) -> float | None:
    result = divide(numerator, denominator)
    return None if result is None else result * 100.0

def positive_abs(value: Any, default: float | None = None) -> float | None:
    number = finite(value)
    return default if number is None else abs(number)

def pick(mapping: dict[str, Any], aliases: Iterable[str]) -> Any:
    for alias in aliases:
        if alias in mapping:
            value = finite(mapping[alias])
            if value is not None:
                return value
    return None

def fiscal_year(value: Any) -> int:
    match = re.fullmatch(r"(?:FY)?(\d{4})", str(value).strip(), re.IGNORECASE)
    if not match:
        raise DataQualityError(f"Invalid fiscal year: {value!r}")
    year = int(match.group(1))
    if not 2018 <= year <= 2035:
        raise DataQualityError(f"Fiscal year outside schema contract: {year}")
    return year


def load_universe() -> dict[str, Any]:
    universe = read_json(UNIVERSE_PATH)
    companies = universe.get("companies")
    if not isinstance(companies, list) or not companies:
        raise DataQualityError("universe.companies must be a non-empty list")
    required = {"ticker", "yfinanceSymbol", "name", "market", "sectorCode", "subsector",
                "accountingStd", "reportingCurrency", "tradingCurrency", "accountingRegime",
                "hasDeepDive", "batchTier", "preferredSource"}
    tickers, symbols = set(), set()
    sector_codes = {sector["code"] for sector in universe.get("sectors", [])}
    for company in companies:
        missing = required - set(company)
        if missing:
            raise DataQualityError(f"{company.get('ticker')}: missing keys {sorted(missing)}")
        ticker, symbol = company["ticker"], company["yfinanceSymbol"]
        if ticker in tickers or symbol in symbols:
            raise DataQualityError(f"Duplicate ticker or yfinance symbol: {ticker}/{symbol}")
        tickers.add(ticker)
        symbols.add(symbol)
        if company["market"] not in {"US", "HKEX"} or company["sectorCode"] not in sector_codes:
            raise DataQualityError(f"{ticker}: invalid market or sectorCode")
        if company["accountingStd"] not in {"US GAAP", "IFRS"}:
            raise DataQualityError(f"{ticker}: accountingStd violates schema")
        if company["reportingCurrency"] not in SCHEMA_CURRENCIES:
            raise DataQualityError(f"{ticker}: reportingCurrency violates schema")
        if company["tradingCurrency"] not in {"USD", "HKD"}:
            raise DataQualityError(f"{ticker}: tradingCurrency violates schema")
        if company["accountingRegime"] not in {"NON_FIN", "BANK", "INSURER"}:
            raise DataQualityError(f"{ticker}: invalid accountingRegime")
        if not isinstance(company["batchTier"], int) or company["batchTier"] < 1:
            raise DataQualityError(f"{ticker}: invalid batchTier")
        if company["hasDeepDive"] and company["preferredSource"] != "AUDITED_WORKBENCH":
            raise DataQualityError(f"{ticker}: flagship must prefer AUDITED_WORKBENCH")
    counts = Counter(company["market"] for company in companies)
    summary = universe.get("summaryCounts", {})
    expected = {"total": len(companies), "US": counts["US"], "HKEX": counts["HKEX"]}
    for key, value in expected.items():
        if key in summary and summary[key] != value:
            raise DataQualityError(f"summaryCounts.{key} does not match companies[]")
    return universe

def load_fx_rates() -> dict[str, float]:
    rates = dict(REFERENCE_FX)
    if MARKET_PULSE_PATH.exists():
        pulse = read_json(MARKET_PULSE_PATH)
        for key, value in pulse.get("fxRatesToUsd", {}).items():
            currency, rate = canonical_currency(key), finite(value)
            if currency in SCHEMA_CURRENCIES and rate is not None and rate > 0:
                rates[currency] = rate
    return rates

def fx_rate(rates: dict[str, float], currency: str) -> float:
    canonical = canonical_currency(currency)
    rate = finite(rates.get(canonical))
    if canonical not in SCHEMA_CURRENCIES or rate is None or rate <= 0:
        raise DataQualityError(f"Missing positive FX rate for {currency!r}")
    return rate

def dimension_record(company: dict[str, Any], source: str) -> dict[str, Any]:
    return {
        "ticker": company["ticker"], "yfinance_symbol": company["yfinanceSymbol"],
        "sec_cik": company.get("secCik", company.get("secCIK")),
        "name_zh": company["name"]["zh"], "name_en": company["name"]["en"],
        "market": company["market"], "sector_code": company["sectorCode"],
        "subsector_zh": company["subsector"]["zh"], "subsector_en": company["subsector"]["en"],
        "accounting_std": company["accountingStd"],
        "reporting_currency": company["reportingCurrency"],
        "trading_currency": company["tradingCurrency"],
        "accounting_regime": company["accountingRegime"],
        "has_deep_dive": int(bool(company["hasDeepDive"])),
        "deep_dive_url": company.get("deepDiveUrl"), "batch_tier": company["batchTier"],
        "data_source": source,
    }

def health_score(record: dict[str, Any], regime: str) -> float:
    """Deterministic mission score: NON_FIN 40+35+25; financials 40+35+25."""
    revenue = finite(record["revenue_native_mn"])
    net_income = finite(record["net_income_native_mn"])
    equity = finite(record["total_equity_native_mn"])
    ocf = finite(record["ocf_native_mn"])
    fcf = finite(record["fcf_native_mn"])
    debt = finite(record["total_debt_native_mn"])
    net_cash = finite(record["net_cash_native_mn"])
    roe = finite(record["roe_pct"])
    roic = finite(record["roic_pct"])
    margin = finite(record["operating_margin_pct"])
    dividends = finite(record["dividends_paid_native_mn"]) or 0.0
    buybacks = finite(record["buybacks_native_mn"]) or 0.0
    if regime != "NON_FIN":
        net_margin = percentage(net_income, revenue)
        resilience = (24.0 + 16.0 * min(max(net_margin, 0.0) / 30.0, 1.0)
                      if net_income is not None and net_income > 0 and net_margin is not None else 0.0)
        if roe is None or roe <= 0:
            roe_score = 0.0
        elif roe < 5:
            roe_score = 17.0 * roe / 5.0
        elif roe < 10:
            roe_score = 17.0 + 11.0 * (roe - 5.0) / 5.0
        elif roe < 15:
            roe_score = 28.0 + 7.0 * (roe - 10.0) / 5.0
        else:
            roe_score = 35.0
        returned = dividends + buybacks
        payout = divide(returned, net_income) if net_income is not None and net_income > 0 else None
        if payout is None:
            capital_score = 5.0 if returned > 0 else 0.0
        elif payout <= 0:
            capital_score = 0.0
        elif payout < 0.2:
            capital_score = 12.0 + 13.0 * payout / 0.2
        elif payout <= 1.0:
            capital_score = 25.0
        elif payout <= 1.5:
            capital_score = 25.0 - 10.0 * (payout - 1.0) / 0.5
        else:
            capital_score = 10.0
        return round(min(100.0, max(0.0, resilience + roe_score + capital_score)), 1)

    # Negative equity from heavy repurchases is evaluated by OCF/debt coverage.
    if equity is not None and equity <= 0 and ocf is not None and ocf > 0 and debt and debt > 0:
        safety = 22.0 + 8.0 * min(max(ocf / debt, 0.0) / 0.5, 1.0)
    elif net_cash is None or equity is None or equity <= 0:
        safety = 0.0
    elif net_cash >= 0:
        safety = 32.0 + 8.0 * min(max(net_cash / equity, 0.0) / 0.2, 1.0)
    else:
        years_to_repay = abs(net_cash) / max(ocf or 0.0, 1.0)
        if years_to_repay <= 1:
            safety = 28.0
        elif years_to_repay <= 2:
            safety = 24.0
        elif years_to_repay <= 3:
            safety = 20.0
        elif years_to_repay <= 5:
            safety = 16.0
        elif years_to_repay <= 8:
            safety = 12.0
        else:
            safety = 8.0
    cash_ratio = finite(record["ocf_to_ni_ratio"])
    if ocf is None or fcf is None or ocf <= 0:
        cash_score = 0.0
    elif cash_ratio is None:
        cash_score = 20.0 if fcf > 0 else 8.0
    elif cash_ratio >= 1.1:
        cash_score = 33.0 + 2.0 * min((cash_ratio - 1.1) / 0.4, 1.0)
    elif cash_ratio >= 0.85:
        cash_score = 25.0 + 7.0 * (cash_ratio - 0.85) / 0.25
    elif cash_ratio > 0:
        cash_score = 12.0 + 10.0 * min(cash_ratio / 0.85, 1.0)
    else:
        cash_score = 0.0
    if fcf is not None and fcf <= 0:
        cash_score = min(cash_score, 12.0)
    core_return = roic if roic is not None else roe
    if core_return is None or core_return <= 0:
        return_score = 0.0
    elif core_return < 10:
        return_score = 3.0 + 6.0 * core_return / 10.0
    elif core_return < 20:
        return_score = 9.0 + 7.0 * (core_return - 10.0) / 10.0
    else:
        return_score = 16.0 + 2.0 * min((core_return - 20.0) / 20.0, 1.0)
    if margin is None or margin <= 0:
        margin_score = 0.0
    elif margin < 10:
        margin_score = 4.0 * margin / 10.0
    elif margin < 20:
        margin_score = 4.0 + 3.0 * (margin - 10.0) / 10.0
    else:
        margin_score = 7.0
    return round(min(100.0, max(0.0, safety + cash_score + return_score + margin_score)), 1)

def finalize_annual(company: dict[str, Any], year: int, period_end: str | None,
                    values: dict[str, Any], fx: float, notes: list[str]) -> dict[str, Any]:
    """Calculate one native-million annual row and its USD/metric counterparts."""
    ticker, regime = company["ticker"], company["accountingRegime"]
    revenue = finite(values.get("revenue"))
    net_income = finite(values.get("net_income"))
    equity = finite(values.get("total_equity"))
    if revenue is None or net_income is None or equity is None:
        raise DataQualityError(f"{ticker} FY{year}: revenue, net income and equity are required")
    gross = None if regime != "NON_FIN" else finite(values.get("gross"))
    operating = finite(values.get("operating"))
    ocf = finite(values.get("ocf"))
    capex = positive_abs(values.get("capex"))
    cash = finite(values.get("cash_and_st"))
    debt = finite(values.get("total_debt"))
    dividends = positive_abs(values.get("dividends"), 0.0) or 0.0
    buybacks = positive_abs(values.get("buybacks"), 0.0) or 0.0
    shares = finite(values.get("diluted_shares"))
    if shares is not None and shares <= 0:
        shares = None
    fcf = ocf - capex if regime == "NON_FIN" and ocf is not None and capex is not None else None
    net_cash = cash - debt if regime == "NON_FIN" and cash is not None and debt is not None else None
    record: dict[str, Any] = {
        "ticker": ticker, "fiscal_year": year, "period_end_date": period_end,
        "fx_to_usd": fx, "revenue_native_mn": revenue,
        "gross_profit_native_mn": gross, "operating_income_native_mn": operating,
        "net_income_native_mn": net_income, "ocf_native_mn": ocf,
        "capex_native_mn": capex, "fcf_native_mn": fcf,
        "cash_and_st_native_mn": cash, "total_debt_native_mn": debt,
        "net_cash_native_mn": net_cash, "total_equity_native_mn": equity,
        "dividends_paid_native_mn": dividends, "buybacks_native_mn": buybacks,
        "diluted_shares_mn": shares,
    }
    usd_mapping = {
        "revenue_native_mn": "revenue_usd_mn", "gross_profit_native_mn": "gross_profit_usd_mn",
        "operating_income_native_mn": "operating_income_usd_mn",
        "net_income_native_mn": "net_income_usd_mn", "ocf_native_mn": "ocf_usd_mn",
        "fcf_native_mn": "fcf_usd_mn", "net_cash_native_mn": "net_cash_usd_mn",
        "total_equity_native_mn": "total_equity_usd_mn",
        "dividends_paid_native_mn": "dividends_paid_usd_mn",
        "buybacks_native_mn": "buybacks_usd_mn",
    }
    for native_key, usd_key in usd_mapping.items():
        record[usd_key] = divide(record[native_key], fx)
    record["gross_margin_pct"] = percentage(gross, revenue) if regime == "NON_FIN" else None
    record["operating_margin_pct"] = percentage(operating, revenue)
    record["net_margin_pct"] = percentage(net_income, revenue)
    roe_numerator = finite(values.get("roe_numerator"))
    roe_equity = finite(values.get("roe_equity"))
    record["roe_pct"] = percentage(net_income if roe_numerator is None else roe_numerator,
                                   equity if roe_equity is None else roe_equity)
    record["roic_pct"] = None
    record["ocf_to_ni_ratio"] = None

    if regime == "NON_FIN":
        if net_income > 0 and ocf is not None:
            record["ocf_to_ni_ratio"] = ocf / net_income
        if operating is not None and cash is not None and debt is not None:
            pretax = finite(values.get("pretax_income"))
            tax_expense = finite(values.get("tax_expense"))
            tax_assumption = finite(values.get("tax_rate_assumption"))
            if pretax is not None and pretax > 0 and tax_expense is not None and tax_expense >= 0:
                effective_tax = tax_expense / pretax
            elif tax_assumption is not None:
                effective_tax = tax_assumption / 100.0
                notes.append(f"FY{year}: ROIC uses documented tax-rate assumption {tax_assumption:g}%")
            else:
                effective_tax = 0.25
                notes.append(f"FY{year}: historical tax unavailable; ROIC uses transparent 25% fallback")
            effective_tax = min(0.30, max(0.10, effective_tax))
            nopat = operating * (1.0 - effective_tax)
            invested_capital = max(equity + debt - cash, equity * 0.25)
            if invested_capital > 0:
                record["roic_pct"] = min(120.0, max(-50.0, nopat / invested_capital * 100.0))
        if capex is None or fcf is None:
            notes.append(f"FY{year}: capex/FCF unavailable")
        if shares is None:
            notes.append(f"FY{year}: comparable diluted shares unavailable")
    elif record["roe_pct"] is None:
        notes.append(f"FY{year}: financial-regime ROE unavailable")
    record["health_score"] = health_score(record, regime)
    for key in ANNUAL_COLUMNS:
        if key not in {"ticker", "fiscal_year", "period_end_date"}:
            record[key] = rounded(record[key], 6)
    validate_annual(record, company)
    return record

def validate_annual(record: dict[str, Any], company: dict[str, Any]) -> None:
    ticker, year = record["ticker"], record["fiscal_year"]
    for key in ANNUAL_COLUMNS:
        if key in {"ticker", "period_end_date"}:
            continue
        value = record.get(key)
        if value is not None and finite(value) is None:
            raise DataQualityError(f"{ticker} FY{year}: non-finite {key}")
    required = ("revenue_native_mn", "net_income_native_mn", "total_equity_native_mn",
                "revenue_usd_mn", "net_income_usd_mn", "total_equity_usd_mn", "health_score")
    for key in required:
        if record.get(key) is None:
            raise DataQualityError(f"{ticker} FY{year}: missing required {key}")
    if not 100.0 <= record["revenue_usd_mn"] <= 1_000_000.0:
        raise DataQualityError(f"{ticker} FY{year}: revenue_usd_mn fails magnitude guard")
    if not 0 <= record["health_score"] <= 100:
        raise DataQualityError(f"{ticker} FY{year}: invalid health score")
    nonnegative = ("capex_native_mn", "dividends_paid_native_mn", "buybacks_native_mn",
                   "dividends_paid_usd_mn", "buybacks_usd_mn")
    for key in nonnegative:
        if record[key] is not None and record[key] < 0:
            raise DataQualityError(f"{ticker} FY{year}: negative {key}")
    if company["accountingRegime"] != "NON_FIN":
        null_keys = ("gross_profit_native_mn", "gross_profit_usd_mn", "gross_margin_pct",
                     "net_cash_native_mn", "net_cash_usd_mn", "roic_pct", "ocf_to_ni_ratio")
        for key in null_keys:
            if record[key] is not None:
                raise DataQualityError(f"{ticker} FY{year}: financial-regime {key} must be NULL")

def validate_year_sequence(records: list[dict[str, Any]], ticker: str) -> list[dict[str, Any]]:
    ordered = sorted(records, key=lambda row: row["fiscal_year"])[-MAX_YEARS:]
    years = [row["fiscal_year"] for row in ordered]
    if len(ordered) < 3 or len(set(years)) != len(years):
        raise DataQualityError(f"{ticker}: fewer than three unique annual records")
    if any(later - earlier != 1 for earlier, later in zip(years, years[1:])):
        raise DataQualityError(f"{ticker}: fiscal years are not consecutive: {years}")
    return ordered

def series_value(doc: dict[str, Any], section: str, key: str, index: int) -> Any:
    values = doc.get("historicalFinancials", {}).get(section, {}).get(key)
    return values[index] if isinstance(values, list) and index < len(values) else None

def load_audited_company(company: dict[str, Any], rates: dict[str, float]
                         ) -> tuple[list[dict[str, Any]], dict[str, Any] | None, list[str]]:
    ticker = safe_ticker(company["ticker"])
    doc = read_json(safe_child_path(COMPANY_DIR, f"{ticker}.json"))
    meta = doc.get("meta", {})
    if meta.get("ticker") != ticker:
        raise DataQualityError(f"{ticker}: audited JSON ticker mismatch")
    if canonical_currency(meta.get("reportingCurrency")) != company["reportingCurrency"]:
        raise DataQualityError(f"{ticker}: audited reporting currency mismatch")
    if canonical_currency(meta.get("tradingCurrency")) != company["tradingCurrency"]:
        raise DataQualityError(f"{ticker}: audited trading currency mismatch")
    years = [fiscal_year(value) for value in meta.get("fiscalYears", [])]
    if len(years) < 3:
        raise DataQualityError(f"{ticker}: audited JSON has fewer than three years")
    historical = doc.get("historicalFinancials", {})
    for section, content in historical.items():
        if section == "statementOrder" or not isinstance(content, dict):
            continue
        for key, values in content.items():
            if isinstance(values, list) and len(values) != len(years):
                raise DataQualityError(f"{ticker}: {section}.{key} is not year-aligned")
    fx = fx_rate(rates, company["reportingCurrency"])
    notes: list[str] = []
    records = []
    tax_assumption = finite(doc.get("dcfAssumptionsBase", {}).get("effectiveTaxRatePct"))

    for index, year in enumerate(years):
        capex_ppe = finite(series_value(doc, "cashFlow", "capexPPE", index))
        capex_intangible = finite(series_value(doc, "cashFlow", "capexIntangibles", index))
        capex = sum_present(capex_ppe, capex_intangible)
        if capex is None:
            capex = finite(series_value(doc, "cashFlow", "capexTotal", index))
        if capex is None:
            capex = finite(series_value(doc, "cashFlow", "capexPaidCash", index))
            if capex is not None:
                notes.append("CapEx uses capexPaidCash; FCF is uniform OCF-CapEx, not issuer-defined FCF")
        if capex is None:
            capex = finite(series_value(doc, "cashFlow", "operatingCapex", index))
        regime = company["accountingRegime"]
        if regime == "BANK":
            roe_numerator = series_value(doc, "incomeStatement", "attributableOrdinaryProfit", index)
            roe_equity = series_value(doc, "balanceSheet", "ordinaryShareholdersEquity", index)
        elif regime == "INSURER":
            roe_numerator = series_value(doc, "incomeStatement", "netProfitIFRS", index)
            roe_equity = series_value(doc, "balanceSheet", "shareholdersEquity", index)
        else:
            roe_numerator = series_value(doc, "incomeStatement", "attributableProfit", index)
            roe_equity = (
                series_value(doc, "balanceSheet", "attributableEquity", index)
                if series_value(doc, "balanceSheet", "attributableEquity", index) is not None
                else series_value(doc, "balanceSheet", "ordinaryShareholdersEquity", index)
            )
        dividends_paid = series_value(doc, "cashFlow", "dividendsPaid", index)
        if dividends_paid is None:
            dividends_paid = series_value(doc, "cashFlow", "dividendsPaidOrdinary", index)
        if dividends_paid is None:
            dividends_paid = series_value(doc, "cashFlow", "dividendsPaidCommon", index)
        values = {
            "revenue": series_value(doc, "incomeStatement", "revenueTotal", index),
            "gross": series_value(doc, "incomeStatement", "grossProfit", index),
            "operating": series_value(doc, "incomeStatement", "operatingProfitEBIT", index),
            "net_income": series_value(doc, "incomeStatement", "netProfitIFRS", index),
            "ocf": series_value(doc, "cashFlow", "operatingCashFlow_IFRS", index),
            "capex": capex,
            "cash_and_st": sum_present(
                series_value(doc, "balanceSheet", "cashAndEquivalents", index),
                series_value(doc, "balanceSheet", "termDepositsAndShortTermInvestments", index)),
            "total_debt": sum_present(
                series_value(doc, "balanceSheet", "bankBorrowingsTotal", index),
                series_value(doc, "balanceSheet", "leaseLiabilitiesTotal_IFRS16", index)),
            "total_equity": series_value(doc, "balanceSheet", "totalEquity", index),
            "dividends": dividends_paid,
            "buybacks": series_value(doc, "cashFlow", "shareBuybacks", index),
            "diluted_shares": series_value(doc, "operationalKPIs", "dilutedSharesMillion", index),
            "pretax_income": series_value(doc, "incomeStatement", "profitBeforeTax", index),
            "tax_expense": series_value(doc, "incomeStatement", "incomeTaxExpense", index),
            "tax_rate_assumption": tax_assumption,
            "roe_numerator": roe_numerator, "roe_equity": roe_equity,
        }
        records.append(finalize_annual(company, year, None, values, fx, notes))
    records = validate_year_sequence(records, ticker)
    snapshot, snapshot_note = audited_market_snapshot(company, doc, records[-1], rates)
    if snapshot_note:
        notes.append(snapshot_note)
    return records, snapshot, list(dict.fromkeys(notes))

def audited_market_snapshot(company: dict[str, Any], doc: dict[str, Any], latest: dict[str, Any],
                            rates: dict[str, float]) -> tuple[dict[str, Any] | None, str | None]:
    snapshot = doc.get("meta", {}).get("latestMarketSnapshot", {})
    price = finite(snapshot.get("referenceSharePriceHkd"))
    shares = finite(snapshot.get("dilutedSharesMillion"))
    source = snapshot.get("source", {})
    source_text = " ".join(str(source.get(key, "")) for key in ("zh", "en"))
    date_match = re.search(r"\b20\d{2}-\d{2}-\d{2}\b", source_text)
    if price is None or price <= 0 or shares is None or shares <= 0 or not date_match:
        return None, "Audited market snapshot lacks positive price/shares or ISO date; valuation left NULL"
    snapshot_date = date_match.group(0)
    try:
        date.fromisoformat(snapshot_date)
    except ValueError:
        return None, "Audited market snapshot date is invalid; valuation left NULL"
    trading = company["tradingCurrency"]
    market_cap = price * shares / fx_rate(rates, trading)
    pe = divide(market_cap, latest["net_income_usd_mn"]) if latest["net_income_usd_mn"] > 0 else None
    pb = divide(market_cap, latest["total_equity_usd_mn"]) if latest["total_equity_usd_mn"] > 0 else None
    pfcf = divide(market_cap, latest["fcf_usd_mn"]) if (latest["fcf_usd_mn"] or 0) > 0 else None
    dividend_yield = percentage(latest["dividends_paid_usd_mn"], market_cap)
    return {
        "ticker": company["ticker"], "snapshot_date": snapshot_date,
        "share_price": price, "trading_currency": trading,
        "market_cap_usd_mn": market_cap, "pe_ttm": pe, "pb_latest": pb,
        "pfcf_latest": pfcf, "dividend_yield_pct": dividend_yield,
    }, "Market cap uses compatibility snapshot shares; check period-end versus weighted-average basis"

class RateLimiter:
    """A 0.2-0.3 second gap before successive yfinance attribute requests."""
    def __init__(self) -> None:
        self.last_request = 0.0

    def wait(self) -> None:
        elapsed = time.monotonic() - self.last_request
        delay = random.uniform(0.2, 0.3) - elapsed
        if delay > 0:
            time.sleep(delay)
        self.last_request = time.monotonic()

def period_iso(column: Any) -> str:
    try:
        if hasattr(column, "date"):
            column = column.date()
        if hasattr(column, "isoformat"):
            return column.isoformat()[:10]
        text = str(column)
        date.fromisoformat(text[:10])
        return text[:10]
    except (TypeError, ValueError) as exc:
        raise DataQualityError(f"Invalid yfinance statement column: {column!r}") from exc

def serialize_statements(frames: dict[str, Any]) -> list[dict[str, Any]]:
    by_period: dict[str, dict[str, Any]] = {}
    for section, frame in frames.items():
        if frame is None or getattr(frame, "empty", True):
            continue
        for column in frame.columns:
            period = period_iso(column)
            entry = by_period.setdefault(period, {
                "fiscalYear": fiscal_year(period[:4]), "periodEndDate": period,
                "incomeStatement": {}, "balanceSheet": {}, "cashFlow": {},
            })
            for label, value in frame[column].items():
                entry[section][str(label)] = raw_scalar(value)
    if not by_period:
        raise DataQualityError("yfinance returned no annual statements")
    return [by_period[key] for key in sorted(by_period, reverse=True)[:MAX_YEARS]]


def fetch_yfinance_raw(company: dict[str, Any], limiter: RateLimiter) -> dict[str, Any]:
    """Fetch one non-flagship with at most three exponential-backoff attempts."""
    try:
        import yfinance as yf
    except ImportError as exc:
        raise RuntimeError("yfinance is required for non-flagship companies") from exc
    ticker = company["ticker"]
    last_error: Exception | None = None
    for attempt in range(1, 4):
        try:
            obj = yf.Ticker(company["yfinanceSymbol"])
            frames = {}
            for section, attribute in (("incomeStatement", "income_stmt"),
                                       ("balanceSheet", "balance_sheet"), ("cashFlow", "cashflow")):
                limiter.wait()
                frames[section] = getattr(obj, attribute)
            financials = serialize_statements(frames)
            info: dict[str, Any] = {}
            info_error = None
            try:
                limiter.wait()
                raw_info = obj.info or {}
                for key in ("financialCurrency", "currency", "marketCap", "regularMarketPrice",
                            "currentPrice", "previousClose", "regularMarketTime", "trailingPE",
                            "priceToBook", "dividendYield", "trailingAnnualDividendYield",
                            "sharesOutstanding"):
                    info[key] = raw_scalar(raw_info.get(key))
            except Exception as exc:  # Statements remain usable without info.
                info_error = f"{type(exc).__name__}: {exc}"
            return {"schemaVersion": CACHE_SCHEMA_VERSION, "ticker": ticker,
                    "yfinanceSymbol": company["yfinanceSymbol"], "source": "YFINANCE",
                    "fetchedAtUtc": utc_now(), "financials": financials,
                    "info": info, "infoError": info_error}
        except Exception as exc:
            last_error = exc
            if attempt < 3:
                time.sleep(0.5 * (2 ** (attempt - 1)) + random.uniform(0.0, 0.2))
    raise RuntimeError(f"{ticker}: yfinance failed after 3 attempts: {last_error}")

def cache_path(ticker: str) -> Path:
    safe_t = safe_ticker(ticker)
    return safe_child_path(CACHE_DIR, f"{safe_t}.json")

def read_valid_cache(company: dict[str, Any]) -> dict[str, Any] | None:
    path = cache_path(company["ticker"])
    if not path.exists():
        return None
    try:
        raw = read_json(path)
        if (raw.get("schemaVersion") == CACHE_SCHEMA_VERSION
                and raw.get("ticker") == company["ticker"]
                and raw.get("yfinanceSymbol") == company["yfinanceSymbol"]
                and raw.get("source") == "YFINANCE"
                and isinstance(raw.get("financials"), list) and raw["financials"]):
            return raw
    except (OSError, ValueError, TypeError):
        pass
    return None

def atomic_write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as handle:
            json.dump(payload, handle, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    except Exception:
        try:
            os.unlink(temporary)
        except OSError:
            pass
        raise

def raw_value(raw_year: dict[str, Any], section: str, aliases: Iterable[str]) -> float | None:
    return pick(raw_year.get(section, {}), aliases)

def million(value: Any) -> float | None:
    number = finite(value)
    return None if number is None else number / 1_000_000.0

def normalize_yfinance_company(company: dict[str, Any], raw: dict[str, Any], rates: dict[str, float]
                               ) -> tuple[list[dict[str, Any]], dict[str, Any] | None, list[str]]:
    ticker, notes = company["ticker"], []
    info = raw.get("info", {})
    reported = canonical_currency(info.get("financialCurrency"))
    traded = canonical_currency(info.get("currency"))
    # SMIC's FY2025 HKEX annual report explicitly identifies USD as its
    # presentation currency; yfinance mislabels the otherwise USD-denominated
    # raw statements as CNY/RMB. Keep this correction deliberately issuer-specific.
    if ticker == "0981.HK" and reported == "RMB" and company["reportingCurrency"] == "USD":
        reported = "USD"
        notes.append("SMIC yfinance financialCurrency RMB overridden to USD per its HKEX FY2025 annual report")
    if reported and reported != company["reportingCurrency"]:
        raise DataQualityError(f"{ticker}: yfinance financialCurrency {reported} != universe {company['reportingCurrency']}")
    if traded and traded != company["tradingCurrency"]:
        raise DataQualityError(f"{ticker}: yfinance trading currency {traded} != universe {company['tradingCurrency']}")
    if not reported:
        notes.append("yfinance financialCurrency absent; universe reportingCurrency used")
    if not traded:
        notes.append("yfinance trading currency absent; universe tradingCurrency used")
    if raw.get("infoError"):
        notes.append("yfinance info unavailable; market snapshot may be incomplete")
    fx = fx_rate(rates, company["reportingCurrency"])
    records = []
    for raw_year in raw.get("financials", []):
        year = fiscal_year(raw_year.get("fiscalYear", raw_year.get("periodEndDate", "")[:4]))
        cash_direct = raw_value(raw_year, "balanceSheet", (
            "Cash Cash Equivalents And Short Term Investments", "Cash Equivalents And Short Term Investments"))
        cash_fallback = sum_present(
            raw_value(raw_year, "balanceSheet", ("Cash And Cash Equivalents", "Cash Cash Equivalents And Federal Funds Sold")),
            raw_value(raw_year, "balanceSheet", ("Short Term Investments", "Other Short Term Investments")))
        debt_direct = raw_value(raw_year, "balanceSheet", ("Total Debt",))
        debt_fallback = sum_present(
            raw_value(raw_year, "balanceSheet", ("Current Debt And Capital Lease Obligation",)),
            raw_value(raw_year, "balanceSheet", ("Long Term Debt And Capital Lease Obligation",)))
        if debt_fallback is None:
            debt_fallback = sum_present(
                raw_value(raw_year, "balanceSheet", ("Current Debt",)),
                raw_value(raw_year, "balanceSheet", ("Long Term Debt",)),
                raw_value(raw_year, "balanceSheet", ("Capital Lease Obligations",)))
        shares = raw_value(raw_year, "incomeStatement", ("Diluted Average Shares", "Basic Average Shares"))
        if shares is None:
            shares = raw_value(raw_year, "balanceSheet", ("Ordinary Shares Number", "Share Issued"))
        net_income = raw_value(raw_year, "incomeStatement", (
            "Net Income", "Net Income Common Stockholders", "Net Income Including Noncontrolling Interests",
            "Net Income Continuous Operations"))
        common_income = raw_value(raw_year, "incomeStatement", ("Net Income Common Stockholders", "Net Income"))

        values = {
            "revenue": million(raw_value(raw_year, "incomeStatement", ("Total Revenue", "Operating Revenue"))),
            "gross": million(raw_value(raw_year, "incomeStatement", ("Gross Profit",))),
            "operating": million(raw_value(raw_year, "incomeStatement", (
                "Operating Income", "Operating Income Loss", "EBIT"))),
            "net_income": million(net_income),
            "ocf": million(raw_value(raw_year, "cashFlow", (
                "Operating Cash Flow", "Total Cash From Operating Activities",
                "Cash Flow From Continuing Operating Activities"))),
            "capex": million(raw_value(raw_year, "cashFlow", (
                "Capital Expenditure", "Capital Expenditures", "Purchase Of PPE"))),
            "cash_and_st": million(cash_direct if cash_direct is not None else cash_fallback),
            "total_debt": million(debt_direct if debt_direct is not None else debt_fallback),
            "total_equity": million(raw_value(raw_year, "balanceSheet", (
                "Stockholders Equity", "Common Stock Equity", "Total Equity Gross Minority Interest",
                "Total Stockholder Equity"))),
            "dividends": million(raw_value(raw_year, "cashFlow", (
                "Cash Dividends Paid", "Common Stock Dividend Paid", "Dividends Paid"))),
            "buybacks": million(raw_value(raw_year, "cashFlow", (
                "Repurchase Of Capital Stock", "Repurchase Of Stock", "Common Stock Repurchased"))),
            "diluted_shares": million(shares),
            "pretax_income": million(raw_value(raw_year, "incomeStatement", ("Pretax Income",))),
            "tax_expense": million(raw_value(raw_year, "incomeStatement", ("Tax Provision", "Income Tax Expense"))),
            "roe_numerator": million(common_income),
            "roe_equity": million(raw_value(raw_year, "balanceSheet", (
                "Stockholders Equity", "Common Stock Equity", "Total Stockholder Equity"))),
        }
        records.append(finalize_annual(company, year, raw_year.get("periodEndDate"), values, fx, notes))
    records = validate_year_sequence(records, ticker)
    snapshot, snapshot_note = yfinance_market_snapshot(company, raw, records[-1], rates)
    if snapshot_note:
        notes.append(snapshot_note)
    return records, snapshot, list(dict.fromkeys(notes))

def yfinance_market_snapshot(company: dict[str, Any], raw: dict[str, Any], latest: dict[str, Any],
                             rates: dict[str, float]) -> tuple[dict[str, Any] | None, str | None]:
    info = raw.get("info", {})
    price = next((finite(info.get(key)) for key in ("regularMarketPrice", "currentPrice", "previousClose")
                  if finite(info.get(key)) is not None and finite(info.get(key)) > 0), None)
    market_cap_raw = finite(info.get("marketCap"))
    shares_outstanding = finite(info.get("sharesOutstanding"))
    if market_cap_raw is None and price is not None and shares_outstanding is not None:
        market_cap_raw = price * shares_outstanding
    if price is None or market_cap_raw is None or market_cap_raw <= 0:
        return None, "No positive real yfinance price/market cap; valuation left NULL"
    market_cap = market_cap_raw / 1_000_000.0 / fx_rate(rates, company["tradingCurrency"])
    market_time = finite(info.get("regularMarketTime"))
    if market_time is not None and market_time > 0:
        snapshot_date = datetime.fromtimestamp(market_time, tz=timezone.utc).date().isoformat()
    else:
        snapshot_date = str(raw.get("fetchedAtUtc", utc_now()))[:10]
    # Current yfinance quote info returns dividendYield as a percentage
    # (for example 0.93 means 0.93%), while the legacy trailing annual field
    # is a fraction. Never multiply the current field a second time.
    dividend_yield = finite(info.get("dividendYield"))
    if dividend_yield is None:
        trailing_yield = finite(info.get("trailingAnnualDividendYield"))
        dividend_yield = trailing_yield * 100.0 if trailing_yield is not None else None
    if dividend_yield is None:
        dividend_yield = percentage(latest["dividends_paid_usd_mn"], market_cap)
    pe = finite(info.get("trailingPE"))
    if pe is None and latest["net_income_usd_mn"] > 0:
        pe = divide(market_cap, latest["net_income_usd_mn"])
    pb = finite(info.get("priceToBook"))
    if pb is None and latest["total_equity_usd_mn"] > 0:
        pb = divide(market_cap, latest["total_equity_usd_mn"])
    pfcf = divide(market_cap, latest["fcf_usd_mn"]) if (latest["fcf_usd_mn"] or 0) > 0 else None
    return {
        "ticker": company["ticker"], "snapshot_date": snapshot_date,
        "share_price": price, "trading_currency": company["tradingCurrency"],
        "market_cap_usd_mn": market_cap, "pe_ttm": pe, "pb_latest": pb,
        "pfcf_latest": pfcf, "dividend_yield_pct": dividend_yield,
    }, None

def insert_rows(conn: sqlite3.Connection, table: str, columns: list[str],
                rows: list[dict[str, Any]]) -> None:
    if not rows:
        return
    placeholders = ",".join("?" for _ in columns)
    sql = f"INSERT INTO {table} ({','.join(columns)}) VALUES ({placeholders})"
    conn.executemany(sql, [[row.get(column) for column in columns] for row in rows])

def extract_view_sources(sql: str) -> dict[str, str]:
    sources = {}
    for key, view_name in VIEW_NAMES.items():
        match = re.search(rf"CREATE\s+VIEW\s+{re.escape(view_name)}\b.*?;", sql,
                          re.DOTALL | re.IGNORECASE)
        if not match:
            raise DataQualityError(f"Cannot extract {view_name} from views.sql")
        sources[key] = match.group(0).strip()
    return sources

def query_dicts(conn: sqlite3.Connection, sql: str) -> list[dict[str, Any]]:
    cursor = conn.execute(sql)
    return [dict(zip((column[0] for column in cursor.description), row)) for row in cursor.fetchall()]

def build_database(dimensions: list[dict[str, Any]], annuals: list[dict[str, Any]],
                   snapshots: list[dict[str, Any]], audits: list[dict[str, Any]]) -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8-sig"))
    conn.executescript(VIEWS_PATH.read_text(encoding="utf-8-sig"))
    with conn:
        insert_rows(conn, "dim_companies", DIM_COLUMNS, dimensions)
        insert_rows(conn, "fact_annual_financials", ANNUAL_COLUMNS, annuals)
        insert_rows(conn, "market_valuation_snapshots", SNAPSHOT_COLUMNS, snapshots)
        insert_rows(conn, "etl_quality_audit", AUDIT_COLUMNS, audits)
    for view_name in VIEW_NAMES.values():
        conn.execute(f"SELECT * FROM {view_name} LIMIT 1").fetchall()
    return conn


def export_outputs(conn: sqlite3.Connection, universe: dict[str, Any], rates: dict[str, float],
                   annuals: list[dict[str, Any]], audits: list[dict[str, Any]],
                   failures: list[dict[str, str]], requested_count: int,
                   partial_selection: bool) -> dict[str, Any]:
    tab1 = query_dicts(conn, "SELECT * FROM vw_tab1_profit_power ORDER BY ticker")
    tab2 = query_dicts(conn, "SELECT * FROM vw_tab2_health_capital ORDER BY ticker")
    tab3 = query_dicts(conn, "SELECT * FROM vw_tab3_compounder_seed ORDER BY ticker")
    series_by_ticker: dict[str, list[dict[str, Any]]] = {}
    for row in sorted(annuals, key=lambda item: (item["ticker"], item["fiscal_year"])):
        series_by_ticker.setdefault(row["ticker"], []).append({
            "fy": row["fiscal_year"], "revUsdMn": rounded(row["revenue_usd_mn"], 1),
            "niUsdMn": rounded(row["net_income_usd_mn"], 1),
            "healthScore": rounded(row["health_score"], 1),
            "sharesMn": rounded(row["diluted_shares_mn"], 2),
        })
    for row in tab2:
        row["series"] = series_by_ticker.get(row["ticker"], [])
    market_counts = Counter(row["market"] for row in tab1)
    years = [row["fiscal_year"] for row in annuals]
    quality_counts = Counter(row["quality_grade"] for row in audits)
    snapshot_count = conn.execute("SELECT COUNT(*) FROM market_valuation_snapshots").fetchone()[0]
    quality_summary = {
        "status": "PASS" if not failures else "PARTIAL",
        "requestedCompanyCount": requested_count, "loadedCompanyCount": len(tab1),
        "annualRecordCount": len(annuals), "marketSnapshotCount": snapshot_count,
        "goldAudited": quality_counts["GOLD_AUDITED"],
        "passClean": quality_counts["PASS_CLEAN"], "passPartial": quality_counts["PASS_PARTIAL"],
        "partialSelection": partial_selection, "excluded": failures,
    }
    payload = {
        "schemaVersion": "1.0", "generatedAtUtc": utc_now(),
        "companyCount": len(tab1),
        "marketBreakdown": {"US": market_counts["US"], "HKEX": market_counts["HKEX"]},
        "fiscalYearSpan": [min(years), max(years)] if years else [],
        "fxRatesToUsd": {key: rates[key] for key in ("USD", "HKD", "RMB", "EUR", "TWD", "JPY", "GBP")},
        "sectors": universe["sectors"],
        "sqlViewsSource": extract_view_sources(VIEWS_PATH.read_text(encoding="utf-8-sig")),
        "tab1ProfitPower": tab1, "tab2HealthCapital": tab2,
        "tab3CompounderSeeds": tab3, "qualitySummary": quality_summary,
        "qualityAudit": sorted(audits, key=lambda row: row["ticker"]),
    }
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    DATASET_PATH.write_text(
        json.dumps(payload, ensure_ascii=False, allow_nan=False, separators=(",", ":")) + "\n",
        encoding="utf-8", newline="\n")
    size = DATASET_PATH.stat().st_size
    if size >= MAX_JSON_BYTES:
        print(f"WARNING: {DATASET_PATH.name} is {size} bytes, above the 450 KB target", file=sys.stderr)
    csv_columns = ["ticker", "name_zh", "name_en", "market", "sector_code",
                   "accounting_std", "reporting_currency", "trading_currency", "accounting_regime",
                   "has_deep_dive", "batch_tier", *ANNUAL_COLUMNS[1:], "quality_grade", "data_source", "audit_note"]
    csv_rows = query_dicts(conn, """
        SELECT c.ticker, c.name_zh, c.name_en, c.market, c.sector_code,
               c.accounting_std, c.reporting_currency, c.trading_currency, c.accounting_regime,
               c.has_deep_dive, c.batch_tier, f.*, q.quality_grade, c.data_source, q.audit_note
        FROM fact_annual_financials f
        JOIN dim_companies c ON c.ticker = f.ticker
        JOIN etl_quality_audit q ON q.ticker = f.ticker
        ORDER BY c.ticker, f.fiscal_year
    """)
    safe_rows = [{key: safe_csv_cell(row.get(key)) for key in csv_columns} for row in csv_rows]
    with CSV_PATH.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=csv_columns, extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        writer.writerows(safe_rows)
    return {"datasetBytes": size, **quality_summary}

def positive_int(value: str) -> int:
    parsed = int(value)
    if parsed < 1:
        raise argparse.ArgumentTypeError("must be >= 1")
    return parsed

def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build the audited/yfinance /vault/ static dataset")
    parser.add_argument("--refresh", action="store_true",
                        help="Force fresh yfinance retrieval for selected non-flagships")
    parser.add_argument("--tickers",
                        help="Comma-separated universe tickers to refresh; rebuilds the full selected tier dataset")
    parser.add_argument("--max-tier", type=positive_int, help="Include companies with batchTier <= N")
    parser.add_argument("--incremental", action="store_true", help=argparse.SUPPRESS)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    universe = load_universe()
    companies = universe["companies"]
    if args.max_tier is not None:
        companies = [company for company in companies if company["batchTier"] <= args.max_tier]
    selected_tickers = None
    if args.tickers:
        selected_tickers = {item.strip() for item in args.tickers.split(",") if item.strip()}
        known = {company["ticker"] for company in universe["companies"]}
        unknown = sorted(selected_tickers - known)
        if unknown:
            raise DataQualityError(f"Unknown --tickers: {', '.join(unknown)}")
        # Refresh only the named non-flagships, but always rebuild the complete
        # dataset so a diagnostic single-ticker run cannot overwrite the site
        # with an accidental one-company bundle.
    if not companies:
        raise DataQualityError("No companies selected")
    rates = load_fx_rates()
    limiter = RateLimiter()
    dimensions, annuals, snapshots, audits, failures = [], [], [], [], []
    for index, company in enumerate(companies, 1):
        ticker = company["ticker"]
        print(f"[{index}/{len(companies)}] {ticker}", flush=True)
        try:
            if company["hasDeepDive"]:
                records, snapshot, notes = load_audited_company(company, rates)
                source, grade = "AUDITED_WORKBENCH", "GOLD_AUDITED"
            else:
                force_refresh = args.refresh or (selected_tickers is not None and ticker in selected_tickers)
                cached = None if force_refresh else read_valid_cache(company)
                if cached is None:
                    raw = fetch_yfinance_raw(company, limiter)
                    atomic_write_json(cache_path(ticker), raw)
                else:
                    raw = cached
                records, snapshot, notes = normalize_yfinance_company(company, raw, rates)
                source = "YFINANCE"
                grade = "PASS_PARTIAL" if notes or snapshot is None else "PASS_CLEAN"
            records = validate_year_sequence(records, ticker)
            dimensions.append(dimension_record(company, source))
            annuals.extend(records)
            if snapshot is not None:
                for key in SNAPSHOT_COLUMNS:
                    if key not in {"ticker", "snapshot_date", "trading_currency"}:
                        snapshot[key] = rounded(snapshot[key], 6)
                snapshots.append(snapshot)
            audits.append({
                "ticker": ticker, "years_covered": len(records),
                "min_fiscal_year": records[0]["fiscal_year"],
                "max_fiscal_year": records[-1]["fiscal_year"],
                "source_tag": source, "quality_grade": grade,
                "audit_note": "; ".join(notes) if notes else None,
            })
        except Exception as exc:
            failures.append({"ticker": ticker, "reason": f"{type(exc).__name__}: {exc}"})
            print(f"ERROR {ticker}: {exc}", file=sys.stderr, flush=True)
    if not annuals:
        for failure in failures:
            print(failure, file=sys.stderr)
        return 1
    conn = build_database(dimensions, annuals, snapshots, audits)
    try:
        summary = export_outputs(conn, universe, rates, annuals, audits, failures, len(companies),
                                 partial_selection=args.max_tier is not None)
    finally:
        conn.close()
    print(json.dumps(summary, ensure_ascii=False, allow_nan=False, separators=(",", ":")))
    print(f"Wrote {DATASET_PATH.relative_to(ROOT)} and {CSV_PATH.relative_to(ROOT)}")
    return 0

if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (DataQualityError, RuntimeError) as exc:
        print(f"FATAL: {exc}", file=sys.stderr)
        raise SystemExit(2)
