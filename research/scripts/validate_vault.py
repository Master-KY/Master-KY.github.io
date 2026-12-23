#!/usr/bin/env python3
"""Independent, standard-library-only acceptance checks for the /vault/ deliverable.

Run from any working directory with Python 3.12:
    python research/scripts/validate_vault.py

The JavaScript engine is deliberately *not* executed.  Its export and formula
structure are checked statically, while independent Python reference vectors
check the mandated mathematics.  All source files, especially data/companies,
are opened read-only.  SQLite replay uses only an in-memory database.
"""

from __future__ import annotations

import csv
import hashlib
import json
import math
import re
import sqlite3
import sys
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Callable
from urllib.parse import unquote, urlsplit


ROOT = Path(__file__).resolve().parents[2]
VAULT = ROOT / "vault"
DATASET = VAULT / "data" / "vault_dataset.json"
CSV_PATH = VAULT / "data" / "vault_clean.csv"
SCHEMA_SQL = VAULT / "sql" / "schema.sql"
VIEWS_SQL = VAULT / "sql" / "views.sql"
UNIVERSE = VAULT / "pipeline" / "universe.json"
LOCALES = VAULT / "locales.json"
ENGINE_JS = VAULT / "js" / "vault-engine.js"
PAGE_JS = VAULT / "js" / "vault-page.js"
INDEX_HTML = VAULT / "index.html"
FLAGSHIPS = (
    "9992.HK",
    "AAPL.US",
    "0005.HK",
    "6862.HK",
    "1299.HK",
    "0700.HK",
    "NVDA.US",
    "0066.HK",
    "LLY.US",
    "COST.US",
    "0388.HK",
    "GS.US",
    "TSM.US",
    "CB.US",
)
VIEW_NAMES = (
    "vw_tab1_profit_power",
    "vw_tab2_health_capital",
    "vw_tab3_compounder_seed",
)
MISSING = object()

ALIASES = {
    "fy": ("fy", "fiscal_year", "fiscalYear"),
    "revenue_usd": ("revUsdMn", "revenue_usd_mn", "revenueUsdMn"),
    "revenue_native": ("revNativeMn", "revenue_native_mn", "revenueNativeMn"),
    "net_income_usd": ("niUsdMn", "net_income_usd_mn", "netIncomeUsdMn"),
    "health": ("healthScore", "health_score", "health_score_latest"),
    "shares": ("sharesMn", "diluted_shares_mn", "dilutedSharesMn"),
    "dividends_usd": ("dividendsPaidUsdMn", "dividends_paid_usd_mn"),
    "buybacks_usd": ("buybacksUsdMn", "buybacks_usd_mn"),
    "gross_margin": ("grossMarginPct", "gross_margin_pct"),
    "net_cash_usd": ("netCashUsdMn", "net_cash_usd_mn"),
    "gross_profit_native": ("grossProfitNativeMn", "gross_profit_native_mn"),
    "gross_profit_usd": ("grossProfitUsdMn", "gross_profit_usd_mn"),
    "net_cash_native": ("netCashNativeMn", "net_cash_native_mn"),
    "roic": ("roicPct", "roic_pct"),
    "ocf_to_ni": ("ocfToNiRatio", "ocf_to_ni_ratio"),
}

# A wide annual export must preserve the company/accounting context and every
# fact_annual_financials column, rather than merely exporting three UI columns.
REQUIRED_CSV_COLUMNS = {
    "ticker",
    "name_zh",
    "name_en",
    "market",
    "sector_code",
    "accounting_std",
    "reporting_currency",
    "trading_currency",
    "accounting_regime",
    "has_deep_dive",
    "batch_tier",
    "data_source",
    "audit_note",
    "fiscal_year",
    "period_end_date",
    "fx_to_usd",
    "revenue_native_mn",
    "gross_profit_native_mn",
    "operating_income_native_mn",
    "net_income_native_mn",
    "ocf_native_mn",
    "capex_native_mn",
    "fcf_native_mn",
    "cash_and_st_native_mn",
    "total_debt_native_mn",
    "net_cash_native_mn",
    "total_equity_native_mn",
    "dividends_paid_native_mn",
    "buybacks_native_mn",
    "diluted_shares_mn",
    "revenue_usd_mn",
    "gross_profit_usd_mn",
    "operating_income_usd_mn",
    "net_income_usd_mn",
    "ocf_usd_mn",
    "fcf_usd_mn",
    "net_cash_usd_mn",
    "total_equity_usd_mn",
    "dividends_paid_usd_mn",
    "buybacks_usd_mn",
    "gross_margin_pct",
    "operating_margin_pct",
    "net_margin_pct",
    "roe_pct",
    "roic_pct",
    "ocf_to_ni_ratio",
    "health_score",
}
CSV_NUMERIC_COLUMNS = REQUIRED_CSV_COLUMNS - {
    "ticker",
    "name_zh",
    "name_en",
    "market",
    "sector_code",
    "accounting_std",
    "reporting_currency",
    "trading_currency",
    "accounting_regime",
    "data_source",
    "audit_note",
    "period_end_date",
}
CSV_REQUIRED_NUMERIC = {
    "fiscal_year",
    "fx_to_usd",
    "revenue_native_mn",
    "net_income_native_mn",
    "total_equity_native_mn",
    "dividends_paid_native_mn",
    "buybacks_native_mn",
    "revenue_usd_mn",
    "net_income_usd_mn",
    "total_equity_usd_mn",
    "dividends_paid_usd_mn",
    "buybacks_usd_mn",
    "health_score",
}
FIG_NULL_COLUMNS = {
    "gross_profit_native_mn",
    "gross_profit_usd_mn",
    "gross_margin_pct",
    "net_cash_native_mn",
    "net_cash_usd_mn",
    "roic_pct",
    "ocf_to_ni_ratio",
}


def relative(path: Path) -> str:
    """Return a stable repository-relative diagnostic path where possible."""
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except (OSError, ValueError):
        return str(path)


class Group:
    """Failure aggregator; one bad record never hides checks on later records."""

    def __init__(self, title: str) -> None:
        self.title = title
        self.failures: list[str] = []
        self.notes: list[str] = []

    def fail(self, path: str, message: str) -> None:
        self.failures.append(f"{path}: {message}")

    def check(self, condition: bool, path: str, message: str) -> bool:
        if not condition:
            self.fail(path, message)
        return condition

    def note(self, message: str) -> None:
        self.notes.append(message)


class DuplicateJsonKey(ValueError):
    pass


def _object_without_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise DuplicateJsonKey(f"duplicate JSON object key {key!r}")
        result[key] = value
    return result


def _reject_json_constant(token: str) -> None:
    raise ValueError(f"non-finite JSON constant {token!r} is forbidden")


def _finite_json_float(token: str) -> float:
    value = float(token)
    if not math.isfinite(value):
        raise ValueError(f"JSON float overflows to a non-finite value: {token!r}")
    return value


def load_json_strict(path: Path) -> Any:
    """Reject NaN/Infinity, overflowed floats and every duplicate object key."""
    return json.loads(
        path.read_text(encoding="utf-8-sig"),
        parse_constant=_reject_json_constant,
        parse_float=_finite_json_float,
        object_pairs_hook=_object_without_duplicate_keys,
    )


def load_dataset(group: Group) -> dict[str, Any] | None:
    try:
        data = load_json_strict(DATASET)
    except (OSError, UnicodeError, ValueError) as exc:
        group.fail(relative(DATASET), f"strict JSON load failed: {exc}")
        return None
    if not isinstance(data, dict):
        group.fail(relative(DATASET), "top-level JSON value must be an object")
        return None
    return data


def is_finite_number(value: Any) -> bool:
    # bool is an int subclass and must never pass as a financial number.
    if isinstance(value, bool):
        return False
    if isinstance(value, int):
        return True
    return isinstance(value, float) and math.isfinite(value)


def number(
    group: Group,
    value: Any,
    path: str,
    *,
    required: bool = True,
    nullable: bool = False,
) -> float | int | None:
    if value is MISSING:
        if required:
            group.fail(path, "required numeric field is missing")
        return None
    if value is None:
        if nullable or not required:
            return None
        group.fail(path, "null is not allowed for this required numeric field")
        return None
    if not is_finite_number(value):
        group.fail(path, f"expected a finite JSON number, got {value!r}")
        return None
    return value


