#!/usr/bin/env python3
"""Read-only, standard-library acceptance validation for the vault v2 pipeline.

Python 3.12 is required. No builder, browser, network client, or database file is
used. SQL replay is performed exclusively in an in-memory SQLite database.
"""

from __future__ import annotations

import argparse
import csv
import functools
import hashlib
import json
import math
import re
import sqlite3
import subprocess
import sys
from pathlib import Path, PurePosixPath
from typing import Any, Callable

ROOT = Path(__file__).resolve().parents[2]
VAULT = ROOT / "vault"
DATA = VAULT / "data"
INDEX = DATA / "index.json"
QUANTIME = DATA / "quantime_catalog.json"
CSV_PATH = DATA / "vault_clean_v2.csv"
DETAILS = DATA / "details"
UNIVERSE = VAULT / "pipeline" / "universe_v2.json"
AUDIT = VAULT / "pipeline" / "audit_report.md"
SCHEMA = VAULT / "sql" / "schema_v2.sql"
VIEWS = VAULT / "sql" / "views_v2.sql"
COMPANY_REGISTRY = ROOT / "data" / "companies.json"
MISSING = object()
VIEW_NAMES = ("vw_tab1_profit_power", "vw_tab2_health_capital", "vw_tab3_compounder_seed")
TRACKS = {"GENERAL", "FINANCIAL", "REIT", "UTILITY"}
INDEX_REQUIRED = {
    "ticker", "nameZh", "nameEn", "market", "indices", "indexStatus", "sector",
    "subsectorZh", "subsectorEn", "track", "subRegime", "tier", "std", "repCurr",
    "trdCurr", "hasDeepDive", "deepDiveUrl", "detailPath", "source", "grade", "fy",
    "years", "revUsdMn", "revNativeMn", "niUsdMn", "niNativeMn", "gm", "om", "nm",
    "cr", "ocfNi", "cq", "gProfitRank", "sProfitRank", "hs", "hsDelta", "ht",
    "ncUsdMn", "ncNativeMn", "avgCr", "scPct", "capRetUsdMn", "capRetNiPct", "cmp",
    "gHealthRank", "sHealthRank", "seedProfitUsdMn", "sharesMn", "revCagrPct",
    "buybackShrinkPct", "price", "mcapUsdMn", "pe", "pb", "pfcf", "divYield",
    "snapDate", "roicPct",
}
ANNUAL_REQUIRED = {
    "fiscalYear", "periodEndDate", "fxToUsd", "revenueNativeMn", "grossProfitNativeMn",
    "operatingIncomeNativeMn", "netIncomeNativeMn", "ocfNativeMn", "capexNativeMn",
    "fcfNativeMn", "cashAndStNativeMn", "totalDebtNativeMn", "netCashNativeMn",
    "totalAssetsNativeMn", "totalEquityNativeMn", "dividendsPaidNativeMn",
    "buybacksNativeMn", "dilutedSharesMn", "revenueUsdMn", "grossProfitUsdMn",
    "operatingIncomeUsdMn", "netIncomeUsdMn", "ocfUsdMn", "fcfUsdMn", "netCashUsdMn",
    "totalAssetsUsdMn", "totalEquityUsdMn", "dividendsPaidUsdMn", "buybacksUsdMn",
    "grossMarginPct", "operatingMarginPct", "netMarginPct", "roePct", "roicPct",
    "ocfToNiRatio", "healthScore",
}
ANNUAL_NONNULL = {
    "fiscalYear", "fxToUsd", "revenueNativeMn", "netIncomeNativeMn", "totalEquityNativeMn",
    "revenueUsdMn", "netIncomeUsdMn", "totalEquityUsdMn", "healthScore",
}
SNAPSHOT_REQUIRED = {
    "snapshotDate", "sharePrice", "tradingCurrency", "marketCapUsdMn", "peTtm",
    "pbLatest", "pfcfLatest", "dividendYieldPct",
}
BASE_CSV_COLUMNS = {
    "ticker", "name_zh", "name_en", "market", "sector_code", "accounting_std",
    "reporting_currency", "trading_currency", "track", "sub_regime", "trust_tier",
    "indices_json", "index_status", "has_deep_dive", "data_source", "audit_note",
    "fiscal_year", "period_end_date", "fx_to_usd", "revenue_native_mn",
    "net_income_native_mn", "total_equity_native_mn", "revenue_usd_mn",
    "net_income_usd_mn", "total_equity_usd_mn", "health_score",
}
CSV_CORE_NUMERIC = {
    "fiscal_year", "fx_to_usd", "revenue_native_mn", "net_income_native_mn",
    "total_equity_native_mn", "revenue_usd_mn", "net_income_usd_mn",
    "total_equity_usd_mn", "health_score",
}
FINANCIAL_INDEX_NULLS = ("gm", "ncUsdMn", "ocfNi", "roicPct")
FINANCIAL_ANNUAL_NULLS = (
    "grossProfitNativeMn", "grossProfitUsdMn", "grossMarginPct", "netCashNativeMn",
    "netCashUsdMn", "roicPct", "ocfToNiRatio",
)
CURRENCY_SPOT_CHECKS = {
    "TSM.US": ("TWD", "USD"), "ASML.US": ("EUR", "USD"),
    "0700.HK": ("RMB", "HKD"), "9988.HK": ("RMB", "HKD"),
    "0005.HK": ("USD", "HKD"), "1299.HK": ("USD", "HKD"),
    "0981.HK": ("USD", "HKD"), "0823.HK": ("HKD", "HKD"),
    "0002.HK": ("HKD", "HKD"),
}
QUANTIME_COMPANY_KEYS = {
    "ticker", "vaultTicker", "nameZh", "nameEn", "market", "indices", "indexStatus",
    "sector", "track", "subRegime", "tier", "repCurr", "trdCurr", "fy", "gm", "om",
    "nm", "cr", "ocfNi", "cq", "hs", "hsDelta", "ht", "ncUsdMn", "scPct", "cmp",
    "sharesMn", "profitUsdMn", "deepDive",
}
QUANTIME_TOP_KEYS = {"schemaVersion", "generatedAtUtc", "companyCount", "companies", "encoding", "fields"}
PROTECTED_V1 = (
    ".github/workflows/deploy-pages.yml", "vault/index.html", "vault/vault.css",
    "vault/locales.json", "vault/js/vault-page.js", "vault/js/vault-engine.js",
    "vault/data/vault_dataset.json", "vault/data/vault_clean.csv", "vault/sql/schema.sql",
    "vault/sql/views.sql", "vault/pipeline/universe.json", "vault/pipeline/build_vault.py",
    "research/scripts/validate_vault.py", "data/companies.json", "index.html",
)


@functools.lru_cache(maxsize=4096)
def rel(path: Path) -> str:
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except (OSError, ValueError):
        return str(path)


class Group:
    def __init__(self, title: str) -> None:
        self.title = title
        self.failures: list[str] = []
        self.notes: list[str] = []
        self.failure_count = 0

    def fail(self, path: str, message: str) -> None:
        self.failure_count += 1
        if len(self.failures) < 120:
            self.failures.append(f"{path}: {message}")
        elif len(self.failures) == 120:
            self.failures.append("additional failures suppressed")

    def check(self, condition: bool, path: str, message: str) -> bool:
        if not condition:
            self.fail(path, message)
        return condition

    def note(self, text: str) -> None:
        self.notes.append(text)