def pick(row: dict[str, Any], logical_name: str) -> Any:
    for key in ALIASES[logical_name]:
        if key in row:
            return row[key]
    return MISSING


def rows(dataset: dict[str, Any] | None, key: str, group: Group) -> list[dict[str, Any]]:
    if dataset is None:
        return []
    value = dataset.get(key, MISSING)
    path = f"{relative(DATASET)}.{key}"
    if not isinstance(value, list):
        group.fail(path, "must be an array")
        return []
    result = []
    for index, row in enumerate(value):
        if isinstance(row, dict):
            result.append(row)
        else:
            group.fail(f"{path}[{index}]", "row must be an object")
    return result


def keyed_rows(
    rows_value: list[dict[str, Any]], source: str, group: Group
) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    for index, row in enumerate(rows_value):
        ticker = row.get("ticker")
        path = f"{source}[{index}].ticker"
        if not isinstance(ticker, str) or not ticker.strip():
            group.fail(path, "must be a non-empty string")
            continue
        if ticker in result:
            group.fail(path, f"duplicate company row for {ticker}")
            continue
        result[ticker] = row
    return result


def series_for(row: dict[str, Any], source: str, group: Group) -> list[dict[str, Any]]:
    value = row.get("series", MISSING)
    if not isinstance(value, list):
        group.fail(f"{source}.series", "annual trajectory must be an array")
        return []
    result = []
    for index, item in enumerate(value):
        if isinstance(item, dict):
            result.append(item)
        else:
            group.fail(f"{source}.series[{index}]", "annual record must be an object")
    return result


def walk_finite_json(value: Any, path: str, group: Group) -> None:
    if isinstance(value, dict):
        for key, item in value.items():
            walk_finite_json(item, f"{path}.{key}", group)
    elif isinstance(value, list):
        for index, item in enumerate(value):
            walk_finite_json(item, f"{path}[{index}]", group)
    elif isinstance(value, float) and not math.isfinite(value):
        group.fail(path, "non-finite float found")


def _year(value: Any) -> int | None:
    if isinstance(value, int) and not isinstance(value, bool):
        return value
    return None


def check_universe_and_coverage(group: Group) -> None:
    """Group 1: count, both markets, uniqueness and continuous annual coverage."""
    dataset = load_dataset(group)
    if dataset is None:
        return

    declared = dataset.get("companyCount")
    number(group, declared, f"{relative(DATASET)}.companyCount")
    group.check(
        isinstance(declared, int) and not isinstance(declared, bool) and declared >= 115,
        f"{relative(DATASET)}.companyCount",
        f"must be an integer >= 115, got {declared!r}",
    )

    tab1 = keyed_rows(rows(dataset, "tab1ProfitPower", group), "tab1ProfitPower", group)
    tab2 = keyed_rows(rows(dataset, "tab2HealthCapital", group), "tab2HealthCapital", group)
    tab3 = keyed_rows(rows(dataset, "tab3CompounderSeeds", group), "tab3CompounderSeeds", group)
    actual = set(tab2)
    if isinstance(declared, int) and not isinstance(declared, bool):
        for name, mapping in (("tab1ProfitPower", tab1), ("tab2HealthCapital", tab2), ("tab3CompounderSeeds", tab3)):
            group.check(
                len(mapping) == declared,
                f"{relative(DATASET)}.{name}",
                f"unique company count {len(mapping)} != companyCount {declared}",
            )
    group.check(set(tab1) == actual, relative(DATASET), "tab1 and tab2 ticker sets differ")
    group.check(set(tab3) == actual, relative(DATASET), "tab3 and tab2 ticker sets differ")

    market_counts = {
        market: sum(1 for row in tab2.values() if row.get("market") == market)
        for market in ("US", "HKEX")
    }
    for market in ("US", "HKEX"):
        group.check(
            market_counts[market] > 0,
            f"{relative(DATASET)}.tab2HealthCapital",
            f"market {market} has no company rows",
        )
    breakdown = dataset.get("marketBreakdown")
    if not isinstance(breakdown, dict):
        group.fail(f"{relative(DATASET)}.marketBreakdown", "must be an object")
    else:
        for market in ("US", "HKEX"):
            value = breakdown.get(market)
            number(group, value, f"{relative(DATASET)}.marketBreakdown.{market}")
            group.check(
                isinstance(value, int) and not isinstance(value, bool) and value > 0,
                f"{relative(DATASET)}.marketBreakdown.{market}",
                "must be a positive integer",
            )
            group.check(
                value == market_counts[market],
                f"{relative(DATASET)}.marketBreakdown.{market}",
                f"declared {value!r}, actual {market_counts[market]}",
            )

    all_years: list[int] = []
    universe_companies: dict[str, dict[str, Any]] = {}
    try:
        universe = load_json_strict(UNIVERSE)
        raw_companies = universe.get("companies", []) if isinstance(universe, dict) else []
        if not isinstance(raw_companies, list) or not raw_companies:
            group.fail(relative(UNIVERSE), "companies must be a non-empty array")
        else:
            for index, company in enumerate(raw_companies):
                if not isinstance(company, dict) or not isinstance(company.get("ticker"), str):
                    group.fail(f"{relative(UNIVERSE)}.companies[{index}]", "missing ticker object")
                    continue
                ticker = company["ticker"]
                if ticker in universe_companies:
                    group.fail(f"{relative(UNIVERSE)}.companies[{index}].ticker", f"duplicate {ticker}")
                universe_companies[ticker] = company
    except (OSError, UnicodeError, ValueError) as exc:
        group.fail(relative(UNIVERSE), f"strict JSON load failed: {exc}")

    if universe_companies:
        coverage = len(actual) / len(universe_companies)
        group.check(
            coverage >= 0.96,
            relative(DATASET),
            f"universe coverage {coverage:.2%} < 96% ({len(actual)}/{len(universe_companies)})",
        )
        unknown = sorted(actual - set(universe_companies))
        group.check(not unknown, relative(DATASET), f"tickers absent from universe.json: {unknown}")

    for ticker, row in tab2.items():
        source = f"{relative(DATASET)}.tab2HealthCapital[{ticker}]"
        series = series_for(row, source, group)
        group.check(len(series) >= 3, f"{source}.series", f"requires >= 3 annual records, got {len(series)}")
        years: list[int] = []
        for index, item in enumerate(series):
            raw_year = pick(item, "fy")
            year = _year(raw_year)
            if year is None:
                group.fail(f"{source}.series[{index}].fy", f"expected integer fiscal year, got {raw_year!r}")
            else:
                years.append(year)
        if len(years) == len(series):
            group.check(len(set(years)) == len(years), f"{source}.series", f"duplicate fiscal years: {years}")
            group.check(years == sorted(years), f"{source}.series", f"fiscal years must be ascending: {years}")
            if years:
                expected_years = list(range(years[0], years[-1] + 1))
                group.check(years == expected_years, f"{source}.series", f"non-consecutive fiscal years: {years}")
                all_years.extend(years)
                latest = row.get("latest_fiscal_year", row.get("latestFiscalYear", MISSING))
                group.check(latest == years[-1], f"{source}.latest_fiscal_year", f"must equal latest series year {years[-1]}")
                years_count = row.get("years_count", row.get("yearsCount", MISSING))
                group.check(years_count == len(years), f"{source}.years_count", f"must equal series length {len(years)}")
                if ticker in tab1:
                    tab1_year = tab1[ticker].get("latest_fiscal_year", tab1[ticker].get("latestFiscalYear"))
                    group.check(tab1_year == years[-1], f"{relative(DATASET)}.tab1ProfitPower[{ticker}]", "latest fiscal year differs from series")
                if ticker in tab3:
                    base_year = tab3[ticker].get("base_fiscal_year", tab3[ticker].get("baseFiscalYear"))
                    group.check(base_year == years[-1], f"{relative(DATASET)}.tab3CompounderSeeds[{ticker}]", "base fiscal year differs from series")
        if ticker in universe_companies:
            expected_market = universe_companies[ticker].get("market")
            expected_regime = universe_companies[ticker].get("accountingRegime")
            group.check(row.get("market") == expected_market, f"{source}.market", f"expected {expected_market!r}")
            actual_regime = row.get("accounting_regime", row.get("accountingRegime"))
            group.check(actual_regime == expected_regime, f"{source}.accounting_regime", f"expected {expected_regime!r}")

    span = dataset.get("fiscalYearSpan")
    if all_years:
        group.check(
            isinstance(span, list) and len(span) == 2 and span == [min(all_years), max(all_years)],
            f"{relative(DATASET)}.fiscalYearSpan",
            f"expected [{min(all_years)}, {max(all_years)}], got {span!r}",
        )
    group.note(f"declared={declared!r}, unique={len(actual)}, markets={market_counts}, annual_records={len(all_years)}")