class DuplicateKey(ValueError):
    pass


def no_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise DuplicateKey(f"duplicate object key {key!r}")
        result[key] = value
    return result


def reject_constant(token: str) -> None:
    raise ValueError(f"non-finite constant {token!r}")


def finite_float(token: str) -> float:
    value = float(token)
    if not math.isfinite(value):
        raise ValueError("floating-point overflow")
    return value


def load_json(path: Path, group: Group) -> Any:
    try:
        return json.loads(
            path.read_text(encoding="utf-8-sig"), parse_constant=reject_constant,
            parse_float=finite_float, object_pairs_hook=no_duplicate_keys,
        )
    except (OSError, UnicodeError, ValueError) as exc:
        group.fail(rel(path), f"required strict JSON input unavailable or invalid: {exc}")
        return None


def finite(value: Any) -> bool:
    return not isinstance(value, bool) and isinstance(value, (int, float)) and math.isfinite(value)


def close(actual: Any, expected: Any, tolerance: float = 0.051) -> bool:
    if actual is None or expected is None:
        return actual is expected
    if not finite(actual) or not finite(expected):
        return False
    return math.isclose(float(actual), float(expected), rel_tol=1e-5, abs_tol=tolerance)


def snake_camel(name: str) -> str:
    head, *tail = name.split("_")
    return head + "".join(part.capitalize() for part in tail)


class Store:
    def __init__(self) -> None:
        self.details: dict[str, dict[str, Any]] = {}
        self.details_loaded = False
        self.protected_hashes: dict[str, str] = {}


def company_rows(index: Any, group: Group) -> dict[str, dict[str, Any]]:
    if not isinstance(index, dict) or not isinstance(index.get("companies"), list):
        group.fail(rel(INDEX), "companies must be an array")
        return {}
    result: dict[str, dict[str, Any]] = {}
    raw_rows = index["companies"]
    if index.get("encoding") == "columnar":
        fields = index.get("fields")
        if not isinstance(fields, list) or not fields or any(not isinstance(field, str) for field in fields):
            group.fail(rel(INDEX), "columnar fields must be a non-empty string array")
            return {}
        raw_rows = [dict(zip(fields, row)) if isinstance(row, list) and len(row) == len(fields) else row for row in raw_rows]
    for position, row in enumerate(raw_rows):
        path = f"{rel(INDEX)}.companies[{position}]"
        if not isinstance(row, dict) or not isinstance(row.get("ticker"), str) or not row["ticker"]:
            group.fail(path, "company row requires a non-empty ticker")
            continue
        ticker = row["ticker"]
        if ticker in result:
            group.fail(path, f"duplicate ticker {ticker}")
            continue
        result[ticker] = row
    return result


def annuals_for(detail: dict[str, Any], path: str, group: Group) -> list[dict[str, Any]]:
    annuals = detail.get("annuals")
    if not isinstance(annuals, list) or not annuals:
        group.fail(f"{path}.annuals", "must be a non-empty array")
        return []
    return [row for row in annuals if isinstance(row, dict)]


def ensure_details(store: Store, companies: dict[str, dict[str, Any]], group: Group) -> None:
    if store.details_loaded:
        return
    store.details_loaded = True
    seen_paths: set[str] = set()
    for ticker, company in companies.items():
        raw = company.get("detailPath")
        if not isinstance(raw, str):
            group.fail(f"{rel(INDEX)}[{ticker}].detailPath", "must be a string")
            continue
        pure = PurePosixPath(raw)
        market_dir = "us" if company.get("market") == "US" else "hk"
        expected = f"details/{market_dir}/{ticker}.json"
        if pure.is_absolute() or ".." in pure.parts or raw != expected:
            group.fail(f"{rel(INDEX)}[{ticker}].detailPath", f"expected safe path {expected}")
            continue
        if raw in seen_paths:
            group.fail(f"{rel(INDEX)}[{ticker}].detailPath", "duplicate detail path")
        seen_paths.add(raw)
        path = DATA / Path(*pure.parts)
        detail = load_json(path, group)
        if isinstance(detail, dict):
            store.details[ticker] = detail


def latest_annual(detail: dict[str, Any] | None) -> dict[str, Any] | None:
    if not detail or not isinstance(detail.get("annuals"), list):
        return None
    valid = [row for row in detail["annuals"] if isinstance(row, dict) and isinstance(row.get("fiscalYear"), int)]
    return max(valid, key=lambda row: row["fiscalYear"]) if valid else None


def check_scale_and_coverage(group: Group, store: Store) -> None:
    index = load_json(INDEX, group)
    universe = load_json(UNIVERSE, group)
    companies = company_rows(index, group)
    group.check(len(companies) >= 550, rel(INDEX), f"loaded company count {len(companies)} is below 550")
    if isinstance(index, dict):
        group.check(index.get("schemaVersion") == "2.0", rel(INDEX), "schemaVersion must be 2.0")
        group.check(index.get("companyCount") == len(companies), rel(INDEX), "companyCount does not match unique companies")
    ensure_details(store, companies, group)
    short: list[str] = []
    all_years: list[int] = []
    for ticker, company in companies.items():
        detail = store.details.get(ticker)
        if detail is None:
            continue
        annuals = annuals_for(detail, f"details[{ticker}]", group)
        years = [row.get("fiscalYear") for row in annuals]
        if any(not isinstance(year, int) or isinstance(year, bool) for year in years):
            group.fail(f"details[{ticker}].annuals", "fiscalYear must be an integer")
            continue
        if len(set(years)) != len(years) or years != sorted(years):
            group.fail(f"details[{ticker}].annuals", f"years must be unique and ascending: {years}")
        if years and years != list(range(years[0], years[-1] + 1)):
            group.fail(f"details[{ticker}].annuals", f"non-consecutive years: {years}")
        if len(years) > 5:
            group.fail(f"details[{ticker}].annuals", "more than five annual records")
        if len(years) < 3:
            short.append(ticker)
        all_years.extend(years)
        group.check(company.get("fy") == (years[-1] if years else None), f"{rel(INDEX)}[{ticker}].fy", "latest fiscal year mismatch")
        group.check(company.get("years") == len(years), f"{rel(INDEX)}[{ticker}].years", "annual count mismatch")
    if companies:
        ratio = len(short) / len(companies)
        group.check(ratio < 0.03, rel(AUDIT), f"companies with fewer than three years: {ratio:.3%} >= 3%")
    try:
        audit_text = AUDIT.read_text(encoding="utf-8-sig")
        for ticker in short:
            group.check(ticker in audit_text, rel(AUDIT), f"short-history company {ticker} is not listed")
    except (OSError, UnicodeError) as exc:
        group.fail(rel(AUDIT), f"required audit report unavailable or invalid: {exc}")
    requested: dict[str, dict[str, Any]] = {}
    if isinstance(universe, dict) and isinstance(universe.get("companies"), list):
        for row in universe["companies"]:
            if isinstance(row, dict) and isinstance(row.get("ticker"), str):
                requested[row["ticker"]] = row
    else:
        group.fail(rel(UNIVERSE), "companies must be an array")
    for label, threshold in (("SP500", 0.94), ("HSI", 0.92)):
        active = {
            ticker for ticker, row in requested.items()
            if row.get("indexStatus") == "ACTIVE" and label in (row.get("indices") or [])
        }
        covered = {
            ticker for ticker in active
            if ticker in companies and companies[ticker].get("indexStatus") == "ACTIVE"
            and label in (companies[ticker].get("indices") or [])
        }
        coverage = len(covered) / len(active) if active else 0.0
        group.check(bool(active), rel(UNIVERSE), f"no ACTIVE {label} requests")
        group.check(coverage >= threshold, rel(INDEX), f"{label} ACTIVE coverage {coverage:.3%} ({len(covered)}/{len(active)}) below {threshold:.0%}")
        group.note(f"{label}={len(covered)}/{len(active)} ({coverage:.2%})")
    if isinstance(index, dict) and all_years:
        group.check(index.get("fiscalYearSpan") == [min(all_years), max(all_years)], rel(INDEX), "fiscalYearSpan mismatch")
    group.note(f"companies={len(companies)}; annuals={len(all_years)}; short_history={len(short)}")


def check_tier1(group: Group, store: Store) -> None:
    companies = company_rows(load_json(INDEX, group), group)
    registry = load_json(COMPANY_REGISTRY, group)
    live: list[str] = []
    if isinstance(registry, dict) and isinstance(registry.get("companies"), list):
        live = [row["ticker"] for row in registry["companies"] if isinstance(row, dict) and row.get("status") == "live" and isinstance(row.get("ticker"), str)]
    else:
        group.fail(rel(COMPANY_REGISTRY), "companies must be an array")
    group.check(len(live) >= 12, rel(COMPANY_REGISTRY), f"dynamic live Tier 1 count {len(live)} is below 12")
    actual_tier1 = {ticker for ticker, row in companies.items() if row.get("tier") == "TIER1"}
    group.check(actual_tier1 == set(live), rel(INDEX), f"Tier 1 set differs from live registry: expected={sorted(live)}, actual={sorted(actual_tier1)}")
    for ticker in live:
        company = companies.get(ticker)
        if company is None:
            group.fail(rel(INDEX), f"live Tier 1 company {ticker} is absent")
            continue
        group.check(company.get("hasDeepDive") == 1 and not isinstance(company.get("hasDeepDive"), bool), f"{rel(INDEX)}[{ticker}]", "hasDeepDive must be numeric 1")
        group.check(company.get("source") == "AUDITED_WORKBENCH", f"{rel(INDEX)}[{ticker}]", "source must be AUDITED_WORKBENCH")
        group.check(bool(company.get("deepDiveUrl")), f"{rel(INDEX)}[{ticker}]", "deepDiveUrl is required")
        source_path = ROOT / "data" / "companies" / f"{ticker}.json"
        reference = load_json(source_path, group)
        if not isinstance(reference, dict):
            continue
        meta = reference.get("meta") or {}
        history = reference.get("historicalFinancials") or {}
        income = history.get("incomeStatement") or {}
        revenues = income.get("revenueTotal")
        fiscal_years = meta.get("fiscalYears")
        if not isinstance(revenues, list) or not revenues or not finite(revenues[-1]):
            group.fail(rel(source_path), "latest reference revenue is missing or invalid")
            continue
        latest = latest_annual(store.details.get(ticker))
        if latest is None:
            group.fail(f"details[{ticker}]", "latest annual record is unavailable")
            continue
        if isinstance(fiscal_years, list) and fiscal_years:
            match = re.fullmatch(r"(?:FY)?(\d{4})", str(fiscal_years[-1]), re.IGNORECASE)
            if match:
                group.check(latest.get("fiscalYear") == int(match.group(1)), f"details[{ticker}]", "latest fiscal year differs from audited reference")
        expected = float(revenues[-1])
        actual = latest.get("revenueNativeMn")
        if not finite(actual):
            group.fail(f"details[{ticker}].revenueNativeMn", "latest native revenue is not numeric")
            continue
        error = abs(float(actual) - expected) / abs(expected) if expected else (0.0 if actual == 0 else math.inf)
        group.check(error < 0.001, f"details[{ticker}].revenueNativeMn", f"native revenue relative error {error:.6%} must be < 0.1%")
        group.note(f"{ticker} revenue_error={error:.5%}")


def check_json_details(group: Group, store: Store) -> None:
    index = load_json(INDEX, group)
    companies = company_rows(index, group)
    ensure_details(store, companies, group)
    for path, limit in ((INDEX, 550 * 1024), (QUANTIME, 220 * 1024)):
        try:
            size = path.stat().st_size
            group.check(size < limit, rel(path), f"size {size} bytes must be below {limit} bytes")
            group.note(f"{path.name}={size} bytes")
        except OSError as exc:
            group.fail(rel(path), f"required output unavailable: {exc}")
    if isinstance(index, dict):
        snap_date = index.get("snapshotDate")
        group.check(isinstance(snap_date, str) and bool(re.fullmatch(r"\d{4}-\d{2}-\d{2}", snap_date)), rel(INDEX), "top-level ISO snapshotDate is required")
    for ticker, company in companies.items():
        missing = sorted(INDEX_REQUIRED - set(company))
        group.check(not missing, f"{rel(INDEX)}[{ticker}]", f"missing compact fields: {missing}")
        group.check(not ({"annuals", "series", "snapshot", "meta", "historicalFinancials"} & set(company)), f"{rel(INDEX)}[{ticker}]", "non-compact nested content found")
        for key in ("price", "mcapUsdMn", "pe", "pb", "pfcf", "divYield"):
            group.check(company.get(key) is None or finite(company.get(key)), f"{rel(INDEX)}[{ticker}].{key}", "must be null or finite")
        detail = store.details.get(ticker)
        if detail is None:
            continue
        group.check(set(("meta", "annuals")) <= set(detail), f"details[{ticker}]", "meta and annuals are required")
        group.check("snapshot" not in detail, f"details[{ticker}]", "daily snapshot must be stripped from static detail files")
        meta = detail.get("meta")
        if not isinstance(meta, dict):
            group.fail(f"details[{ticker}].meta", "must be an object")
            continue
        for key in ("ticker", "trustTier", "indices", "indexStatus", "track", "subRegime", "dataSource", "qualityGrade", "auditNote"):
            group.check(key in meta, f"details[{ticker}].meta", f"missing {key}")
        group.check(meta.get("ticker") == ticker, f"details[{ticker}].meta.ticker", "ticker mismatch")
        for meta_key, index_key in (("trustTier", "tier"), ("track", "track"), ("subRegime", "subRegime"), ("indices", "indices"), ("indexStatus", "indexStatus"), ("dataSource", "source"), ("qualityGrade", "grade")):
            group.check(meta.get(meta_key) == company.get(index_key), f"details[{ticker}].meta.{meta_key}", "index/detail mismatch")
        annuals = annuals_for(detail, f"details[{ticker}]", group)
        for position, annual in enumerate(annuals):
            path = f"details[{ticker}].annuals[{position}]"
            missing = sorted(ANNUAL_REQUIRED - set(annual))
            group.check(not missing, path, f"missing annual fields: {missing}")
            for key in ANNUAL_NONNULL:
                group.check(finite(annual.get(key)), f"{path}.{key}", "finite numeric value required")
            for key in ANNUAL_REQUIRED - ANNUAL_NONNULL - {"periodEndDate"}:
                value = annual.get(key)
                group.check(value is None or finite(value), f"{path}.{key}", "must be null or a finite number")
        latest = latest_annual(detail)
        if latest:
            for index_key, annual_key in (("revUsdMn", "revenueUsdMn"), ("revNativeMn", "revenueNativeMn"), ("niUsdMn", "netIncomeUsdMn"), ("niNativeMn", "netIncomeNativeMn"), ("gm", "grossMarginPct"), ("om", "operatingMarginPct"), ("nm", "netMarginPct"), ("roicPct", "roicPct"), ("ocfNi", "ocfToNiRatio"), ("hs", "healthScore"), ("ncUsdMn", "netCashUsdMn"), ("ncNativeMn", "netCashNativeMn")):
                group.check(close(company.get(index_key), latest.get(annual_key)), f"{rel(INDEX)}[{ticker}].{index_key}", "does not match latest annual record")
    group.note(f"strict_detail_files={len(store.details)}")