def check_numeric_quality(group: Group) -> None:
    """Group 2: strict JSON numbers, revenue scale, health and capital returns."""
    dataset = load_dataset(group)
    if dataset is None:
        return
    walk_finite_json(dataset, relative(DATASET), group)

    fx_rates = dataset.get("fxRatesToUsd")
    if not isinstance(fx_rates, dict) or not fx_rates:
        group.fail(f"{relative(DATASET)}.fxRatesToUsd", "must be a non-empty object")
    else:
        for currency, value in fx_rates.items():
            parsed = number(group, value, f"{relative(DATASET)}.fxRatesToUsd.{currency}")
            if parsed is not None:
                group.check(parsed > 0, f"{relative(DATASET)}.fxRatesToUsd.{currency}", "FX rate must be > 0")
        group.check(fx_rates.get("USD") == 1, f"{relative(DATASET)}.fxRatesToUsd.USD", "must be numeric 1")

    tab1 = keyed_rows(rows(dataset, "tab1ProfitPower", group), "tab1ProfitPower", group)
    tab2 = keyed_rows(rows(dataset, "tab2HealthCapital", group), "tab2HealthCapital", group)
    tab3 = keyed_rows(rows(dataset, "tab3CompounderSeeds", group), "tab3CompounderSeeds", group)
    annual_count = 0
    for ticker, row in tab2.items():
        source = f"{relative(DATASET)}.tab2HealthCapital[{ticker}]"
        series = series_for(row, source, group)
        annual_count += len(series)
        for index, item in enumerate(series):
            item_path = f"{source}.series[{index}]"
            year = pick(item, "fy")
            if year is not MISSING:
                item_path = f"{source}.series[{year!r}]"
            revenue = number(group, pick(item, "revenue_usd"), f"{item_path}.revUsdMn")
            number(group, pick(item, "net_income_usd"), f"{item_path}.niUsdMn")
            health = number(group, pick(item, "health"), f"{item_path}.healthScore")
            shares = number(group, pick(item, "shares"), f"{item_path}.sharesMn", nullable=True)
            if revenue is not None:
                group.check(100 <= revenue <= 1_000_000, f"{item_path}.revUsdMn", f"outside [100, 1,000,000]: {revenue}")
            if health is not None:
                group.check(0 <= health <= 100, f"{item_path}.healthScore", f"outside [0, 100]: {health}")
            if shares is not None:
                group.check(shares > 0, f"{item_path}.sharesMn", "share count must be > 0 when present")
            for logical in (
                "revenue_native",
                "dividends_usd",
                "buybacks_usd",
                "gross_margin",
                "net_cash_usd",
                "gross_profit_native",
                "gross_profit_usd",
                "net_cash_native",
                "roic",
                "ocf_to_ni",
            ):
                value = number(group, pick(item, logical), f"{item_path}.{logical}", required=False, nullable=True)
                if logical in ("dividends_usd", "buybacks_usd") and value is not None:
                    group.check(value >= 0, f"{item_path}.{logical}", f"must be >= 0, got {value}")

        # The published view exposes their sum; the two components are optional
        # in JSON but are mandatory annual columns in the CSV checked below.
        for key in ("cum_dividends_usd_mn", "cum_buybacks_usd_mn"):
            value = number(group, row.get(key, MISSING), f"{source}.{key}", required=False, nullable=True)
            if value is not None:
                group.check(value >= 0, f"{source}.{key}", "cumulative capital return must be >= 0")
        capital_return = number(group, row.get("cum_capital_return_usd_mn", MISSING), f"{source}.cum_capital_return_usd_mn")
        if capital_return is not None:
            group.check(capital_return >= 0, f"{source}.cum_capital_return_usd_mn", "cumulative capital return must be >= 0")

    for ticker, row in tab1.items():
        source = f"{relative(DATASET)}.tab1ProfitPower[{ticker}]"
        revenue = number(group, row.get("revenue_usd_mn", MISSING), f"{source}.revenue_usd_mn")
        number(group, row.get("net_income_usd_mn", MISSING), f"{source}.net_income_usd_mn")
        number(group, row.get("net_income_native_mn", MISSING), f"{source}.net_income_native_mn")
        for key in ("gross_margin_pct", "operating_margin_pct", "net_margin_pct", "core_return_pct", "ocf_to_ni_ratio"):
            number(group, row.get(key, MISSING), f"{source}.{key}", required=False, nullable=True)
        if revenue is not None:
            group.check(100 <= revenue <= 1_000_000, f"{source}.revenue_usd_mn", f"outside allowed scale: {revenue}")

    for ticker, row in tab3.items():
        source = f"{relative(DATASET)}.tab3CompounderSeeds[{ticker}]"
        for key in (
            "base_net_income_usd_mn",
            "base_compounding_profit_usd_mn",
            "base_shares_mn",
            "hist_revenue_cagr_pct",
            "hist_annual_buyback_shrink_pct",
            "share_price",
            "market_cap_usd_mn",
            "reference_multiple_pe",
            "dividend_yield_pct",
        ):
            value = number(group, row.get(key, MISSING), f"{source}.{key}", required=False, nullable=True)
            if key in ("base_shares_mn", "share_price", "market_cap_usd_mn", "reference_multiple_pe") and value is not None:
                group.check(value > 0, f"{source}.{key}", "must be > 0 when present")
            if key == "dividend_yield_pct" and value is not None:
                group.check(value >= 0, f"{source}.{key}", "must be >= 0")

    try:
        size = DATASET.stat().st_size
        declared = dataset.get("companyCount")
        if isinstance(declared, int) and not isinstance(declared, bool) and declared <= 120:
            group.check(size < 450 * 1024, relative(DATASET), f"120-company bundle must be < 450 KiB, got {size} bytes")
        group.note(f"annual_records_checked={annual_count}, json_bytes={size}")
    except OSError as exc:
        group.fail(relative(DATASET), f"cannot stat file: {exc}")


def check_financial_regimes(group: Group) -> None:
    """Group 3: financial institutions never receive synthetic corporate metrics."""
    dataset = load_dataset(group)
    if dataset is None:
        return
    tab1 = keyed_rows(rows(dataset, "tab1ProfitPower", group), "tab1ProfitPower", group)
    tab2 = keyed_rows(rows(dataset, "tab2HealthCapital", group), "tab2HealthCapital", group)
    financial_count = 0
    for ticker, row in tab2.items():
        regime = row.get("accounting_regime", row.get("accountingRegime"))
        if regime not in ("BANK", "INSURER"):
            continue
        financial_count += 1
        source2 = f"{relative(DATASET)}.tab2HealthCapital[{ticker}]"
        group.check("net_cash_usd_mn" in row or "netCashUsdMn" in row, source2, "net_cash_usd_mn key must exist and be null")
        group.check(pick(row, "net_cash_usd") is None, f"{source2}.net_cash_usd_mn", "BANK/INSURER value must be null")
        if ticker in tab1:
            row1 = tab1[ticker]
            source1 = f"{relative(DATASET)}.tab1ProfitPower[{ticker}]"
            group.check("gross_margin_pct" in row1 or "grossMarginPct" in row1, source1, "gross_margin_pct key must exist and be null")
            group.check(pick(row1, "gross_margin") is None, f"{source1}.gross_margin_pct", "BANK/INSURER value must be null")
        else:
            group.fail(relative(DATASET), f"financial company {ticker} missing from tab1")
        for index, item in enumerate(series_for(row, source2, group)):
            for logical in (
                "gross_margin",
                "net_cash_usd",
                "gross_profit_native",
                "gross_profit_usd",
                "net_cash_native",
                "roic",
                "ocf_to_ni",
            ):
                value = pick(item, logical)
                if value is not MISSING:
                    group.check(value is None, f"{source2}.series[{index}].{logical}", "BANK/INSURER annual value must be null")
    group.note(f"financial_company_rows_checked={financial_count}; CSV annual nulls are checked independently in group 6")