def check_tracks_and_currency(group: Group, store: Store) -> None:
    index = load_json(INDEX, group)
    companies = company_rows(index, group)
    ensure_details(store, companies, group)
    fx_rates = index.get("fxRatesToUsd") if isinstance(index, dict) else None
    if not isinstance(fx_rates, dict) or fx_rates.get("USD") != 1:
        group.fail(rel(INDEX), "fxRatesToUsd must contain USD=1")
        fx_rates = {}
    for currency, rate in fx_rates.items():
        group.check(finite(rate) and rate > 0, f"{rel(INDEX)}.fxRatesToUsd.{currency}", "positive finite rate required")
    for ticker, company in companies.items():
        track = company.get("track")
        path = f"{rel(INDEX)}[{ticker}]"
        group.check(track in TRACKS, path, f"invalid track {track!r}")
        group.check(finite(company.get("hs")) and 0 <= company["hs"] <= 100, f"{path}.hs", "health score must be within 0..100")
        for key in ("gProfitRank", "sProfitRank", "gHealthRank", "sHealthRank"):
            group.check(isinstance(company.get(key), int) and not isinstance(company.get(key), bool) and company[key] >= 1, f"{path}.{key}", "window rank must be a positive integer")
        detail = store.details.get(ticker)
        annuals = detail.get("annuals") if detail and isinstance(detail.get("annuals"), list) else []
        if track == "FINANCIAL":
            for key in FINANCIAL_INDEX_NULLS:
                group.check(key in company and company[key] is None, f"{path}.{key}", "FINANCIAL value must be explicit null")
            for position, annual in enumerate(annuals):
                if isinstance(annual, dict):
                    for key in FINANCIAL_ANNUAL_NULLS:
                        group.check(annual.get(key) is None, f"details[{ticker}].annuals[{position}].{key}", "FINANCIAL value must be null")
        if track == "REIT":
            group.check(company.get("cq") == "REIT_REGIME", f"{path}.cq", "REIT requires REIT_REGIME")
            group.check(company.get("roicPct") is None, f"{path}.roicPct", "REIT ROIC must be null")
            for annual in annuals:
                if isinstance(annual, dict):
                    group.check(annual.get("roicPct") is None, f"details[{ticker}].roicPct", "REIT ROIC must be null")
        if track == "UTILITY":
            group.check(company.get("cq") == "UTILITY_REGIME", f"{path}.cq", "UTILITY requires UTILITY_REGIME")
            group.check(finite(company.get("ncUsdMn")), f"{path}.ncUsdMn", "UTILITY net cash must be retained")
        if track == "GENERAL":
            ni, cq = company.get("niUsdMn"), company.get("cq")
            latest_general = annuals[-1] if annuals and isinstance(annuals[-1], dict) else {}
            native_ni, native_ocf = latest_general.get("netIncomeNativeMn"), latest_general.get("ocfNativeMn")
            # Classify from the unrounded amounts, not the two-decimal display ratio.
            ocf_ni = native_ocf / native_ni if finite(native_ni) and native_ni > 0 and finite(native_ocf) else None
            if finite(ni):
                expected = "LOSS_MAKING" if ni <= 0 else ("INSUFFICIENT_DATA" if ocf_ni is None else ("CASH_COW" if ocf_ni >= 1.10 else ("SOLID" if ocf_ni >= 0.85 else "ACCRUAL_WATCH")))
                group.check(cq == expected, f"{path}.cq", f"GENERAL cash quality expected {expected}")
        first, latest = (annuals[0], annuals[-1]) if annuals and all(isinstance(row, dict) for row in annuals) else (None, None)
        if first and latest and finite(first.get("healthScore")) and finite(latest.get("healthScore")):
            delta = latest["healthScore"] - first["healthScore"]
            group.check(close(company.get("hsDelta"), delta), f"{path}.hsDelta", "health delta must compare latest with first year")
            expected_trend = "IMPROVING" if delta >= 3 else ("ERODING" if delta <= -3 else "STABLE")
            group.check(company.get("ht") == expected_trend, f"{path}.ht", f"expected {expected_trend}")
        for position, annual in enumerate(annuals):
            if not isinstance(annual, dict):
                continue
            group.check(finite(annual.get("healthScore")) and 0 <= annual["healthScore"] <= 100, f"details[{ticker}].annuals[{position}].healthScore", "health score must be within 0..100")
            fx = annual.get("fxToUsd")
            if finite(fx) and fx > 0:
                for native_key, usd_key in (("revenueNativeMn", "revenueUsdMn"), ("netIncomeNativeMn", "netIncomeUsdMn"), ("totalEquityNativeMn", "totalEquityUsdMn"), ("totalAssetsNativeMn", "totalAssetsUsdMn")):
                    native, usd = annual.get(native_key), annual.get(usd_key)
                    if finite(native) and finite(usd):
                        group.check(close(usd, native / fx, max(0.02, abs(native / fx) * 1e-4)), f"details[{ticker}].annuals[{position}].{usd_key}", "USD conversion conflicts with fxToUsd")
        revenue, market_cap = company.get("revUsdMn"), company.get("mcapUsdMn")
        group.check(finite(revenue) and 100 <= revenue <= 1_000_000, f"{path}.revUsdMn", "revenue outside accepted USD-million scale")
        group.check(finite(market_cap) and 0 < market_cap <= 20_000_000, f"{path}.mcapUsdMn", "market value outside accepted USD-million scale")
        if finite(revenue) and revenue > 0 and finite(market_cap):
            group.check(0.005 <= market_cap / revenue <= 2000, path, "market-value/revenue ratio fails the scale guard")
        rep_curr = company.get("repCurr")
        if rep_curr in fx_rates and finite(fx_rates[rep_curr]) and finite(company.get("revNativeMn")) and finite(revenue) and revenue != 0:
            implied = company["revNativeMn"] / revenue
            group.check(math.isclose(implied, fx_rates[rep_curr], rel_tol=0.03, abs_tol=0.01), path, f"implied {rep_curr}/USD rate {implied} conflicts with declared rate {fx_rates[rep_curr]}")
    for ticker, (reporting, trading) in CURRENCY_SPOT_CHECKS.items():
        company = companies.get(ticker)
        if company is None:
            group.fail(rel(INDEX), f"currency spot-check company {ticker} is absent")
            continue
        group.check((company.get("repCurr"), company.get("trdCurr")) == (reporting, trading), f"{rel(INDEX)}[{ticker}]", f"expected reporting/trading currencies {reporting}/{trading}")
    group.note(f"four_tracks_and_currency_checked={len(companies)}")