def _csv_native_revenue_map(group: Group) -> dict[tuple[str, int], float]:
    """Read-only fallback for native revenue when the compact series omits it."""
    result: dict[tuple[str, int], float] = {}
    try:
        with CSV_PATH.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            for line, row in enumerate(reader, start=2):
                ticker = row.get("ticker", "")
                if ticker not in FLAGSHIPS:
                    continue
                try:
                    year = int(row.get("fiscal_year", ""))
                    value = float(row.get("revenue_native_mn", ""))
                except (TypeError, ValueError):
                    continue
                if math.isfinite(value):
                    result[(ticker, year)] = value
    except OSError as exc:
        group.fail(relative(CSV_PATH), f"cannot read flagship fallback revenue: {exc}")
    return result


def check_flagships(group: Group) -> None:
    """Group 4: compare latest native-currency revenue with read-only workbench JSON."""
    dataset = load_dataset(group)
    if dataset is None:
        return
    tab1 = keyed_rows(rows(dataset, "tab1ProfitPower", group), "tab1ProfitPower", group)
    tab2 = keyed_rows(rows(dataset, "tab2HealthCapital", group), "tab2HealthCapital", group)
    tab3 = keyed_rows(rows(dataset, "tab3CompounderSeeds", group), "tab3CompounderSeeds", group)
    csv_revenue = _csv_native_revenue_map(group)
    source_hashes: dict[Path, str] = {}

    for ticker in FLAGSHIPS:
        source_path = ROOT / "data" / "companies" / f"{ticker}.json"
        if ticker not in tab2:
            group.fail(relative(DATASET), f"flagship {ticker} is absent from tab2")
            continue
        for name, mapping in (("tab1ProfitPower", tab1), ("tab2HealthCapital", tab2), ("tab3CompounderSeeds", tab3)):
            row = mapping.get(ticker)
            if row is None:
                group.fail(relative(DATASET), f"flagship {ticker} is absent from {name}")
            else:
                group.check(row.get("has_deep_dive") == 1 and not isinstance(row.get("has_deep_dive"), bool), f"{relative(DATASET)}.{name}[{ticker}].has_deep_dive", "must be numeric 1")

        source2 = f"{relative(DATASET)}.tab2HealthCapital[{ticker}]"
        series = series_for(tab2[ticker], source2, group)
        latest_item: dict[str, Any] | None = None
        latest_year: int | None = None
        valid_years = [(pick(item, "fy"), item) for item in series]
        valid_years = [(year, item) for year, item in valid_years if isinstance(year, int) and not isinstance(year, bool)]
        if valid_years:
            latest_year, latest_item = max(valid_years, key=lambda pair: pair[0])
        actual_native = pick(latest_item or {}, "revenue_native")
        if actual_native is MISSING and ticker in tab1:
            actual_native = tab1[ticker].get("revenue_native_mn", MISSING)
        if actual_native is MISSING and latest_year is not None:
            actual_native = csv_revenue.get((ticker, latest_year), MISSING)
        actual = number(group, actual_native, f"{source2}.latest.revenue_native_mn")

        try:
            source_hashes[source_path] = hashlib.sha256(source_path.read_bytes()).hexdigest()
            reference = load_json_strict(source_path)
        except (OSError, UnicodeError, ValueError) as exc:
            group.fail(relative(source_path), f"strict read-only reference load failed: {exc}")
            continue
        meta = reference.get("meta", {}) if isinstance(reference, dict) else {}
        group.check(meta.get("ticker") == ticker, f"{relative(source_path)}.meta.ticker", f"expected {ticker}")
        reporting_currency = tab2[ticker].get("reporting_currency", tab2[ticker].get("reportingCurrency"))
        # tab2's base SQL contract need not carry currency; tab1 does.
        if not reporting_currency and ticker in tab1:
            reporting_currency = tab1[ticker].get("reporting_currency", tab1[ticker].get("reportingCurrency"))
        group.check(
            reporting_currency == meta.get("reportingCurrency"),
            f"{relative(DATASET)}[{ticker}].reporting_currency",
            f"dataset {reporting_currency!r} != reference {meta.get('reportingCurrency')!r}",
        )
        history = reference.get("historicalFinancials", {}) if isinstance(reference, dict) else {}
        income = history.get("incomeStatement", {}) if isinstance(history, dict) else {}
        reference_values = income.get("revenueTotal") if isinstance(income, dict) else None
        fiscal_years = meta.get("fiscalYears") if isinstance(meta, dict) else None
        if not isinstance(reference_values, list) or not reference_values:
            group.fail(f"{relative(source_path)}.historicalFinancials.incomeStatement.revenueTotal", "must be a non-empty numeric array")
            continue
        reference_native = reference_values[-1]
        expected = number(group, reference_native, f"{relative(source_path)}.historicalFinancials.incomeStatement.revenueTotal[-1]")
        if not isinstance(fiscal_years, list) or len(fiscal_years) != len(reference_values) or not fiscal_years:
            group.fail(f"{relative(source_path)}.meta.fiscalYears", "must align non-empty fiscalYears with revenueTotal")
            continue
        match = re.fullmatch(r"(?:FY)?(\d{4})", str(fiscal_years[-1]), re.IGNORECASE)
        if not match:
            group.fail(f"{relative(source_path)}.meta.fiscalYears[-1]", f"cannot parse {fiscal_years[-1]!r}")
            continue
        reference_year = int(match.group(1))
        group.check(latest_year == reference_year, f"{source2}.latest.fiscal_year", f"dataset {latest_year!r} != reference FY{reference_year}")
        if actual is not None and expected is not None:
            if expected == 0:
                relative_error = 0.0 if actual == 0 else math.inf
            else:
                relative_error = abs(actual - expected) / abs(expected)
            group.check(
                relative_error < 0.001,
                f"{source2}.latest.revenue_native_mn",
                f"FY{reference_year} actual={actual}, read-only reference={expected}, relative_error={relative_error:.6%} must be < 0.1%",
            )
            group.note(f"{ticker} FY{reference_year}: native={actual}, reference={expected}, error={relative_error:.6%}")

    for path, before in source_hashes.items():
        try:
            after = hashlib.sha256(path.read_bytes()).hexdigest()
            group.check(after == before, relative(path), "read-only reference hash changed during validation")
        except OSError as exc:
            group.fail(relative(path), f"read-only hash recheck failed: {exc}")