def walk_quantime(value: Any, path: str, group: Group) -> None:
    blocked_exact = {"shareprice", "price", "marketcap", "mcapusdmn", "pe", "pb", "pfcf", "divyield", "dividendyield", "enterprisevalue", "evebitda", "peg"}
    if isinstance(value, dict):
        for key, item in value.items():
            normalized = re.sub(r"[^a-z0-9]", "", key.lower())
            blocked = normalized in blocked_exact or normalized.startswith(("fairvalue", "marketcap", "shareprice", "valuationmultiple", "referencemultiple"))
            group.check(not blocked, f"{path}.{key}", "price or valuation key is forbidden")
            walk_quantime(item, f"{path}.{key}", group)
    elif isinstance(value, list):
        for position, item in enumerate(value):
            walk_quantime(item, f"{path}[{position}]", group)
    elif isinstance(value, float):
        group.check(math.isfinite(value), path, "non-finite numeric content")
    elif isinstance(value, str):
        suspicious = re.search(r"(?:USD|HKD|EUR|RMB|\$)\s*-?\d+(?:\.\d+)?", value, re.IGNORECASE) or re.search(r"\b(?:P/?E|P/?B|P/?FCF)\b\s*[:=]?\s*-?\d", value, re.IGNORECASE)
        group.check(not suspicious, path, "price or valuation numeric content detected in text")


def check_quantime(group: Group, store: Store) -> None:
    catalog = load_json(QUANTIME, group)
    if catalog is None:
        return
    walk_quantime(catalog, rel(QUANTIME), group)
    if not isinstance(catalog, dict) or not isinstance(catalog.get("companies"), list):
        group.fail(rel(QUANTIME), "top-level companies array is required")
        return
    group.check(set(catalog) <= QUANTIME_TOP_KEYS, rel(QUANTIME), f"unexpected top-level keys: {sorted(set(catalog) - QUANTIME_TOP_KEYS)}")
    index_companies = company_rows(load_json(INDEX, group), group)
    seen: set[str] = set()
    catalog_rows = company_rows(catalog, group)
    for position, row in enumerate(catalog_rows.values()):
        path = f"{rel(QUANTIME)}.companies[{position}]"
        if not isinstance(row, dict):
            group.fail(path, "must be an object")
            continue
        group.check(set(row) <= QUANTIME_COMPANY_KEYS, path, f"unexpected keys: {sorted(set(row) - QUANTIME_COMPANY_KEYS)}")
        group.check(not (QUANTIME_COMPANY_KEYS - set(row)), path, f"missing keys: {sorted(QUANTIME_COMPANY_KEYS - set(row))}")
        vault_ticker = row.get("vaultTicker")
        if not isinstance(vault_ticker, str) or vault_ticker in seen:
            group.fail(path, "vaultTicker is missing or duplicated")
            continue
        seen.add(vault_ticker)
        expected_ticker = vault_ticker.removesuffix(".US")
        group.check(row.get("ticker") == expected_ticker, f"{path}.ticker", "US suffix must be removed and HK suffix retained")
        company = index_companies.get(vault_ticker)
        group.check(company is not None, path, "vaultTicker is absent from index")
        group.check(row.get("hs") is not None and finite(row.get("hs")) and 0 <= row["hs"] <= 100, f"{path}.hs", "health score outside 0..100")
        group.check(finite(row.get("sharesMn")) and row["sharesMn"] > 0, f"{path}.sharesMn", "share count must be positive")
        if row.get("tier") == "TIER1":
            expected_url = f"https://master-ky.github.io/workbench/?ticker={vault_ticker}"
            group.check(row.get("deepDive") == expected_url, f"{path}.deepDive", "Tier 1 deep-dive URL mismatch")
        else:
            group.check(row.get("deepDive") is None, f"{path}.deepDive", "Tier 2 deep-dive must be null")
    group.check(seen == set(index_companies), rel(QUANTIME), "catalog ticker set differs from index")
    group.check(catalog.get("companyCount") == len(seen), rel(QUANTIME), "companyCount mismatch")
    group.note(f"recursive_keys_and_numeric_content_checked={len(seen)}")


def schema_info(group: Group) -> tuple[dict[str, list[sqlite3.Row]], list[str]]:
    try:
        schema_text = SCHEMA.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError) as exc:
        group.fail(rel(SCHEMA), f"required schema unavailable or invalid: {exc}")
        return {}, []
    try:
        with sqlite3.connect(":memory:") as connection:
            connection.row_factory = sqlite3.Row
            connection.executescript(schema_text)
            names = [row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")]
            return {name: list(connection.execute(f"PRAGMA table_info({name})")) for name in names}, names
    except sqlite3.Error as exc:
        group.fail(rel(SCHEMA), f"schema replay failed: {exc}")
        return {}, []


def read_real_csv(group: Group) -> tuple[list[str], list[dict[str, str]]]:
    try:
        raw = CSV_PATH.read_bytes()
        group.check(raw.startswith(b"\xef\xbb\xbf"), rel(CSV_PATH), "UTF-8 BOM is required")
        text = raw.decode("utf-8-sig")
        reader = csv.DictReader(text.splitlines())
        headers = reader.fieldnames or []
        group.check(bool(headers), rel(CSV_PATH), "CSV header is missing")
        group.check(len(headers) == len(set(headers)), rel(CSV_PATH), "duplicate CSV headers")
        rows = list(reader)
        return headers, rows
    except (OSError, UnicodeError, csv.Error) as exc:
        group.fail(rel(CSV_PATH), f"required CSV unavailable or invalid: {exc}")
        return [], []


def csv_number(raw: str | None, path: str, group: Group, required: bool) -> float | None:
    value = (raw or "").strip()
    if not value:
        if required:
            group.fail(path, "required numeric cell is empty")
        return None
    try:
        number = float(value)
    except ValueError:
        group.fail(path, f"invalid numeric cell {raw!r}")
        return None
    if not math.isfinite(number):
        group.fail(path, "non-finite numeric cell")
        return None
    return number


def insert_dict_rows(connection: sqlite3.Connection, table: str, rows: list[dict[str, Any]], group: Group) -> int:
    columns = {row[1] for row in connection.execute(f"PRAGMA table_info({table})")}
    inserted = 0
    for position, row in enumerate(rows):
        usable = {key: value for key, value in row.items() if key in columns}
        if not usable:
            group.fail(f"SQLite:{table}[{position}]", "no matching dynamic columns")
            continue
        names = list(usable)
        sql = f"INSERT INTO {table} ({', '.join(names)}) VALUES ({', '.join('?' for _ in names)})"
        try:
            connection.execute(sql, [usable[name] for name in names])
            inserted += 1
        except sqlite3.Error as exc:
            group.fail(f"SQLite:{table}[{position}]", f"real-data insert failed: {exc}")
    return inserted


def company_sql_rows(companies: dict[str, dict[str, Any]], universe: Any) -> list[dict[str, Any]]:
    universe_rows = {row.get("ticker"): row for row in (universe or {}).get("companies", []) if isinstance(row, dict)} if isinstance(universe, dict) else {}
    result = []
    for ticker, row in companies.items():
        source = universe_rows.get(ticker, {})
        result.append({
            "ticker": ticker, "yfinance_symbol": source.get("yfinanceSymbol", source.get("yfinance_symbol", ticker.removesuffix(".US"))),
            "sec_cik": source.get("secCik"), "name_zh": row.get("nameZh"), "name_en": row.get("nameEn"),
            "market": row.get("market"), "sector_code": row.get("sector"), "subsector_zh": row.get("subsectorZh"),
            "subsector_en": row.get("subsectorEn"), "accounting_std": row.get("std"),
            "reporting_currency": row.get("repCurr"), "trading_currency": row.get("trdCurr"),
            "track": row.get("track"), "sub_regime": row.get("subRegime"), "accounting_regime": row.get("subRegime") if row.get("subRegime") in {"BANK", "INSURER"} else "NON_FIN",
            "trust_tier": row.get("tier"), "indices_json": json.dumps(row.get("indices"), ensure_ascii=False, separators=(",", ":")),
            "index_status": row.get("indexStatus"), "has_deep_dive": row.get("hasDeepDive"),
            "deep_dive_url": row.get("deepDiveUrl"), "data_source": row.get("source"),
        })
    return result


def snapshot_sql_rows(companies: dict[str, dict[str, Any]], fallback_date: str | None) -> list[dict[str, Any]]:
    result = []
    for ticker, row in companies.items():
        if not finite(row.get("price")) or not finite(row.get("mcapUsdMn")):
            continue
        result.append({
            "ticker": ticker, "snapshot_date": row.get("snapDate") or fallback_date, "share_price": row.get("price"),
            "trading_currency": row.get("trdCurr"), "market_cap_usd_mn": row.get("mcapUsdMn"),
            "pe_ttm": row.get("pe"), "pb_latest": row.get("pb"),
            "pfcf_latest": row.get("pfcf"), "dividend_yield_pct": row.get("divYield"),
        })
    return result


def audit_sql_rows(store: Store, companies: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    result = []
    for ticker, detail in store.details.items():
        annuals = [row for row in detail.get("annuals", []) if isinstance(row, dict)]
        years = [row.get("fiscalYear") for row in annuals if isinstance(row.get("fiscalYear"), int)]
        company = companies.get(ticker, {})
        meta = detail.get("meta") or {}
        result.append({
            "ticker": ticker, "years_covered": len(years), "min_fiscal_year": min(years) if years else None,
            "max_fiscal_year": max(years) if years else None, "source_tag": company.get("source"),
            "quality_grade": company.get("grade"), "audit_note": meta.get("auditNote"),
        })
    return result


def check_csv_and_sqlite(group: Group, store: Store) -> None:
    headers, csv_rows = read_real_csv(group)
    info, table_names = schema_info(group)
    fact_info = info.get("fact_annual_financials", [])
    fact_columns = {row[1] for row in fact_info}
    required_headers = BASE_CSV_COLUMNS | fact_columns
    group.check(not (required_headers - set(headers)), rel(CSV_PATH), f"missing dynamic wide-table columns: {sorted(required_headers - set(headers))}")
    seen: dict[tuple[str, int], dict[str, Any]] = {}
    parsed_rows: list[dict[str, Any]] = []
    for line, row in enumerate(csv_rows, start=2):
        path = f"{rel(CSV_PATH)}:{line}"
        if None in row:
            group.fail(path, "row has excess cells")
        ticker = (row.get("ticker") or "").strip()
        year_raw = (row.get("fiscal_year") or "").strip()
        if not ticker or not re.fullmatch(r"\d{4}", year_raw):
            group.fail(path, "ticker and four-digit fiscal_year are required")
            continue
        year = int(year_raw)
        if (ticker, year) in seen:
            group.fail(path, f"duplicate annual key {(ticker, year)}")
        dynamic_numeric = (fact_columns - {"ticker", "period_end_date"}) | CSV_CORE_NUMERIC
        required_numeric = {row_info[1] for row_info in fact_info if row_info[3] and row_info[4] is None} | CSV_CORE_NUMERIC
        parsed: dict[str, Any] = {}
        for column in headers:
            raw = row.get(column)
            if column in dynamic_numeric:
                parsed[column] = csv_number(raw, f"{path}.{column}", group, column in required_numeric)
            else:
                parsed[column] = None if raw is None or raw == "" else raw
        seen[(ticker, year)] = parsed
        parsed_rows.append(parsed)
        fx = parsed.get("fx_to_usd")
        group.check(finite(fx) and fx > 0, f"{path}.fx_to_usd", "FX rate must be positive")
        revenue = parsed.get("revenue_usd_mn")
        group.check(finite(revenue) and 100 <= revenue <= 1_000_000, f"{path}.revenue_usd_mn", "revenue outside accepted scale")
        health = parsed.get("health_score")
        group.check(finite(health) and 0 <= health <= 100, f"{path}.health_score", "health score outside 0..100")
        if (row.get("track") or "").strip() == "FINANCIAL":
            for column in ("gross_profit_native_mn", "gross_profit_usd_mn", "gross_margin_pct", "net_cash_native_mn", "net_cash_usd_mn", "roic_pct", "ocf_to_ni_ratio"):
                if column in headers:
                    group.check(not (row.get(column) or "").strip(), f"{path}.{column}", "FINANCIAL annual cell must be empty")
    index_doc = load_json(INDEX, group)
    companies = company_rows(index_doc, group)
    fallback_snap_date = index_doc.get("snapshotDate") if isinstance(index_doc, dict) else None
    ensure_details(store, companies, group)
    expected_keys = {(ticker, annual.get("fiscalYear")) for ticker, detail in store.details.items() for annual in detail.get("annuals", []) if isinstance(annual, dict)}
    group.check(set(seen) == expected_keys, rel(CSV_PATH), f"CSV/detail annual keys differ; missing={sorted(expected_keys-set(seen))[:20]}, extra={sorted(set(seen)-expected_keys)[:20]}")
    for ticker, detail in store.details.items():
        for annual in detail.get("annuals", []):
            if not isinstance(annual, dict):
                continue
            key = (ticker, annual.get("fiscalYear"))
            row = seen.get(key)
            if row is None:
                continue
            for csv_key in fact_columns & set(row):
                camel = snake_camel(csv_key)
                if camel in annual and finite(row.get(csv_key)) and finite(annual.get(camel)):
                    group.check(close(row[csv_key], annual[camel], 0.021), f"{rel(CSV_PATH)}[{ticker},{key[1]}].{csv_key}", "CSV/detail numeric mismatch")
    group.note(f"CSV annual rows={len(csv_rows)}; dynamic fact columns={len(fact_columns)}")
    try:
        schema_text = SCHEMA.read_text(encoding="utf-8-sig")
        views_text = VIEWS.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError) as exc:
        group.fail(f"{rel(SCHEMA)} / {rel(VIEWS)}", f"required SQL input unavailable: {exc}")
        return
    for function in ("RANK", "PERCENT_RANK", "FIRST_VALUE", "LAG"):
        group.check(re.search(rf"\b{function}\s*\([^)]*\)\s+OVER\b", views_text, re.IGNORECASE | re.DOTALL) is not None, rel(VIEWS), f"missing {function}() OVER")
    expected_tables = {"dim_companies", "fact_annual_financials", "market_valuation_snapshots", "etl_quality_audit"}
    group.check(expected_tables <= set(table_names), rel(SCHEMA), f"missing tables: {sorted(expected_tables-set(table_names))}")
    if not expected_tables <= set(table_names):
        return
    universe = load_json(UNIVERSE, group)
    try:
        with sqlite3.connect(":memory:") as connection:
            connection.row_factory = sqlite3.Row
            connection.execute("PRAGMA foreign_keys=ON")
            connection.executescript(schema_text)
            connection.executescript(views_text)
            counts = {
                "dim_companies": insert_dict_rows(connection, "dim_companies", company_sql_rows(companies, universe), group),
                "fact_annual_financials": insert_dict_rows(connection, "fact_annual_financials", parsed_rows, group),
                "market_valuation_snapshots": insert_dict_rows(connection, "market_valuation_snapshots", snapshot_sql_rows(companies, fallback_snap_date), group),
                "etl_quality_audit": insert_dict_rows(connection, "etl_quality_audit", audit_sql_rows(store, companies), group),
            }
            connection.commit()
            group.check(counts["dim_companies"] == len(companies), rel(SCHEMA), "not all real companies loaded")
            group.check(counts["fact_annual_financials"] == len(csv_rows), rel(SCHEMA), "not all real annual rows loaded")
            for view in VIEW_NAMES:
                try:
                    cursor = connection.execute(f"SELECT * FROM {view} ORDER BY ticker")
                    rows = cursor.fetchall()
                    group.check(len(rows) == len(companies), f"{rel(VIEWS)}:{view}", f"expected {len(companies)} rows, got {len(rows)}")
                    names = [item[0] for item in cursor.description or []]
                    rank_columns = [name for name in names if name.endswith("_rank")]
                    group.check(bool(rank_columns), f"{rel(VIEWS)}:{view}", "no window ranking columns found")
                    for row in rows:
                        for name in rank_columns:
                            group.check(row[name] is not None and finite(row[name]), f"{rel(VIEWS)}:{view}.{name}", "window rank is null or invalid")
                except sqlite3.Error as exc:
                    group.fail(f"{rel(VIEWS)}:{view}", f"view query failed: {exc}")
        group.note(f"SQLite={sqlite3.sqlite_version}; in-memory real-data replay complete")
    except sqlite3.Error as exc:
        group.fail(rel(SCHEMA), f"in-memory replay failed: {exc}")


def protected_paths() -> list[Path]:
    paths = [ROOT / PurePosixPath(name) for name in PROTECTED_V1]
    company_dir = ROOT / "data" / "companies"
    if company_dir.is_dir():
        paths.extend(sorted(company_dir.glob("*.json")))
    for name in ("assets", "workbench", "tools", "game"):
        directory = ROOT / name
        if directory.is_dir():
            paths.extend(path for path in directory.rglob("*") if path.is_file())
    return paths


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_v1_regression(group: Group, store: Store, baseline_path: Path | None, skip: bool) -> None:
    current: dict[str, str] = {}
    for path in protected_paths():
        try:
            current[rel(path)] = digest(path)
        except OSError as exc:
            group.fail(rel(path), f"protected file cannot be hashed: {exc}")
    if store.protected_hashes:
        for name, before in store.protected_hashes.items():
            group.check(current.get(name) == before, name, "protected file changed during validation")
    if baseline_path is not None:
        baseline = load_json(baseline_path, group)
        files = baseline.get("files") if isinstance(baseline, dict) and isinstance(baseline.get("files"), dict) else baseline
        if not isinstance(files, dict):
            group.fail(rel(baseline_path), "baseline must be a path/hash object or contain files")
        else:
            for name in current:
                expected = files.get(name)
                group.check(isinstance(expected, str) and re.fullmatch(r"[0-9a-fA-F]{64}", expected) is not None, rel(baseline_path), f"missing or invalid SHA-256 for {name}")
                if isinstance(expected, str):
                    group.check(current.get(name, "").lower() == expected.lower(), name, "protected file differs from baseline")
    scripts = [ROOT / "research" / "scripts" / "validate_vault.py", ROOT / "research" / "scripts" / "test_cross_industry.py"]
    if skip:
        group.note("v1 subprocess regressions explicitly skipped")
    else:
        for script in scripts:
            if not script.is_file():
                group.fail(rel(script), "required v1 regression script is absent")
                continue
            try:
                result = subprocess.run([sys.executable, str(script)], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300, check=False)
                group.check(result.returncode == 0, rel(script), f"v1 regression exit code {result.returncode}; output tail={(result.stdout + result.stderr)[-1200:]}")
            except (OSError, subprocess.SubprocessError) as exc:
                group.fail(rel(script), f"v1 regression could not complete: {exc}")
    after: dict[str, str] = {}
    for path in protected_paths():
        try:
            after[rel(path)] = digest(path)
        except OSError as exc:
            group.fail(rel(path), f"post-check hash failed: {exc}")
    for name, before in current.items():
        group.check(after.get(name) == before, name, "protected file changed by regression checks")
    group.note(f"protected_files_hashed={len(current)}")


def check_financial_plausibility(group: Group, store: Store) -> None:
    """Group 8: hard financial plausibility gates preventing impossible ratios, split blowups and stale multiples."""
    index = load_json(INDEX, group)
    catalog = load_json(QUANTIME, group)
    companies = company_rows(index, group)
    ensure_details(store, companies, group)
    fx_rates = (index.get("fxRatesToUsd") if isinstance(index, dict) else None) or {}
    cat_by_vault = {}
    if isinstance(catalog, dict):
        for row in company_rows(catalog, group).values():
            if isinstance(row, dict) and isinstance(row.get("vaultTicker"), str):
                cat_by_vault[row["vaultTicker"]] = row

    annual_checked = 0
    for ticker, company in companies.items():
        detail = store.details.get(ticker)
        if detail is None:
            continue
        annuals = annuals_for(detail, f"details[{ticker}]", group)
        for position, annual in enumerate(annuals):
            annual_checked += 1
            path = f"details[{ticker}].annuals[{position}]"
            gm = annual.get("grossMarginPct")
            gp = annual.get("grossProfitNativeMn")
            op = annual.get("operatingIncomeNativeMn")
            eq = annual.get("totalEquityNativeMn")
            roe = annual.get("roePct")
            if gm is not None:
                group.check(-50.0 <= gm <= 100.0, f"{path}.grossMarginPct", f"implausible gross margin {gm}%")
            if finite(gp) and gp > 0 and finite(op):
                group.check(op <= gp * 1.05, f"{path}.operatingIncomeNativeMn", f"operating income {op} exceeds 1.05x gross profit {gp}")
            if finite(eq) and eq <= 0:
                group.check(roe is None, f"{path}.roePct", f"negative/zero equity ({eq}) must have null ROE, got {roe}")
            if roe is not None:
                group.check(abs(roe) <= 200.0, f"{path}.roePct", f"thin-equity extreme ROE {roe}% must be suppressed")
        latest = latest_annual(detail)
        if latest:
            ni = latest.get("netIncomeUsdMn")
            eq_usd = latest.get("totalEquityUsdMn")
            pe = company.get("pe")
            pb = company.get("pb")
            if finite(ni) and ni <= 0:
                group.check(pe is None, f"{rel(INDEX)}[{ticker}].pe", f"loss-making latest FY (NI={ni}) must have null P/E, got {pe}")
            if pe is not None:
                group.check(pe > 0, f"{rel(INDEX)}[{ticker}].pe", f"non-positive P/E {pe}")
            if finite(eq_usd) and eq_usd <= 0:
                group.check(pb is None, f"{rel(INDEX)}[{ticker}].pb", f"negative/zero equity (Eq={eq_usd}) must have null P/B, got {pb}")
            elif pb is not None:
                group.check(pb > 0, f"{rel(INDEX)}[{ticker}].pb", f"non-positive P/B {pb}")
            if company.get("track") == "REIT":
                ocf_usd = latest.get("ocfUsdMn")
                assets_usd = latest.get("totalAssetsUsdMn")
                expected_cr = round(ocf_usd / assets_usd * 100.0, 1) if finite(ocf_usd) and finite(assets_usd) and assets_usd > 0 else None
                group.check(close(company.get("cr"), expected_cr, 0.15), f"{rel(INDEX)}[{ticker}].cr", f"REIT core return must use OCF/Assets ({expected_cr}), got {company.get('cr')}")
        cat_row = cat_by_vault.get(ticker)
        if cat_row and finite(company.get("price")) and finite(company.get("mcapUsdMn")) and company["mcapUsdMn"] > 0 and finite(cat_row.get("sharesMn")):
            trd_fx = fx_rates.get(company.get("trdCurr"), 1.0)
            if finite(trd_fx) and trd_fx > 0:
                implied = company["price"] * cat_row["sharesMn"] / trd_fx
                err = abs(implied - company["mcapUsdMn"]) / company["mcapUsdMn"]
                group.check(err <= 0.35, f"{rel(QUANTIME)}[{ticker}].sharesMn", f"implied mcap {implied:.1f} diverges {err:.1%} from mcap {company['mcapUsdMn']:.1f}")

    # Split-adjusted regression anchors: pure stock splits must be smooth; real M&A dilution must stay intact.
    for split_ticker in ("KLAC.US", "FAST.US", "DECK.US", "ANET.US"):
        detail = store.details.get(split_ticker)
        if detail:
            annuals = annuals_for(detail, f"details[{split_ticker}]", group)
            for idx_pos in range(1, len(annuals)):
                s0, s1 = annuals[idx_pos - 1].get("dilutedSharesMn"), annuals[idx_pos].get("dilutedSharesMn")
                if finite(s0) and finite(s1) and s0 > 0 and s1 > 0:
                    ratio = s1 / s0
                    group.check(0.75 <= ratio <= 1.35, f"details[{split_ticker}].dilutedSharesMn", f"unadjusted stock-split ratio {ratio:.2f}x")
    for ma_ticker in ("COF.US", "AMCR.US", "OMC.US", "EXR.US", "IP.US"):
        row = companies.get(ma_ticker)
        if row:
            sc = row.get("scPct")
            group.check(finite(sc) and sc > 35.0, f"{rel(INDEX)}[{ma_ticker}].scPct", f"real M&A share dilution should be preserved (>35%), got {sc}")
    group.note(f"plausibility_checked={len(companies)} companies / {annual_checked} annual rows")


def forbidden_vocabulary_scan(group: Group) -> None:
    patterns = [
        re.compile(r"\bcool\s*0[1-4]\b", re.IGNORECASE),
        re.compile("Cool" + r"\s+" + "Stuff", re.IGNORECASE),
        re.compile("\u5927\u767d\u8bdd|\u4eba\u8bdd|\u515c\u91cc"),
    ]
    for path in (INDEX, QUANTIME, CSV_PATH, SCHEMA, VIEWS, AUDIT):
        try:
            text = path.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeError) as exc:
            group.fail(rel(path), f"required text output unavailable for vocabulary scan: {exc}")
            continue
        for line_number, line in enumerate(text.splitlines(), start=1):
            group.check(not any(pattern.search(line) for pattern in patterns), f"{rel(path)}:{line_number}", "forbidden vocabulary detected")


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate vault v2 outputs without modifying repository data.")
    parser.add_argument("--baseline-hashes", type=Path, help="Optional strict JSON SHA-256 baseline for protected v1 files.")
    parser.add_argument("--skip-v1-regressions", action="store_true", help="Skip the two local v1 regression scripts.")
    args = parser.parse_args()
    if sys.version_info < (3, 12):
        print(f"FAIL: Python 3.12+ is required; running {sys.version.split()[0]}", file=sys.stderr)
        return 1
    store = Store()
    for path in protected_paths():
        try:
            store.protected_hashes[rel(path)] = digest(path)
        except OSError:
            pass
    checks: tuple[tuple[str, Callable[[Group, Store], None]], ...] = (
        ("1. Scale, ACTIVE index coverage and annual exceptions", check_scale_and_coverage),
        ("2. Dynamic live Tier 1 audited-revenue alignment", check_tier1),
        ("3. Strict two-layer JSON, compact index and size limits", check_json_details),
        ("4. Four-track nulls, health, cash quality and currency guards", check_tracks_and_currency),
        ("5. Quantime recursive blacklist and numeric content", check_quantime),
        ("6. Real CSV and in-memory SQLite schema/views replay", check_csv_and_sqlite),
        ("7. Protected v1 baseline and local regressions", check_v1_regression),
        ("8. Financial plausibility hard-gate & split/M&A invariants", check_financial_plausibility),
    )
    results: list[Group] = []
    print("Vault v2 acceptance validation")
    print("Read-only inputs; SQLite replay uses :memory:; no network or builder is invoked.")
    for title, function in checks:
        group = Group(title)
        try:
            if title.startswith("7."):
                check_v1_regression(group, store, args.baseline_hashes, args.skip_v1_regressions)
            else:
                function(group, store)
        except Exception as exc:
            group.fail(title, f"validator handled unexpected input failure: {type(exc).__name__}: {exc}")
        if title.startswith("3."):
            forbidden_vocabulary_scan(group)
        results.append(group)
        status = "FAIL" if group.failure_count else "PASS"
        suffix = f" | {'; '.join(group.notes)}" if group.notes else ""
        print(f"[{status}] {title} — {group.failure_count} failure(s){suffix}")
    failed = [group for group in results if group.failure_count]
    if failed:
        print("\n================ AGGREGATED FAILURES ================", file=sys.stderr)
        for group in failed:
            print(f"\n[{group.title}]", file=sys.stderr)
            for failure in group.failures:
                print(f"  - {failure}", file=sys.stderr)
        print(f"\nFAIL: {len(failed)}/{len(results)} groups failed; {sum(g.failure_count for g in failed)} failure(s).", file=sys.stderr)
        return 1
    print(f"\nPASS: all {len(results)} vault v2 acceptance groups passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