def _insert_sql_replay_samples(connection: sqlite3.Connection) -> None:
    """Insert deterministic in-memory fixtures: two companies, three years each."""
    companies = [
        (
            "TEST.US", "TEST", None, "测试实体", "Test Operating Co", "US", "tech_ai",
            "测试科技", "Test Technology", "US GAAP", "USD", "USD", "NON_FIN", 0, None, 1, "YFINANCE",
        ),
        (
            "TEST.HK", "TEST.HK", None, "测试银行", "Test Bank", "HKEX", "financials_fig",
            "测试金融", "Test Financials", "IFRS", "HKD", "HKD", "BANK", 0, None, 1, "YFINANCE",
        ),
    ]
    connection.executemany(
        """
        INSERT INTO dim_companies (
            ticker, yfinance_symbol, sec_cik, name_zh, name_en, market, sector_code,
            subsector_zh, subsector_en, accounting_std, reporting_currency,
            trading_currency, accounting_regime, has_deep_dive, deep_dive_url,
            batch_tier, data_source
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        companies,
    )

    fact_columns = (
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
    )
    for ticker in ("TEST.US", "TEST.HK"):
        is_bank = ticker == "TEST.HK"
        fx = 7.8 if is_bank else 1.0
        for offset, fiscal_year in enumerate((2022, 2023, 2024)):
            revenue_native = (2_000.0 if is_bank else 1_000.0) + offset * 100.0
            net_income_native = (200.0 if is_bank else 120.0) + offset * 10.0
            gross_native = None if is_bank else revenue_native * 0.5
            ocf_native = None if is_bank else net_income_native + 30.0
            capex_native = None if is_bank else 30.0
            fcf_native = None if is_bank else ocf_native - capex_native
            net_cash_native = None if is_bank else 300.0
            equity_native = (1_500.0 if is_bank else 1_000.0) + offset * 50.0
            record = {
                "ticker": ticker,
                "fiscal_year": fiscal_year,
                "period_end_date": f"{fiscal_year}-12-31",
                "fx_to_usd": fx,
                "revenue_native_mn": revenue_native,
                "gross_profit_native_mn": gross_native,
                "operating_income_native_mn": net_income_native * 1.5,
                "net_income_native_mn": net_income_native,
                "ocf_native_mn": ocf_native,
                "capex_native_mn": capex_native,
                "fcf_native_mn": fcf_native,
                "cash_and_st_native_mn": None if is_bank else 500.0,
                "total_debt_native_mn": None if is_bank else 200.0,
                "net_cash_native_mn": net_cash_native,
                "total_equity_native_mn": equity_native,
                "dividends_paid_native_mn": 20.0 * fx,
                "buybacks_native_mn": 10.0 * fx,
                "diluted_shares_mn": 100.0 - offset,
                "revenue_usd_mn": revenue_native / fx,
                "gross_profit_usd_mn": None if is_bank else gross_native,
                "operating_income_usd_mn": net_income_native * 1.5 / fx,
                "net_income_usd_mn": net_income_native / fx,
                "ocf_usd_mn": None if is_bank else ocf_native,
                "fcf_usd_mn": None if is_bank else fcf_native,
                "net_cash_usd_mn": net_cash_native,
                "total_equity_usd_mn": equity_native / fx,
                "dividends_paid_usd_mn": 20.0,
                "buybacks_usd_mn": 10.0,
                "gross_margin_pct": None if is_bank else 50.0,
                "operating_margin_pct": net_income_native * 1.5 / revenue_native * 100.0,
                "net_margin_pct": net_income_native / revenue_native * 100.0,
                "roe_pct": 12.0,
                "roic_pct": None if is_bank else 15.0,
                "ocf_to_ni_ratio": None if is_bank else ocf_native / net_income_native,
                "health_score": (75.0 if is_bank else 70.0) + offset,
            }
            # Keep inserts keyed by the published schema contract, never by fixture order.
            values = [record[column] for column in fact_columns]
            placeholders = ", ".join("?" for _ in fact_columns)
            connection.execute(
                f"INSERT INTO fact_annual_financials ({', '.join(fact_columns)}) VALUES ({placeholders})",
                values,
            )

    connection.executemany(
        """
        INSERT INTO market_valuation_snapshots (
            ticker, snapshot_date, share_price, trading_currency,
            market_cap_usd_mn, pe_ttm, pb_latest, pfcf_latest, dividend_yield_pct
        ) VALUES (?, '2025-01-31', ?, ?, ?, 15.0, 2.0, 12.0, 2.5)
        """,
        (("TEST.US", 50.0, "USD", 10_000.0), ("TEST.HK", 80.0, "HKD", 8_000.0)),
    )
    connection.executemany(
        """
        INSERT INTO etl_quality_audit (
            ticker, years_covered, min_fiscal_year, max_fiscal_year,
            source_tag, quality_grade, audit_note
        ) VALUES (?, 3, 2022, 2024, 'YFINANCE', 'PASS_CLEAN', ?)
        """,
        (("TEST.US", "in-memory non-financial fixture"), ("TEST.HK", "in-memory bank fixture")),
    )


def check_sqlite_replay(group: Group) -> None:
    """Group 5: execute the real schema/views in memory with six annual rows."""
    try:
        schema = SCHEMA_SQL.read_text(encoding="utf-8-sig")
        views = VIEWS_SQL.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError) as exc:
        group.fail(f"{relative(SCHEMA_SQL)} / {relative(VIEWS_SQL)}", f"SQL read failed: {exc}")
        return

    for function_name in ("RANK", "PERCENT_RANK", "FIRST_VALUE", "LAG"):
        group.check(
            re.search(rf"\b{function_name}\s*\(\s*(?:[^)]*)\)\s+OVER\b", views, re.IGNORECASE | re.DOTALL) is not None,
            relative(VIEWS_SQL),
            f"required window function {function_name}() OVER is missing",
        )

    try:
        with sqlite3.connect(":memory:") as connection:
            connection.row_factory = sqlite3.Row
            connection.execute("PRAGMA foreign_keys = ON")
            connection.executescript(schema)
            connection.executescript(views)
            _insert_sql_replay_samples(connection)
            connection.commit()

            tables = {
                row[0]
                for row in connection.execute(
                    "SELECT name FROM sqlite_master WHERE type = 'table'"
                )
            }
            expected_tables = {
                "dim_companies",
                "fact_annual_financials",
                "market_valuation_snapshots",
                "etl_quality_audit",
            }
            group.check(expected_tables <= tables, relative(SCHEMA_SQL), f"missing tables: {sorted(expected_tables - tables)}")
            group.check(
                connection.execute("SELECT COUNT(*) FROM dim_companies").fetchone()[0] == 2,
                relative(SCHEMA_SQL),
                "replay must contain exactly two companies",
            )
            group.check(
                connection.execute("SELECT COUNT(*) FROM fact_annual_financials").fetchone()[0] == 6,
                relative(SCHEMA_SQL),
                "replay must contain exactly two companies x three years",
            )
            group.check(
                connection.execute("SELECT COUNT(*) FROM market_valuation_snapshots").fetchone()[0] == 2,
                relative(SCHEMA_SQL),
                "replay must contain two valuation snapshots",
            )

            for view in VIEW_NAMES:
                cursor = connection.execute(f"SELECT * FROM {view} ORDER BY ticker")
                result = cursor.fetchall()
                group.check(len(result) == 2, f"{relative(VIEWS_SQL)}:{view}", f"expected 2 query rows, got {len(result)}")
                group.check(bool(cursor.description), f"{relative(VIEWS_SQL)}:{view}", "query returned no column contract")

            latest = {
                row["ticker"]: row
                for row in connection.execute("SELECT * FROM vw_tab1_profit_power")
            }
            group.check(latest["TEST.US"]["latest_fiscal_year"] == 2024, relative(VIEWS_SQL), "tab1 did not select latest year")
            group.check(latest["TEST.HK"]["gross_margin_pct"] is None, relative(VIEWS_SQL), "bank gross margin must replay as NULL")

            health = {
                row["ticker"]: row
                for row in connection.execute("SELECT * FROM vw_tab2_health_capital")
            }
            operating = health["TEST.US"]
            expected_health = {
                "years_count": 3,
                "start_fiscal_year": 2022,
                "latest_fiscal_year": 2024,
                "health_y_minus_2": 70.0,
                "health_y_minus_1": 71.0,
                "health_score_latest": 72.0,
                "health_delta_multiyear": 2.0,
                "share_count_change_pct": -2.0,
                "cum_capital_return_usd_mn": 90.0,
            }
            for key, expected in expected_health.items():
                actual = operating[key]
                group.check(actual == expected, f"{relative(VIEWS_SQL)}:vw_tab2_health_capital.{key}", f"expected {expected}, got {actual}")
            group.check(health["TEST.HK"]["net_cash_usd_mn"] is None, relative(VIEWS_SQL), "bank net cash must replay as NULL")

            seeds = {
                row["ticker"]: row
                for row in connection.execute("SELECT * FROM vw_tab3_compounder_seed")
            }
            for ticker in ("TEST.US", "TEST.HK"):
                group.check(seeds[ticker]["base_fiscal_year"] == 2024, relative(VIEWS_SQL), f"{ticker} base year mismatch")
                group.check(seeds[ticker]["n_years"] == 3, relative(VIEWS_SQL), f"{ticker} n_years mismatch")
                group.check(seeds[ticker]["market_cap_usd_mn"] is not None, relative(VIEWS_SQL), f"{ticker} snapshot was not joined")
                group.check(seeds[ticker]["reference_multiple_pe"] == 15.0, relative(VIEWS_SQL), f"{ticker} P/E snapshot was not joined")
        group.note(f"sqlite={sqlite3.sqlite_version}; 2 companies x 3 years + 2 snapshots; all 3 views queried")
    except (sqlite3.Error, KeyError, TypeError) as exc:
        group.fail(f"{relative(SCHEMA_SQL)} / {relative(VIEWS_SQL)}", f"in-memory SQL replay failed: {type(exc).__name__}: {exc}")


def _parse_csv_number(raw: str | None, path: str, group: Group, required: bool) -> float | None:
    value = "" if raw is None else raw.strip()
    if not value:
        if required:
            group.fail(path, "required numeric CSV cell is empty")
        return None
    try:
        parsed = float(value)
    except ValueError:
        group.fail(path, f"invalid numeric cell {raw!r}")
        return None
    if not math.isfinite(parsed):
        group.fail(path, f"non-finite numeric cell {raw!r}")
        return None
    return parsed


def check_csv_export(group: Group) -> None:
    """Group 6: wide header, >=350 annual rows, finite values and FIG nulls."""
    try:
        with CSV_PATH.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            headers = reader.fieldnames
            if not headers:
                group.fail(relative(CSV_PATH), "CSV header is missing or empty")
                return
            group.check(all(header and header.strip() for header in headers), relative(CSV_PATH), "blank header name found")
            duplicates = sorted({header for header in headers if headers.count(header) > 1})
            group.check(not duplicates, relative(CSV_PATH), f"duplicate CSV headers: {duplicates}")
            missing = sorted(REQUIRED_CSV_COLUMNS - set(headers))
            group.check(not missing, relative(CSV_PATH), f"incomplete wide-table header; missing: {missing}")

            record_count = 0
            seen: set[tuple[str, int]] = set()
            years_by_ticker: dict[str, list[int]] = {}
            for line, row in enumerate(reader, start=2):
                if None in row:
                    group.fail(f"{relative(CSV_PATH)}:{line}", f"row has {len(row[None])} excess cells")
                if all(not (value or "").strip() for key, value in row.items() if key is not None):
                    continue
                record_count += 1
                ticker = (row.get("ticker") or "").strip()
                if not ticker:
                    group.fail(f"{relative(CSV_PATH)}:{line}.ticker", "empty ticker")
                raw_year = (row.get("fiscal_year") or "").strip()
                if not re.fullmatch(r"\d{4}", raw_year):
                    group.fail(f"{relative(CSV_PATH)}:{line}.fiscal_year", f"expected four-digit integer, got {raw_year!r}")
                    year = None
                else:
                    year = int(raw_year)
                    key = (ticker, year)
                    if key in seen:
                        group.fail(f"{relative(CSV_PATH)}:{line}", f"duplicate ticker/fiscal_year {key}")
                    seen.add(key)
                    years_by_ticker.setdefault(ticker, []).append(year)

                for column in sorted(CSV_NUMERIC_COLUMNS & set(headers)):
                    parsed = _parse_csv_number(
                        row.get(column),
                        f"{relative(CSV_PATH)}:{line}.{column}",
                        group,
                        column in CSV_REQUIRED_NUMERIC,
                    )
                    if parsed is None:
                        continue
                    if column == "fiscal_year" and not re.fullmatch(r"\d{4}", (row.get(column) or "").strip()):
                        group.fail(f"{relative(CSV_PATH)}:{line}.{column}", "must be an integer, not a float/string decimal")
                    if column == "revenue_usd_mn":
                        group.check(100 <= parsed <= 1_000_000, f"{relative(CSV_PATH)}:{line}.{column}", f"outside [100, 1,000,000]: {parsed}")
                    if column == "health_score":
                        group.check(0 <= parsed <= 100, f"{relative(CSV_PATH)}:{line}.{column}", f"outside [0, 100]: {parsed}")
                    if column in ("dividends_paid_usd_mn", "buybacks_usd_mn", "dividends_paid_native_mn", "buybacks_native_mn", "capex_native_mn"):
                        group.check(parsed >= 0, f"{relative(CSV_PATH)}:{line}.{column}", f"must be >= 0, got {parsed}")
                    if column in ("fx_to_usd", "diluted_shares_mn"):
                        group.check(parsed > 0, f"{relative(CSV_PATH)}:{line}.{column}", f"must be > 0, got {parsed}")

                if (row.get("accounting_regime") or "").strip() in ("BANK", "INSURER"):
                    for column in sorted(FIG_NULL_COLUMNS & set(headers)):
                        group.check(
                            not (row.get(column) or "").strip(),
                            f"{relative(CSV_PATH)}:{line}.{column}",
                            "BANK/INSURER annual cell must be empty (SQL NULL), not an invented number",
                        )

            group.check(record_count >= 350, relative(CSV_PATH), f"requires >= 350 annual records, got {record_count}")
            for ticker, years in years_by_ticker.items():
                ordered = sorted(years)
                group.check(len(ordered) >= 3, f"{relative(CSV_PATH)}[{ticker}]", f"requires >= 3 annual rows, got {len(ordered)}")
                group.check(ordered == list(range(ordered[0], ordered[-1] + 1)), f"{relative(CSV_PATH)}[{ticker}]", f"non-consecutive years: {ordered}")
            group.note(f"annual_records={record_count}, companies={len(years_by_ticker)}, columns={len(headers)}")
    except (OSError, UnicodeError, csv.Error) as exc:
        group.fail(relative(CSV_PATH), f"CSV validation failed: {exc}")


def reference_compounder(
    years: int,
    growth: float,
    shrink: float,
    dividend_yield: float,
    entry_pe: float,
    exit_pe: float,
) -> dict[str, float]:
    """Direct implementation of the mission formula; no JavaScript is executed."""
    if not isinstance(years, int) or isinstance(years, bool) or years < 1:
        raise ValueError("years must be a positive integer")
    if shrink >= 0.5:
        raise ValueError("shrink must be < 0.5; negative values represent dilution")
    if growth <= -1 or dividend_yield < 0 or entry_pe <= 0 or exit_pe <= 0:
        raise ValueError("invalid compounding input")
    share_ratio = (1.0 - shrink) ** years
    profit_ratio = (1.0 + growth) ** years
    eps_ratio = profit_ratio / share_ratio
    price_ratio = eps_ratio * exit_pe / entry_pe
    cumulative_dividend = sum(
        dividend_yield * (1.0 + growth) ** (period - 1)
        for period in range(1, years + 1)
    )
    total_value = price_ratio + cumulative_dividend
    if total_value <= 0:
        raise ValueError("total value must be positive")
    return {
        "shareRatio": share_ratio,
        "profitRatio": profit_ratio,
        "epsRatio": eps_ratio,
        "priceRatio": price_ratio,
        "cumDivRatio": cumulative_dividend,
        "totalValueMultiple": total_value,
        "totalReturnCagrPct": (total_value ** (1.0 / years) - 1.0) * 100.0,
    }


def _strip_js_comments(source: str) -> str:
    """Remove comments while preserving strings, so comments cannot spoof formulas."""
    output: list[str] = []
    index = 0
    quote: str | None = None
    escaped = False
    while index < len(source):
        char = source[index]
        following = source[index + 1] if index + 1 < len(source) else ""
        if quote is not None:
            output.append(char)
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == quote:
                quote = None
            index += 1
            continue
        if char in ('"', "'", "`"):
            quote = char
            output.append(char)
            index += 1
        elif char == "/" and following == "/":
            index += 2
            while index < len(source) and source[index] not in "\r\n":
                index += 1
        elif char == "/" and following == "*":
            index += 2
            while index + 1 < len(source) and source[index:index + 2] != "*/":
                index += 1
            index = min(len(source), index + 2)
        else:
            output.append(char)
            index += 1
    return "".join(output)


def _assigned_expression(code: str, name: str) -> str | None:
    match = re.search(rf"\b(?:const|let|var)\s+{re.escape(name)}\s*=\s*([^;]+);", code, re.DOTALL)
    return match.group(1) if match else None


def _has_identifier(expression: str, fragments: tuple[str, ...]) -> bool:
    identifiers = re.findall(r"[A-Za-z_$][\w$]*", expression)
    return any(any(fragment.lower() in identifier.lower() for fragment in fragments) for identifier in identifiers)


def _has_time_identifier(expression: str) -> bool:
    identifiers = re.findall(r"[A-Za-z_$][\w$]*", expression)
    return any(identifier == "T" or "year" in identifier.lower() for identifier in identifiers)


def check_compounder_engine(group: Group) -> None:
    """Group 7: static JS structure plus fixed, independent Python vectors."""
    try:
        source = ENGINE_JS.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError) as exc:
        group.fail(relative(ENGINE_JS), f"engine read failed: {exc}")
        return

    for dom_name in ("document", "window"):
        group.check(
            re.search(rf"\b{dom_name}\b", source) is None,
            relative(ENGINE_JS),
            f"zero-DOM engine contains forbidden identifier {dom_name!r}",
        )
    group.check(
        re.search(r"\bexport\s+(?:async\s+)?function\s+simulateCompounder\s*\(", source) is not None
        or re.search(r"\bexport\s+(?:const|let|var)\s+simulateCompounder\b", source) is not None
        or re.search(r"\bexport\s*\{[^}]*\bsimulateCompounder\b[^}]*\}", source, re.DOTALL) is not None,
        relative(ENGINE_JS),
        "simulateCompounder must be an ES-module export",
    )

    code = _strip_js_comments(source)
    share = _assigned_expression(code, "shareRatio")
    profit = _assigned_expression(code, "profitRatio")
    eps = _assigned_expression(code, "epsRatio")
    price = _assigned_expression(code, "priceRatio")
    total = _assigned_expression(code, "totalValueMultiple")
    cagr = _assigned_expression(code, "totalReturnCagrPct")

    if group.check(share is not None, relative(ENGINE_JS), "missing shareRatio assignment"):
        compact = re.sub(r"\s+", "", share)
        group.check("1-" in compact, relative(ENGINE_JS), "shareRatio must use (1 - shrink)")
        group.check(_has_identifier(share, ("shrink",)), relative(ENGINE_JS), "shareRatio must depend on shrink rate")
        group.check(_has_time_identifier(share), relative(ENGINE_JS), "shareRatio must exponentiate by years")
        group.check("**" in share or re.search(r"\bMath\s*\.\s*pow\s*\(", share) is not None, relative(ENGINE_JS), "shareRatio must use exponentiation")
    if group.check(profit is not None, relative(ENGINE_JS), "missing profitRatio assignment"):
        compact = re.sub(r"\s+", "", profit)
        group.check("1+" in compact, relative(ENGINE_JS), "profitRatio must use (1 + growth)")
        group.check(_has_identifier(profit, ("growth",)), relative(ENGINE_JS), "profitRatio must depend on growth")
        group.check(_has_time_identifier(profit), relative(ENGINE_JS), "profitRatio must exponentiate by years")
        group.check("**" in profit or re.search(r"\bMath\s*\.\s*pow\s*\(", profit) is not None, relative(ENGINE_JS), "profitRatio must use exponentiation")
    if group.check(eps is not None, relative(ENGINE_JS), "missing epsRatio assignment"):
        compact = re.sub(r"\s+", "", eps)
        group.check("profitRatio/shareRatio" in compact, relative(ENGINE_JS), "epsRatio must be profitRatio / shareRatio")
    if group.check(price is not None, relative(ENGINE_JS), "missing priceRatio assignment"):
        group.check(_has_identifier(price, ("epsRatio",)), relative(ENGINE_JS), "priceRatio must depend on epsRatio")
        group.check(_has_identifier(price, ("exitPe",)) and _has_identifier(price, ("entryPe",)), relative(ENGINE_JS), "priceRatio must use exitPe / entryPe")
        group.check("*" in price and "/" in price, relative(ENGINE_JS), "priceRatio must multiply EPS by exit/entry valuation ratio")
    group.check(_assigned_expression(code, "cumDivRatio") is not None, relative(ENGINE_JS), "missing cumDivRatio initialization")
    dividend_update = re.search(r"\bcumDivRatio\s*\+=\s*([^;]+);", code, re.DOTALL)
    if group.check(dividend_update is not None, relative(ENGINE_JS), "cumDivRatio must accumulate annual dividends"):
        expression = dividend_update.group(1)
        group.check(_has_identifier(expression, ("div", "yield")), relative(ENGINE_JS), "dividend accumulation must use dividend yield")
        group.check(_has_identifier(expression, ("growth",)), relative(ENGINE_JS), "dividend accumulation must grow with business profit")
        group.check(re.search(r"(?:t|period|year)\s*-\s*1\b", expression) is not None, relative(ENGINE_JS), "dividend exponent must be (t - 1)")
        group.check("**" in expression or re.search(r"\bMath\s*\.\s*pow\s*\(", expression) is not None, relative(ENGINE_JS), "dividend accumulation must use (1 + g)^(t-1)")
    if group.check(total is not None, relative(ENGINE_JS), "missing totalValueMultiple assignment"):
        compact = re.sub(r"\s+", "", total)
        group.check(compact in ("priceRatio+cumDivRatio", "cumDivRatio+priceRatio"), relative(ENGINE_JS), "totalValueMultiple must be priceRatio + cumDivRatio")
    if group.check(cagr is not None, relative(ENGINE_JS), "missing totalReturnCagrPct assignment"):
        compact = re.sub(r"\s+", "", cagr)
        group.check("totalValueMultiple" in cagr, relative(ENGINE_JS), "CAGR must use totalValueMultiple")
        group.check(re.search(r"1(?:\.0)?/(?:years|T)\b", compact) is not None, relative(ENGINE_JS), "CAGR exponent must be 1 / years")
        group.check("-1" in compact and ("*100" in compact or "100*" in compact), relative(ENGINE_JS), "CAGR must be (multiple^(1/T) - 1) * 100")
        group.check("**" in cagr or re.search(r"\bMath\s*\.\s*pow\s*\(", cagr) is not None, relative(ENGINE_JS), "CAGR must use exponentiation")
    for output_name in ("shareRatio", "profitRatio", "epsRatio", "priceRatio", "cumDivRatio", "totalValueMultiple", "totalReturnCagrPct"):
        group.check(re.search(rf"\b{output_name}\b", code) is not None, relative(ENGINE_JS), f"missing output/intermediate {output_name}")
    shrink_guards = [
        match.group(0)
        for match in re.finditer(r".{0,100}(?:shrink|Shrink).{0,100}", code, re.DOTALL)
        if "0.5" in match.group(0) or ".5" in match.group(0)
    ]
    group.check(bool(shrink_guards) and "throw" in code, relative(ENGINE_JS), "must statically guard shrink < 0.5 and throw on invalid input")

    # Expected constants are fixed test oracles, not values read from the JS file.
    vectors = (
        ((5, 0.10, 0.02, 0.03, 20.0, 25.0), (0.9039207968, 1.6105100000000006, 1.7816937122161816, 2.227117140270227, 0.183153, 2.4102701402702267, 19.237577509242463)),
        ((10, 0.08, 0.01, 0.02, 18.0, 18.0), (0.9043820750088044, 2.158924997272788, 2.3871824275727387, 2.3871824275727387, 0.28973124931819677, 2.6769136768909356, 10.347738407207974)),
        ((7, 0.0, 0.0, 0.0, 15.0, 12.0), (1.0, 1.0, 1.0, 0.8, 0.0, 0.8, -3.1374914073002635)),
        ((6, -0.05, -0.03, 0.04, 22.0, 16.0), (1.1940522965290001, 0.7350918906249998, 0.6156278856142601, 0.4477293713558255, 0.21192648749999998, 0.6596558588558254, -6.6990131469771725)),
    )
    output_names = ("shareRatio", "profitRatio", "epsRatio", "priceRatio", "cumDivRatio", "totalValueMultiple", "totalReturnCagrPct")
    for index, (arguments, expected_values) in enumerate(vectors, start=1):
        try:
            actual = reference_compounder(*arguments)
        except (ValueError, OverflowError) as exc:
            group.fail("Python reference vectors", f"vector {index} failed independently: {exc}")
            continue
        for name, expected in zip(output_names, expected_values, strict=True):
            group.check(
                math.isclose(actual[name], expected, rel_tol=1e-12, abs_tol=1e-11),
                f"Python reference vector {index}.{name}",
                f"actual={actual[name]!r}, fixed expected={expected!r}",
            )

    group.note("4 Python vectors (including dilution) checked against fixed oracles; JS export/formulas checked statically only (JavaScript not executed)")


class VaultHtmlParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.i18n_keys: list[tuple[str, int]] = []
        self.assets: list[tuple[str, int]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        line, _ = self.getpos()
        key = attributes.get("data-i18n")
        if key is not None:
            self.i18n_keys.append((key, line))
        if tag == "script" and attributes.get("src"):
            self.assets.append((attributes["src"] or "", line))
        if tag == "link" and attributes.get("href"):
            self.assets.append((attributes["href"] or "", line))
        if tag in ("img", "source") and attributes.get("src"):
            self.assets.append((attributes["src"] or "", line))


def _flatten_locale(
    value: Any,
    language: str,
    group: Group,
    prefix: str = "",
) -> dict[str, str]:
    result: dict[str, str] = {}
    if not isinstance(value, dict) or not value:
        group.fail(f"{relative(LOCALES)}.{language}{prefix}", "locale branch must be a non-empty object")
        return result
    for key, item in value.items():
        path = f"{prefix}.{key}" if prefix else key
        if isinstance(item, dict):
            result.update(_flatten_locale(item, language, group, path))
        elif not isinstance(item, str) or not item.strip():
            group.fail(f"{relative(LOCALES)}.{language}.{path}", "every locale leaf must be a non-empty string")
        else:
            result[path] = item
    return result


def check_locales_html_and_codes(group: Group) -> None:
    """Group 8: locale symmetry, HTML keys/assets/hashes and forbidden codes."""
    flattened: dict[str, dict[str, str]] = {}
    try:
        locales = load_json_strict(LOCALES)
        if not isinstance(locales, dict):
            group.fail(relative(LOCALES), "top level must be an object")
        else:
            for language in ("zh", "en"):
                if language not in locales:
                    group.fail(relative(LOCALES), f"missing top-level {language} object")
                else:
                    flattened[language] = _flatten_locale(locales[language], language, group)
            if len(flattened) == 2:
                zh_keys = set(flattened["zh"])
                en_keys = set(flattened["en"])
                group.check(zh_keys == en_keys, relative(LOCALES), f"zh/en key mismatch; zh_only={sorted(zh_keys-en_keys)}, en_only={sorted(en_keys-zh_keys)}")
                group.check(bool(zh_keys), relative(LOCALES), "locale dictionaries must not be empty")
                group.note(f"zh/en symmetric leaf keys={len(zh_keys & en_keys)}")
    except (OSError, UnicodeError, ValueError) as exc:
        group.fail(relative(LOCALES), f"strict locale JSON load failed: {exc}")

    html_text = ""
    page_text = ""
    try:
        html_text = INDEX_HTML.read_text(encoding="utf-8-sig")
        parser = VaultHtmlParser()
        parser.feed(html_text)
        parser.close()
        for key, line in parser.i18n_keys:
            group.check(bool(key.strip()), f"{relative(INDEX_HTML)}:{line}", "empty data-i18n key")
            for language in ("zh", "en"):
                if language in flattened:
                    group.check(key in flattened[language], f"{relative(INDEX_HTML)}:{line}", f"data-i18n key {key!r} missing from locales.{language}")
        for url, line in parser.assets:
            parsed = urlsplit(url)
            if parsed.scheme or parsed.netloc or not parsed.path or url.startswith(("data:", "mailto:", "tel:")):
                continue
            local_path = unquote(parsed.path)
            candidate = ROOT / local_path.lstrip("/") if local_path.startswith("/") else INDEX_HTML.parent / local_path
            try:
                resolved = candidate.resolve()
                resolved.relative_to(ROOT)
            except (OSError, ValueError):
                group.fail(f"{relative(INDEX_HTML)}:{line}", f"static asset escapes repository: {url}")
                continue
            group.check(resolved.is_file(), f"{relative(INDEX_HTML)}:{line}", f"missing static asset {url} -> {relative(resolved)}")
        group.note(f"HTML data-i18n attributes={len(parser.i18n_keys)}, local/remote asset references inspected={len(parser.assets)}")
    except (OSError, UnicodeError) as exc:
        group.fail(relative(INDEX_HTML), f"HTML read/parse failed: {exc}")

    try:
        page_text = PAGE_JS.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError) as exc:
        group.fail(relative(PAGE_JS), f"page controller read failed: {exc}")
    # Resolve ES-module imports against the importing file, not the HTML page.
    # This catches a subtle deployment break such as vault/js/../assets when the
    # shared controller actually lives at the repository-level assets directory.
    module_imports = 0
    for module_path in (PAGE_JS, ENGINE_JS, ROOT / "assets" / "js" / "ui" / "i18n.js"):
        try:
            module_text = module_path.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeError) as exc:
            group.fail(relative(module_path), f"ES-module read failed: {exc}")
            continue
        for match in re.finditer(r"(?:\bfrom\s*|\bimport\s*)[\"']([^\"']+)[\"']", module_text):
            specifier = match.group(1)
            parsed = urlsplit(specifier)
            if parsed.scheme or parsed.netloc or not parsed.path.startswith("."):
                continue
            module_imports += 1
            candidate = module_path.parent / unquote(parsed.path)
            try:
                resolved = candidate.resolve()
                resolved.relative_to(ROOT)
            except (OSError, ValueError):
                group.fail(relative(module_path), f"ES-module import escapes repository: {specifier}")
                continue
            group.check(resolved.is_file(), relative(module_path), f"missing ES-module import {specifier} -> {relative(resolved)}")
    group.note(f"local ES-module imports resolved={module_imports}")

    combined = html_text + "\n" + page_text
    for hash_name in ("#profit", "#capital", "#sandbox"):
        group.check(hash_name in combined, f"{relative(INDEX_HTML)} / {relative(PAGE_JS)}", f"missing URL hash route {hash_name}")
    group.check("./data/index.json" in page_text, relative(PAGE_JS), "v2 vault-page.js must fetch ./data/index.json on boot")
    group.check("./data/vault_clean_v2.csv" in combined, f"{relative(INDEX_HTML)} / {relative(PAGE_JS)}", "v2 vault must wire ./data/vault_clean_v2.csv")

    forbidden = re.compile(r"\bcool\s*0[1-4]\b|Cool\s+Stuff|\u5927\u767d\u8bdd|\u4eba\u8bdd|\u515c\u91cc", re.IGNORECASE)
    text_suffixes = {".html", ".json", ".js", ".sql", ".css", ".py", ".csv", ".md", ".txt"}
    scanned = 0
    if not VAULT.is_dir():
        group.fail(relative(VAULT), "vault directory is missing")
    else:
        for path in sorted(VAULT.rglob("*")):
            if not path.is_file() or "raw_cache" in path.parts or path.suffix.lower() not in text_suffixes:
                continue
            try:
                text = path.read_text(encoding="utf-8-sig")
            except (OSError, UnicodeError) as exc:
                group.fail(relative(path), f"text file cannot be scanned for internal codenames: {exc}")
                continue
            scanned += 1
            for line_number, line in enumerate(text.splitlines(), start=1):
                match = forbidden.search(line)
                if match:
                    group.fail(f"{relative(path)}:{line_number}", f"forbidden internal codename {match.group(0)!r}")
        group.note(f"vault text files scanned for internal codenames={scanned}")


CHECKS: tuple[tuple[str, Callable[[Group], None]], ...] = (
    ("1. 标的池规模、双市场与连续年度", check_universe_and_coverage),
    ("2. 严格 JSON、有限数值与财务量级", check_numeric_quality),
    ("3. 金融机构与实体企业分轨 NULL", check_financial_regimes),
    ("4. 七大旗舰只读原币营收对拍", check_flagships),
    ("5. SQLite 内存样本重放与三视图查询", check_sqlite_replay),
    ("6. CSV 年度记录与完整宽表表头", check_csv_export),
    ("7. 复利引擎静态结构与 Python 独立向量", check_compounder_engine),
    ("8. 双语字典、HTML 键、Hash/资源与代号扫描", check_locales_html_and_codes),
)


def main() -> int:
    if sys.version_info < (3, 12):
        print(f"FAIL: Python 3.12+ is required; running {sys.version.split()[0]}", file=sys.stderr)
        return 2

    results: list[Group] = []
    print(f"Vault acceptance validation | root={ROOT}")
    print("JavaScript is not executed; all database replay is in-memory and all source reads are read-only.")
    for title, check_function in CHECKS:
        group = Group(title)
        try:
            check_function(group)
        except Exception as exc:  # Keep all eight groups independent on unexpected input shapes.
            group.fail(title, f"unexpected validator exception: {type(exc).__name__}: {exc}")
        results.append(group)
        if group.failures:
            print(f"[FAIL] {title} — {len(group.failures)} failure(s)")
        else:
            suffix = f" | {'; '.join(group.notes)}" if group.notes else ""
            print(f"[PASS] {title}{suffix}")

    failed = [group for group in results if group.failures]
    if failed:
        print("\n================ AGGREGATED FAILURES ================", file=sys.stderr)
        for group in failed:
            print(f"\n[{group.title}]", file=sys.stderr)
            for failure in group.failures:
                print(f"  - {failure}", file=sys.stderr)
        total = sum(len(group.failures) for group in failed)
        print(f"\nFAIL: {len(failed)}/{len(results)} groups failed; {total} path-specific failure(s).", file=sys.stderr)
        return 1

    print("\nPASS: all 8 independent vault acceptance groups passed.")
    print("PASS: strict JSON, annual coverage, FIG nulls, flagship parity, SQLite replay, CSV, compounding references, locales/HTML/codenames.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
