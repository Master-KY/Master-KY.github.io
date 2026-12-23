"""MTR FY2023-FY2025 independent CPA, bilingual-schema, FCFF and SOTP validation.

Standard library only. Financial ratios, forensic traffic lights, management score,
FCFF and SOTP are recomputed from source arrays instead of trusting stored results.
Run normally to validate the delivered files, or use unittest discovery for the
embedded formula tests; normal validation never creates or edits any other file.
"""
import json
import math
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA_PATH = ROOT / "data" / "companies" / "0066.HK.json"
REPORT_PATH = ROOT / "research" / "raw-notes" / "mtr_rail_property_and_audit_report.md"
YEARS = ["FY2023", "FY2024", "FY2025"]
MONEY_TOL = 2.0
PCT_TOL = 0.051
PER_SHARE_TOL = 0.0051
VALUATION_MONEY_TOL = 0.051

errors = []
checks = 0
bilingual_objects = 0
numeric_arrays = 0


def reject_constant(value):
    raise ValueError("Non-finite JSON constant: %s" % value)


def check(condition, message):
    global checks
    checks += 1
    if not condition:
        errors.append(message)


def exact(actual, expected, label):
    check(actual == expected, "%s: expected %r, got %r" % (label, expected, actual))


def finite(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def number(value):
    return float(value) if finite(value) else float("nan")


def close(actual, expected, label, tolerance=0.011):
    valid = finite(actual) and finite(expected) and math.isclose(
        actual, expected, rel_tol=0.0, abs_tol=tolerance
    )
    check(valid, "%s: expected %r, got %r, tolerance %s" % (label, expected, actual, tolerance))


def bilingual(value, path):
    check(isinstance(value, dict), "%s: must be a bilingual object" % path)
    if not isinstance(value, dict):
        return
    exact(set(value), {"zh", "en"}, "%s language keys" % path)
    for lang in ("zh", "en"):
        text = value.get(lang)
        check(isinstance(text, str) and bool(text.strip()), "%s.%s: must be non-empty text" % (path, lang))
    if isinstance(value.get("en"), str):
        check(not re.search(r"[\u3400-\u9fff]", value["en"]), "%s.en: contains untranslated Chinese" % path)


def walk_bilingual(value, path="$"):
    global bilingual_objects
    if isinstance(value, dict):
        check("tc" not in value, "%s: tc key is forbidden" % path)
        if "zh" in value or "en" in value:
            bilingual_objects += 1
            bilingual(value, path)
        for key, child in value.items():
            walk_bilingual(child, "%s.%s" % (path, key))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            walk_bilingual(child, "%s[%d]" % (path, index))


def numeric_series(series, path):
    global numeric_arrays
    numeric_arrays += 1
    check(isinstance(series, list), "%s: must be an array" % path)
    if not isinstance(series, list):
        return False
    exact(len(series), 3, "%s length" % path)
    valid = True
    for index, value in enumerate(series):
        item_valid = finite(value)
        valid = valid and item_valid
        check(item_valid, "%s[%d]: invalid finite number %r" % (path, index, value))
    return valid and len(series) == 3


def value_at(section, key, index):
    if not isinstance(section, dict):
        return float("nan")
    series = section.get(key)
    if not isinstance(series, list) or index >= len(series):
        return float("nan")
    return number(series[index])


def safe_div(numerator, denominator):
    if not finite(numerator) or not finite(denominator) or denominator == 0:
        return float("nan")
    return numerator / denominator


def average(first, second):
    return (first + second) / 2


def status_for(value, direction, thresholds):
    if not finite(value) or not isinstance(direction, str) or direction not in {"higher", "lower"}:
        return "invalid"
    green = thresholds.get("green")
    yellow = thresholds.get("yellow")
    if not finite(green) or not finite(yellow):
        return "invalid"
    if direction == "lower":
        if value <= green:
            return "green"
        if value <= yellow:
            return "yellow"
        return "red"
    if value >= green:
        return "green"
    if value >= yellow:
        return "yellow"
    return "red"


def normalized_key(key):
    return re.sub(r"[^a-z0-9]", "", str(key).lower())


def has_number(text, value, digits=1):
    if not isinstance(text, str) or not finite(value):
        return False
    normalized = text.replace("\u2212", "-").replace("\u2013", "-")
    normalized = re.sub(r"(?:HK\$|RMB|US\$)\s*", "", normalized, flags=re.I)
    rendered = ("%.*f" % (digits, value))
    plain = rendered
    grouped = format(value, ",.%df" % digits)
    candidates = {plain, grouped}
    candidates.update(candidate.replace("-", "\u2212") for candidate in tuple(candidates))
    return any(candidate in text or candidate in normalized for candidate in candidates)


def check_executive_first_sentence(text_obj, path):
    if not isinstance(text_obj, dict):
        check(False, "%s: missing bilingual executive commentary" % path)
        return
    zh = text_obj.get("zh")
    en = text_obj.get("en")
    if isinstance(zh, str):
        first = re.split(r"[。！？!?]", zh.strip(), maxsplit=1)[0]
        length = len(re.sub(r"\s+", "", first))
        check(22 <= length <= 45, "%s.zh first sentence has %d characters; expected 22-45" % (path, length))
    if isinstance(en, str):
        first = re.split(r"(?<=[.!?])\s+", en.strip(), maxsplit=1)[0]
        words = re.findall(r"\b[A-Za-z0-9]+(?:[-'’][A-Za-z0-9]+)*\b", first)
        check(15 <= len(words) <= 28, "%s.en first sentence has %d words; expected 15-28" % (path, len(words)))


def check_page_source(source, path):
    bilingual(source, path)
    if not isinstance(source, dict):
        return
    en = source.get("en")
    zh = source.get("zh")
    if isinstance(en, str):
        check(
            bool(re.search(r"(?:\bprinted\s+(?:pages?\s*)?)?\bpp?\.?\s*\d|\bprinted\s+pages?\b", en, re.I)),
            "%s.en: missing official printed-page locator" % path,
        )
    if isinstance(zh, str):
        check(
            bool(re.search(r"(?:印刷|第\s*\d+\s*页|\bpp?\.?\s*\d)", zh, re.I)),
            "%s.zh: missing official printed-page locator" % path,
        )


def validate_source_series(sources, path):
    check(isinstance(sources, list), "%s: field source must be a three-year array" % path)
    if not isinstance(sources, list):
        return
    exact(len(sources), 3, "%s source length" % path)
    for index, source in enumerate(sources):
        check_page_source(source, "%s[%d]" % (path, index))


def nested_get(root, keys):
    current = root
    for key in keys:
        if not isinstance(current, dict) or key not in current:
            return None
        current = current[key]
    return current


def walk_detail_series(node, source_root, path=(), source_path=()):
    """Validate every numeric annual series and its mirrored printed-page sources."""
    if isinstance(node, dict):
        for key, child in node.items():
            walk_detail_series(child, source_root, path + (key,), source_path + (key,))
    elif isinstance(node, list):
        is_numeric_candidate = len(node) == 3 and all(finite(item) or item is None for item in node)
        if is_numeric_candidate:
            joined = ".".join(path)
            numeric_series(node, joined)
            sources = nested_get(source_root, source_path)
            validate_source_series(sources, "fieldSources." + ".".join(source_path))
        else:
            for index, child in enumerate(node):
                walk_detail_series(child, source_root, path + (str(index),), source_path + (str(index),))


def pick_series(mapping, aliases, label, required=True):
    if not isinstance(mapping, dict):
        if required:
            check(False, "%s: parent object is missing" % label)
        return [float("nan")] * 3, None
    normalized_aliases = {normalized_key(alias) for alias in aliases}
    matches = [key for key in mapping if normalized_key(key) in normalized_aliases]
    if not matches:
        if required:
            check(False, "%s: missing source series; accepted keys %s" % (label, sorted(aliases)))
        return [float("nan")] * 3, None
    key = matches[0]
    exact(len(matches), 1, "%s alias uniqueness" % label)
    series = mapping[key]
    numeric_series(series, "%s (%s)" % (label, key))
    return series if isinstance(series, list) and len(series) == 3 else [float("nan")] * 3, key


def bind_series(actual, expected, label, tolerance=MONEY_TOL):
    for index in range(3):
        actual_value = number(actual[index]) if isinstance(actual, list) and index < len(actual) else float("nan")
        expected_value = number(expected[index]) if isinstance(expected, list) and index < len(expected) else float("nan")
        close(actual_value, expected_value, "%s[%d]" % (label, index), tolerance)


def find_series_recursive(node, aliases, path=()):
    if not isinstance(node, dict):
        return []
    wanted = {normalized_key(alias) for alias in aliases}
    found = []
    for key, value in node.items():
        if normalized_key(key) in wanted and isinstance(value, list):
            found.append((".".join(path + (key,)), value))
        if isinstance(value, dict):
            found.extend(find_series_recursive(value, aliases, path + (key,)))
    return found


def bind_bridge_series(bridge, aliases, expected, label):
    matches = find_series_recursive(bridge, aliases)
    check(len(matches) == 1, "%s: expected one bridge series, found %s" % (label, [path for path, _ in matches]))
    if len(matches) == 1:
        numeric_series(matches[0][1], matches[0][0])
        bind_series(matches[0][1], expected, matches[0][0])


def compute_dcf(assumptions, base_revenue, base_margin, net_cash, shares, fx_rate):
    """Mirror dcf.js: linear EBIT transition and year-end explicit/terminal discounting."""
    years_value = assumptions.get("projectionYears") if isinstance(assumptions, dict) else 5
    years = years_value if isinstance(years_value, int) and not isinstance(years_value, bool) and years_value > 0 else 5
    growth = number(assumptions.get("revenueCagr5YrBasePct")) / 100
    target_margin = number(assumptions.get("ebitMarginTargetPct"))
    tax_rate = number(assumptions.get("effectiveTaxRatePct")) / 100
    capex_rate = number(assumptions.get("capexPctOfRevenue")) / 100
    da_rate = number(assumptions.get("daPctOfRevenue")) / 100
    nwc_rate = number(assumptions.get("nwcChangePctOfRevenueDelta")) / 100
    wacc = number(assumptions.get("waccBasePct")) / 100
    terminal_growth = number(assumptions.get("terminalGrowthPct")) / 100
    base_revenue = number(base_revenue)
    base_margin = number(base_margin)
    net_cash = number(net_cash)
    shares = number(shares)
    fx_rate = number(fx_rate)
    previous_revenue = base_revenue
    explicit_pv = 0.0
    rows = []
    for year in range(1, years + 1):
        revenue = base_revenue * (1 + growth) ** year
        revenue_delta = revenue - previous_revenue
        margin = base_margin + (target_margin - base_margin) * year / years
        ebit = revenue * margin / 100
        tax = ebit * tax_rate
        nopat = ebit - tax
        da = revenue * da_rate
        capex = revenue * capex_rate
        nwc_change = revenue_delta * nwc_rate
        fcff = nopat + da - capex - nwc_change
        discount_factor = 1 / (1 + wacc) ** year
        pv_fcff = fcff * discount_factor
        rows.append({
            "year": year,
            "revenue": revenue,
            "revenueDelta": revenue_delta,
            "ebitMarginPct": margin,
            "ebit": ebit,
            "tax": tax,
            "nopat": nopat,
            "da": da,
            "capex": capex,
            "nwcChange": nwc_change,
            "fcff": fcff,
            "discountFactor": discount_factor,
            "pvFcff": pv_fcff,
        })
        explicit_pv += pv_fcff
        previous_revenue = revenue
    spread = wacc - terminal_growth
    if finite(spread) and spread != 0:
        terminal_value = rows[-1]["fcff"] * (1 + terminal_growth) / spread
    else:
        terminal_value = float("nan")
    pv_terminal = terminal_value * rows[-1]["discountFactor"]
    enterprise_value = explicit_pv + pv_terminal
    equity_value = enterprise_value + net_cash
    per_share = safe_div(equity_value, shares) * fx_rate
    return {
        "yearlyProjection": rows,
        "explicitPeriodPv": explicit_pv,
        "terminalValue": terminal_value,
        "pvTerminalValue": pv_terminal,
        "enterpriseValue": enterprise_value,
        "netCash": net_cash,
        "equityValue": equity_value,
        "perShareHkd": per_share,
    }


def validate_dcf_yearly_rows(stored_rows, expected_rows):
    if stored_rows is None:
        return
    check(isinstance(stored_rows, list), "baseCaseValuation.yearlyProjection must be an array when supplied")
    if not isinstance(stored_rows, list):
        return
    exact(len(stored_rows), len(expected_rows), "DCF yearly projection length")
    fields = ("revenue", "ebit", "nopat", "da", "capex", "nwcChange", "fcff", "discountFactor", "pvFcff")
    for index, expected in enumerate(expected_rows):
        if index >= len(stored_rows) or not isinstance(stored_rows[index], dict):
            check(False, "DCF yearlyProjection[%d] is missing" % index)
            continue
        actual = stored_rows[index]
        exact(actual.get("year"), expected["year"], "DCF projection year %d" % (index + 1))
        for field in fields:
            tolerance = 1e-10 if field == "discountFactor" else 0.001
            close(actual.get(field), expected[field], "DCF year %d %s" % (index + 1, field), tolerance)


def validate_rationale(rationale, dcf_result, sotp, reference_price):
    money_items = (
        ("explicit-period PV", dcf_result["explicitPeriodPv"]),
        ("terminal value", dcf_result["terminalValue"]),
        ("terminal PV", dcf_result["pvTerminalValue"]),
        ("enterprise value", dcf_result["enterpriseValue"]),
        ("net cash", dcf_result["netCash"]),
        ("equity value", dcf_result["equityValue"]),
        ("standard net debt", sotp["standardNetDebtHkdMillion"]),
        ("property pipeline PV", sotp["propertyDevelopmentPipelinePvHkdMillion"]),
        ("perpetual deduction", sotp["perpetualSecuritiesDeductionHkdMillion"]),
        ("service-concession deduction", sotp["serviceConcessionLiabilityDeductionHkdMillion"]),
        ("peak CapEx drag", sotp["peakGrowthCapexDragPvHkdMillion"]),
        ("SOTP equity", sotp["sotpImpliedEquityHkdMillion"]),
    )
    per_share_items = (
        ("core DCF per share", dcf_result["perShareHkd"]),
        ("SOTP per share", sotp["sotpImpliedPerShareHkd"]),
        ("ordinary BVPS", sotp["ordinaryBookValuePerShareHkd"]),
        ("investment properties per share", sotp["investmentPropertiesPerShareHkd"]),
        ("reference share price", reference_price),
    )
    for lang in ("zh", "en"):
        text = rationale.get(lang) if isinstance(rationale, dict) else None
        for label, value in money_items:
            check(has_number(text, value, 1), "rationale.%s missing or stale %s" % (lang, label))
        for label, value in per_share_items:
            check(has_number(text, value, 2), "rationale.%s missing or stale %s" % (lang, label))


def main():
    global errors, checks, bilingual_objects, numeric_arrays
    errors = []
    checks = 0
    bilingual_objects = 0
    numeric_arrays = 0
    status_counts = {"green": 0, "yellow": 0, "red": 0, "invalid": 0}
    matured_scores = []
    excluded_promises = 0
    dcf_result = {key: float("nan") for key in (
        "explicitPeriodPv", "terminalValue", "pvTerminalValue", "enterpriseValue",
        "netCash", "equityValue", "perShareHkd",
    )}
    sotp = {}
    bridge_latest = {key: float("nan") for key in ("standard", "official", "perpetual", "cpa")}

    if not DATA_PATH.is_file():
        print("FAIL: MTR data file not found: %s" % DATA_PATH)
        print("Expected the main agent to create this file before running full validation.")
        raise SystemExit(1)
    try:
        raw = DATA_PATH.read_text(encoding="utf-8")
        data = json.loads(raw, parse_constant=reject_constant)
    except (OSError, ValueError) as exc:
        print("FAIL: cannot load %s: %s" % (DATA_PATH, exc))
        raise SystemExit(1)
    if not isinstance(data, dict):
        print("FAIL: MTR JSON root must be an object")
        raise SystemExit(1)

    required_top = {
        "meta", "historicalFinancials", "underlyingProfitReconciliation", "railPlusPropertyDetails",
        "capexAndDebtBridge", "forensicChecks", "behavioralMoat", "dcfAssumptionsBase",
        "managementCredibility", "fieldSources", "calculationBaselines", "citations", "evidenceSources",
    }
    check(required_top <= set(data), "Missing top-level sections: %s" % sorted(required_top - set(data)))
    for forbidden in ("TBD", "TODO", "FIXME", "大白话", "人话", "兜里", "脑洞", "Cool Stuff", "绝绝子", "躺赢", "血赚", "炸裂"):
        check(forbidden.lower() not in raw.lower(), "Raw JSON contains forbidden placeholder or slang %s" % forbidden)
    for tracking in ("utm_", "fbclid", "gclid"):
        check(tracking not in raw.lower(), "Raw JSON contains tracking marker %s" % tracking)
    walk_bilingual(data)
    check(bilingual_objects >= 500, "Expected extensive bilingual coverage, got %d objects" % bilingual_objects)

    meta = data.get("meta") if isinstance(data.get("meta"), dict) else {}
    hf = data.get("historicalFinancials") if isinstance(data.get("historicalFinancials"), dict) else {}
    income = hf.get("incomeStatement") if isinstance(hf.get("incomeStatement"), dict) else {}
    balance = hf.get("balanceSheet") if isinstance(hf.get("balanceSheet"), dict) else {}
    cashflow = hf.get("cashFlow") if isinstance(hf.get("cashFlow"), dict) else {}
    kpis = hf.get("operationalKPIs") if isinstance(hf.get("operationalKPIs"), dict) else {}
    labels = hf.get("customFieldLabels") if isinstance(hf.get("customFieldLabels"), dict) else {}
    field_sources = data.get("fieldSources") if isinstance(data.get("fieldSources"), dict) else {}
    rail_details = data.get("railPlusPropertyDetails") if isinstance(data.get("railPlusPropertyDetails"), dict) else {}

    required_meta = {
        "schemaVersion", "ticker", "name", "sector", "tagline", "gallerySummary", "moatSection",
        "accountingStandard", "reportingCurrency", "tradingCurrency", "fxRateRmbToHkd", "unit",
        "unitLabel", "fiscalYears", "overviewKpis", "latestMarketSnapshot", "auditTrail",
    }
    check(required_meta <= set(meta), "Missing meta fields: %s" % sorted(required_meta - set(meta)))
    exact(meta.get("schemaVersion"), "2.0", "schemaVersion")
    exact(meta.get("ticker"), "0066.HK", "ticker")
    exact(meta.get("accountingStandard"), "HKFRS", "accounting standard")
    exact(meta.get("reportingCurrency"), "HKD", "reporting currency")
    exact(meta.get("tradingCurrency"), "HKD", "trading currency")
    exact(meta.get("unit"), "HKD_Million", "unit")
    exact(meta.get("fiscalYears"), YEARS, "fiscal years")
    close(meta.get("fxRateRmbToHkd"), 1.0, "FX compatibility multiplier", 1e-12)
    moat_section = meta.get("moatSection") if isinstance(meta.get("moatSection"), dict) else {}
    exact(set(moat_section), {"nav", "title", "note"}, "meta.moatSection field set")

    snapshot = meta.get("latestMarketSnapshot") if isinstance(meta.get("latestMarketSnapshot"), dict) else {}
    check({"dilutedSharesMillion", "referenceSharePriceHkd", "source"} <= set(snapshot), "Incomplete latestMarketSnapshot")
    snapshot_shares = number(snapshot.get("dilutedSharesMillion"))
    reference_price = number(snapshot.get("referenceSharePriceHkd"))
    check(snapshot_shares > 0, "Snapshot diluted shares must be positive")
    check(reference_price > 0, "Reference share price must be positive")
    close(snapshot_shares, value_at(kpis, "periodEndSharesMillion", 2), "Snapshot shares versus FY2025 period-end shares", 0.011)

    audit_trail = meta.get("auditTrail") if isinstance(meta.get("auditTrail"), dict) else {}
    exact(audit_trail.get("reportPath"), "../research/raw-notes/mtr_rail_property_and_audit_report.md", "audit report path")
    exact(audit_trail.get("jsonPath"), "../data/companies/0066.HK.json", "audit JSON path")
    exact(audit_trail.get("validatorPath"), "../research/scripts/validate_mtr.py", "audit validator path")
    check(REPORT_PATH.is_file(), "Audit report does not exist: %s" % REPORT_PATH)

    cards = meta.get("overviewKpis")
    check(isinstance(cards, list), "overviewKpis must be an array")
    exact(len(cards) if isinstance(cards, list) else None, 4, "overview KPI count")
    if isinstance(cards, list):
        for index, card in enumerate(cards):
            check(isinstance(card, dict), "overviewKpis[%d] must be an object" % index)
            if not isinstance(card, dict):
                continue
            check({"displayValue", "label", "note", "source"} <= set(card), "overviewKpis[%d] incomplete" % index)
            display = card.get("displayValue")
            check(isinstance(display, str) and bool(display), "overviewKpis[%d].displayValue must be a non-empty string" % index)
            check(isinstance(display, str) and len(display) <= 12, "overviewKpis[%d].displayValue exceeds 12 characters" % index)

    summary = meta.get("gallerySummary") if isinstance(meta.get("gallerySummary"), dict) else {}
    hero = summary.get("heroMetric")
    check(isinstance(hero, str) and len(hero) <= 8, "gallery heroMetric must be a string of at most 8 characters")
    for key, lang, limit in (
        ("heroMetricLabel", "zh", 10), ("heroMetricLabel", "en", 24),
        ("shortHook", "zh", 28), ("shortHook", "en", 68),
        ("specimenMetric", "zh", 12), ("specimenMetric", "en", 24),
        ("specimenSub", "zh", 22), ("specimenSub", "en", 52),
    ):
        item = summary.get(key)
        text = item.get(lang) if isinstance(item, dict) else None
        check(isinstance(text, str) and len(text) <= limit, "gallery %s.%s exceeds %d characters or is missing" % (key, lang, limit))

    common_income = {
        "revenueTotal", "revenueHkTransport", "revenueHkStationCommercial", "revenueHkPropertyRental",
        "revenueMainlandAndIntl", "operatingExpensesBeforeDaAndVap", "ebitdaRecurrent",
        "depreciationAndAmortisation", "variableAnnualPayment_KCRC", "operatingProfitEBIT",
        "operatingMarginPct", "ebitHkTransport", "ebitHkStationCommercial", "ebitHkPropertyRental",
        "ebitMainlandAndIntlAndOther", "propertyDevelopmentProfitPreTax", "propertyDevelopmentProfitPostTax",
        "investmentPropertyFairValueGainLoss", "interestAndFinanceChargesNet", "shareOfProfitAssociatesJVs",
        "profitBeforeTax", "incomeTaxExpense", "netProfitConsolidated", "profitAttributableToPerpetualHolders",
        "nonControllingInterestsProfit", "netProfitIFRS", "recurrentBusinessProfit", "underlyingBusinessProfit",
    }
    combined = "revenueOtherAndMainlandPropDev" in income
    split = {"revenueOtherBusinesses", "revenueMainlandPropDev"} <= set(income)
    check(combined != split, "Income revenue fields must use either combined other/property revenue or both split fields, exclusively")
    revenue_fields = {"revenueOtherAndMainlandPropDev"} if combined else {"revenueOtherBusinesses", "revenueMainlandPropDev"}
    required_income = common_income | revenue_fields
    required_balance = {
        "cashAndEquivalents", "termDepositsAndShortTermInvestments", "cashBankBalancesAndDepositsTotal",
        "investmentProperties", "propertyPlantAndEquipmentNet", "railwayConstructionInProgress",
        "serviceConcessionAssets", "interestsInAssociatesAndJVs", "totalAssets", "bankBorrowingsTotal",
        "leaseLiabilitiesTotal_IFRS16", "obligationsUnderServiceConcession", "deferredTaxLiabilities",
        "totalLiabilities", "ordinaryShareholdersEquity", "perpetualCapitalSecurities",
        "nonControllingInterestsEquity", "totalEquity",
    }
    required_cashflow = {
        "operatingCashFlow_IFRS", "capexHkRailwayMaintenance", "capexHkRailwayExpansion",
        "capexMainlandAndOverseas", "capexInvestmentProperties", "capexTotal", "traditionalFreeCashFlow",
        "propertyDevelopmentCashReceipts", "dividendsPaidOrdinary", "perpetualDistributionsPaid",
        "perpetualSecuritiesProceedsNet", "netDebtIssuance",
    }
    required_kpis = {
        "hkTotalPatronageMillion", "hkTrainPunctualityPct", "hsrPatronageMillion", "hkMallOccupancyPct",
        "propertyDevShareOfUnderlyingPct", "netDebtOfficialHkdMillion", "netDebtToEquityOfficialPct",
        "adjustedNetDebtInclPerpetualsHkdMillion", "adjustedNetDebtToOrdinaryEquityPct",
        "periodEndSharesMillion", "dilutedSharesMillion", "epsReportedHkd", "epsUnderlyingHkd",
        "dpsOrdinaryHkd", "ordinaryBookValuePerShareHkd", "roeOrdinaryUnderlyingPct",
    }
    sections = [
        ("incomeStatement", income, required_income),
        ("balanceSheet", balance, required_balance),
        ("cashFlow", cashflow, required_cashflow),
        ("operationalKPIs", kpis, required_kpis),
    ]
    statement_order = hf.get("statementOrder") if isinstance(hf.get("statementOrder"), dict) else {}
    for section_name, section, required in sections:
        exact(set(section), required, "%s field set" % section_name)
        sources_for_section = field_sources.get(section_name) if isinstance(field_sources.get(section_name), dict) else {}
        exact(set(sources_for_section), set(section), "fieldSources.%s field set" % section_name)
        order = statement_order.get(section_name)
        check(isinstance(order, list), "statementOrder.%s must be an array" % section_name)
        if isinstance(order, list):
            exact(set(order), set(section), "statementOrder.%s coverage" % section_name)
            exact(len(order), len(section), "statementOrder.%s uniqueness" % section_name)
        for key in required:
            numeric_series(section.get(key), "%s.%s" % (section_name, key))
            check(key in labels, "Missing customFieldLabels.%s" % key)
            validate_source_series(sources_for_section.get(key), "fieldSources.%s.%s" % (section_name, key))

    tab_labels = hf.get("tabLabels") if isinstance(hf.get("tabLabels"), dict) else {}
    exact(set(tab_labels), {"incomeStatement", "balanceSheet", "cashFlow", "operationalKPIs"}, "tab label sections")
    for key, value in labels.items():
        bilingual(value, "customFieldLabels.%s" % key)
    citations = data.get("citations") if isinstance(data.get("citations"), dict) else {}
    for key in citations:
        check(key in labels, "Citation key %s lacks a custom field label" % key)

    for key in ("cashAndEquivalents", "termDepositsAndShortTermInvestments", "bankBorrowingsTotal", "leaseLiabilitiesTotal_IFRS16"):
        series = balance.get(key)
        check(isinstance(series, list) and len(series) == 3 and all(finite(item) for item in series), "Market-pulse invalid balance field %s" % key)
    for key in ("revenueTotal", "operatingMarginPct"):
        series = income.get(key)
        check(isinstance(series, list) and len(series) == 3 and all(finite(item) for item in series), "Market-pulse invalid income field %s" % key)

    revenue_components = [
        "revenueHkTransport", "revenueHkStationCommercial", "revenueHkPropertyRental", "revenueMainlandAndIntl",
    ]
    for index, year in enumerate(YEARS):
        if combined:
            other_revenue = value_at(income, "revenueOtherAndMainlandPropDev", index)
        else:
            other_revenue = value_at(income, "revenueOtherBusinesses", index) + value_at(income, "revenueMainlandPropDev", index)
        revenue_sum = sum(value_at(income, key, index) for key in revenue_components) + other_revenue
        close(revenue_sum, value_at(income, "revenueTotal", index), "%s five-segment revenue sum" % year, MONEY_TOL)
        recurrent_bridge = rail_details.get("recurrentEbitBridge") if isinstance(rail_details.get("recurrentEbitBridge"), dict) else {}
        property_measurement = rail_details.get("investmentPropertyMeasurement") if isinstance(rail_details.get("investmentPropertyMeasurement"), dict) else {}
        close(
            value_at(income, "revenueTotal", index) - value_at(income, "operatingExpensesBeforeDaAndVap", index)
            - value_at(recurrent_bridge, "mainlandPropertyDevelopmentEbitda", index),
            value_at(income, "ebitdaRecurrent", index), "%s recurrent EBITDA bridge" % year, MONEY_TOL,
        )
        close(
            value_at(income, "ebitdaRecurrent", index) - value_at(income, "depreciationAndAmortisation", index)
            - value_at(income, "variableAnnualPayment_KCRC", index) + value_at(income, "shareOfProfitAssociatesJVs", index)
            - value_at(recurrent_bridge, "specialLossProvisions", index),
            value_at(income, "operatingProfitEBIT", index), "%s recurrent EBIT bridge" % year, MONEY_TOL,
        )
        margin = safe_div(value_at(income, "operatingProfitEBIT", index), value_at(income, "revenueTotal", index)) * 100
        close(margin, value_at(income, "operatingMarginPct", index), "%s recurrent EBIT margin" % year, PCT_TOL)
        segment_ebit = sum(value_at(income, key, index) for key in (
            "ebitHkTransport", "ebitHkStationCommercial", "ebitHkPropertyRental", "ebitMainlandAndIntlAndOther",
        ))
        close(segment_ebit, value_at(income, "operatingProfitEBIT", index), "%s recurrent segment EBIT sum" % year, MONEY_TOL)
        close(
            value_at(income, "recurrentBusinessProfit", index) + value_at(income, "propertyDevelopmentProfitPostTax", index),
            value_at(income, "underlyingBusinessProfit", index), "%s underlying profit bridge" % year, MONEY_TOL,
        )
        close(
            value_at(income, "underlyingBusinessProfit", index) + value_at(income, "investmentPropertyFairValueGainLoss", index),
            value_at(income, "netProfitIFRS", index), "%s ordinary reported-profit bridge" % year, MONEY_TOL,
        )
        close(
            value_at(income, "netProfitIFRS", index) + value_at(income, "profitAttributableToPerpetualHolders", index) + value_at(income, "nonControllingInterestsProfit", index),
            value_at(income, "netProfitConsolidated", index), "%s consolidated-profit attribution" % year, MONEY_TOL,
        )
        pbt = (
            value_at(income, "operatingProfitEBIT", index) + value_at(income, "propertyDevelopmentProfitPreTax", index)
            + value_at(property_measurement, "investmentPropertyFairValuePreTax", index)
            + value_at(income, "interestAndFinanceChargesNet", index)
        )
        close(pbt, value_at(income, "profitBeforeTax", index), "%s pre-tax profit bridge" % year, MONEY_TOL)
        close(
            value_at(income, "profitBeforeTax", index) - value_at(income, "incomeTaxExpense", index),
            value_at(income, "netProfitConsolidated", index), "%s consolidated after-tax bridge" % year, MONEY_TOL,
        )
        close(
            value_at(balance, "cashAndEquivalents", index) + value_at(balance, "termDepositsAndShortTermInvestments", index),
            value_at(balance, "cashBankBalancesAndDepositsTotal", index), "%s cash/deposit split" % year, MONEY_TOL,
        )
        close(
            value_at(balance, "ordinaryShareholdersEquity", index) + value_at(balance, "perpetualCapitalSecurities", index) + value_at(balance, "nonControllingInterestsEquity", index),
            value_at(balance, "totalEquity", index), "%s equity attribution" % year, MONEY_TOL,
        )
        close(
            value_at(balance, "totalLiabilities", index) + value_at(balance, "totalEquity", index),
            value_at(balance, "totalAssets", index), "%s accounting equation" % year, MONEY_TOL,
        )
        bvps = safe_div(value_at(balance, "ordinaryShareholdersEquity", index), value_at(kpis, "periodEndSharesMillion", index))
        close(bvps, value_at(kpis, "ordinaryBookValuePerShareHkd", index), "%s ordinary BVPS" % year, PER_SHARE_TOL)
        capex_sum = sum(value_at(cashflow, key, index) for key in (
            "capexHkRailwayMaintenance", "capexHkRailwayExpansion", "capexMainlandAndOverseas", "capexInvestmentProperties",
        ))
        close(capex_sum, value_at(cashflow, "capexTotal", index), "%s four-component CapEx sum" % year, MONEY_TOL)
        close(
            value_at(cashflow, "operatingCashFlow_IFRS", index) - value_at(cashflow, "capexTotal", index),
            value_at(cashflow, "traditionalFreeCashFlow", index), "%s traditional FCF" % year, MONEY_TOL,
        )
        official_ratio = safe_div(value_at(kpis, "netDebtOfficialHkdMillion", index), value_at(balance, "totalEquity", index)) * 100
        close(official_ratio, value_at(kpis, "netDebtToEquityOfficialPct", index), "%s official net-debt/equity" % year, 0.2)
        adjusted_debt = value_at(kpis, "netDebtOfficialHkdMillion", index) + value_at(balance, "perpetualCapitalSecurities", index)
        close(adjusted_debt, value_at(kpis, "adjustedNetDebtInclPerpetualsHkdMillion", index), "%s perpetual-adjusted net debt" % year, MONEY_TOL)
        adjusted_ratio = safe_div(adjusted_debt, value_at(balance, "ordinaryShareholdersEquity", index)) * 100
        close(adjusted_ratio, value_at(kpis, "adjustedNetDebtToOrdinaryEquityPct", index), "%s look-through leverage" % year, PCT_TOL)
        property_share = safe_div(value_at(income, "propertyDevelopmentProfitPostTax", index), value_at(income, "underlyingBusinessProfit", index)) * 100
        close(property_share, value_at(kpis, "propertyDevShareOfUnderlyingPct", index), "%s property share of underlying profit" % year, PCT_TOL)

    mix = hf.get("revenueMix")
    check(isinstance(mix, list), "revenueMix must be an array")
    exact(len(mix) if isinstance(mix, list) else None, 5, "revenueMix item count")
    mix_values = []
    if isinstance(mix, list):
        for index, item in enumerate(mix):
            check(isinstance(item, dict) and finite(item.get("value")), "revenueMix[%d].value must be finite" % index)
            if isinstance(item, dict) and finite(item.get("value")):
                mix_values.append(float(item["value"]))
        close(sum(mix_values), value_at(income, "revenueTotal", 2), "FY2025 revenueMix sum", MONEY_TOL)
        latest_components = [value_at(income, key, 2) for key in revenue_components]
        latest_components.append(
            value_at(income, "revenueOtherAndMainlandPropDev", 2) if combined
            else value_at(income, "revenueOtherBusinesses", 2) + value_at(income, "revenueMainlandPropDev", 2)
        )
        if len(mix_values) == 5:
            for index, (actual, expected) in enumerate(zip(sorted(mix_values), sorted(latest_components))):
                close(actual, expected, "FY2025 revenueMix component %d" % (index + 1), MONEY_TOL)

    baselines = data.get("calculationBaselines") if isinstance(data.get("calculationBaselines"), dict) else {}
    fy2022 = baselines.get("FY2022") if isinstance(baselines.get("FY2022"), dict) else {}
    for key in ("ordinaryShareholdersEquity", "totalEquity", "investmentProperties"):
        check(finite(fy2022.get(key)), "calculationBaselines.FY2022.%s must be finite" % key)
    opening_equity = number(fy2022.get("ordinaryShareholdersEquity"))
    for index, year in enumerate(YEARS):
        closing_equity = value_at(balance, "ordinaryShareholdersEquity", index)
        roe = safe_div(value_at(income, "underlyingBusinessProfit", index), average(opening_equity, closing_equity)) * 100
        close(roe, value_at(kpis, "roeOrdinaryUnderlyingPct", index), "%s ordinary underlying ROE" % year, PCT_TOL)
        opening_equity = closing_equity

    reconciliation = data.get("underlyingProfitReconciliation") if isinstance(data.get("underlyingProfitReconciliation"), dict) else {}
    required_reconciliation = {
        "recurrentBusinessProfitHk", "recurrentBusinessProfitOutsideHk", "recurrentBusinessProfitTotal",
        "propertyDevelopmentProfitHk", "propertyDevelopmentProfitMainland", "propertyDevelopmentProfitTotal",
        "underlyingBusinessProfit", "investmentPropertyRevaluationAndFairValueNet", "reportedNetProfitOrdinary",
        "profitAttributableToPerpetualHolders", "nonControllingInterestsProfit", "consolidatedNetProfit",
    }
    check(required_reconciliation <= set(reconciliation), "Incomplete underlyingProfitReconciliation: %s" % sorted(required_reconciliation - set(reconciliation)))
    for key in required_reconciliation:
        numeric_series(reconciliation.get(key), "underlyingProfitReconciliation.%s" % key)
    walk_detail_series(reconciliation, field_sources.get("underlyingProfitReconciliation"), ("underlyingProfitReconciliation",), ())
    for index, year in enumerate(YEARS):
        rec_total = value_at(reconciliation, "recurrentBusinessProfitHk", index) + value_at(reconciliation, "recurrentBusinessProfitOutsideHk", index)
        prop_total = value_at(reconciliation, "propertyDevelopmentProfitHk", index) + value_at(reconciliation, "propertyDevelopmentProfitMainland", index)
        close(rec_total, value_at(reconciliation, "recurrentBusinessProfitTotal", index), "%s reconciliation recurrent split" % year, MONEY_TOL)
        close(prop_total, value_at(reconciliation, "propertyDevelopmentProfitTotal", index), "%s reconciliation property split" % year, MONEY_TOL)
        close(rec_total + prop_total, value_at(reconciliation, "underlyingBusinessProfit", index), "%s reconciliation underlying total" % year, MONEY_TOL)
        close(
            value_at(reconciliation, "underlyingBusinessProfit", index) + value_at(reconciliation, "investmentPropertyRevaluationAndFairValueNet", index),
            value_at(reconciliation, "reportedNetProfitOrdinary", index), "%s reconciliation reported ordinary" % year, MONEY_TOL,
        )
        close(
            value_at(reconciliation, "reportedNetProfitOrdinary", index) + value_at(reconciliation, "profitAttributableToPerpetualHolders", index) + value_at(reconciliation, "nonControllingInterestsProfit", index),
            value_at(reconciliation, "consolidatedNetProfit", index), "%s reconciliation consolidated attribution" % year, MONEY_TOL,
        )
        bindings = {
            "recurrentBusinessProfitTotal": "recurrentBusinessProfit",
            "propertyDevelopmentProfitTotal": "propertyDevelopmentProfitPostTax",
            "underlyingBusinessProfit": "underlyingBusinessProfit",
            "investmentPropertyRevaluationAndFairValueNet": "investmentPropertyFairValueGainLoss",
            "reportedNetProfitOrdinary": "netProfitIFRS",
            "profitAttributableToPerpetualHolders": "profitAttributableToPerpetualHolders",
            "nonControllingInterestsProfit": "nonControllingInterestsProfit",
            "consolidatedNetProfit": "netProfitConsolidated",
        }
        for detail_key, income_key in bindings.items():
            close(value_at(reconciliation, detail_key, index), value_at(income, income_key, index), "%s %s binding" % (year, detail_key), MONEY_TOL)

    rail_details = data.get("railPlusPropertyDetails") if isinstance(data.get("railPlusPropertyDetails"), dict) else {}
    walk_detail_series(rail_details, field_sources.get("railPlusPropertyDetails"), ("railPlusPropertyDetails",), ())
    segment_groups = []

    def collect_segments(node, path="railPlusPropertyDetails"):
        if not isinstance(node, dict):
            return
        keys = {normalized_key(key) for key in node}
        if keys & {"ebitda", "ebitdarecurrent"} and keys & {"ebit", "operatingprofitebit"}:
            segment_groups.append((path, node))
        for key, child in node.items():
            if isinstance(child, dict):
                collect_segments(child, path + "." + key)

    collect_segments(rail_details)
    check(len(segment_groups) >= 4, "railPlusPropertyDetails must contain at least four segment EBITDA/D&A/VAP/EBIT groups")
    transport_found = False
    for path, group in segment_groups:
        ebitda, _ = pick_series(group, ("ebitda", "ebitdaRecurrent"), path + ".EBITDA")
        da, _ = pick_series(group, ("depreciationAndAmortisation", "da", "dAndA"), path + ".D&A")
        vap, _ = pick_series(group, ("variableAnnualPayment_KCRC", "variableAnnualPaymentKCRC", "vap"), path + ".VAP")
        ebit, _ = pick_series(group, ("ebit", "operatingProfitEBIT"), path + ".EBIT")
        for index, year in enumerate(YEARS):
            close(number(ebitda[index]) - number(da[index]) - number(vap[index]), number(ebit[index]), "%s %s EBIT identity" % (path, year), MONEY_TOL)
        path_key = normalized_key(path)
        if "hktransport" in path_key or "hktransportoperations" in path_key:
            transport_found = True
            revenue, _ = pick_series(group, ("revenue", "revenueHkTransport"), path + ".revenue")
            bind_series(revenue, income.get("revenueHkTransport", []), path + " revenue binding")
            bind_series(ebit, income.get("ebitHkTransport", []), path + " EBIT binding")
    check(transport_found, "railPlusPropertyDetails lacks an identifiable HK Transport segment")

    bridge = data.get("capexAndDebtBridge") if isinstance(data.get("capexAndDebtBridge"), dict) else {}
    walk_detail_series(bridge, field_sources.get("capexAndDebtBridge"), ("capexAndDebtBridge",), ())
    standard_net_debt = []
    cpa_net_debt = []
    for index in range(3):
        standard = (
            value_at(balance, "bankBorrowingsTotal", index) + value_at(balance, "leaseLiabilitiesTotal_IFRS16", index)
            - value_at(balance, "cashAndEquivalents", index) - value_at(balance, "termDepositsAndShortTermInvestments", index)
        )
        standard_net_debt.append(standard)
        cpa_net_debt.append(
            value_at(kpis, "netDebtOfficialHkdMillion", index) + value_at(balance, "perpetualCapitalSecurities", index)
            + value_at(balance, "obligationsUnderServiceConcession", index)
        )
    bind_bridge_series(bridge, ("standardNetDebtHkdMillion", "workbenchStandardNetDebtHkdMillion", "standardNetDebt"), standard_net_debt, "workbench standard net debt")
    bind_bridge_series(bridge, ("netDebtOfficialHkdMillion", "officialNetDebtHkdMillion"), kpis.get("netDebtOfficialHkdMillion", []), "official net debt")
    bind_bridge_series(bridge, ("perpetualCapitalSecurities",), balance.get("perpetualCapitalSecurities", []), "bridge perpetual securities")
    bind_bridge_series(bridge, ("obligationsUnderServiceConcession",), balance.get("obligationsUnderServiceConcession", []), "bridge service-concession liability")
    bind_bridge_series(
        bridge,
        ("cpaLookThroughNetDebtHkdMillion", "lookThroughNetDebtHkdMillion", "cpaAdjustedNetDebtHkdMillion", "adjustedNetDebtInclPerpetualsAndServiceConcessionHkdMillion"),
        cpa_net_debt,
        "CPA net debt including perpetuals and service concession",
    )

    forensic = data.get("forensicChecks")
    check(isinstance(forensic, list), "forensicChecks must be an array")
    exact(len(forensic) if isinstance(forensic, list) else None, 6, "forensic check count")
    expected_ids = {
        "mtr_property_profit_dependence", "mtr_hk_rail_core_margin", "mtr_revaluation_earnings_distortion",
        "mtr_adjusted_leverage_perpetuals", "mtr_capex_intensity_and_fcf_gap", "mtr_recurrent_dividend_coverage",
    }
    if isinstance(forensic, list):
        exact(
            {item.get("id") for item in forensic if isinstance(item, dict) and isinstance(item.get("id"), str)},
            expected_ids,
            "forensic IDs",
        )
    forensic_items = forensic if isinstance(forensic, list) else []
    for item in forensic_items:
        if not isinstance(item, dict):
            check(False, "Each forensic check must be an object")
            continue
        cid = item.get("id", "<missing>")
        required_item = {"id", "name", "formula", "direction", "unit", "valuesByYear", "latestValue", "thresholds", "status", "metrics", "calculation", "cpaCommentary", "source"}
        check(required_item <= set(item), "%s missing fields %s" % (cid, sorted(required_item - set(item))))
        direction = item.get("direction")
        exact(item.get("unit"), "pct", "%s unit" % cid)
        check(isinstance(direction, str) and direction in {"higher", "lower"}, "%s invalid direction" % cid)
        values = item.get("valuesByYear")
        numeric_series(values, "forensicChecks.%s.valuesByYear" % cid)
        thresholds = item.get("thresholds") if isinstance(item.get("thresholds"), dict) else {}
        check(finite(thresholds.get("green")) and finite(thresholds.get("yellow")), "%s thresholds must be finite" % cid)
        if direction == "lower" and finite(thresholds.get("green")) and finite(thresholds.get("yellow")):
            check(thresholds["green"] <= thresholds["yellow"], "%s lower-direction thresholds are reversed" % cid)
        if direction == "higher" and finite(thresholds.get("green")) and finite(thresholds.get("yellow")):
            check(thresholds["green"] >= thresholds["yellow"], "%s higher-direction thresholds are reversed" % cid)
        metrics = item.get("metrics") if isinstance(item.get("metrics"), dict) else {}
        for key, series in metrics.items():
            numeric_series(series, "forensicChecks.%s.metrics.%s" % (cid, key))
            check(key in labels, "Missing forensic metric label %s.%s" % (cid, key))

        def metric(aliases, label):
            series, _ = pick_series(metrics, aliases, "%s.metrics.%s" % (cid, label))
            return [number(series[index]) for index in range(3)]

        computed = []
        if cid == "mtr_property_profit_dependence":
            numerator = metric(("propertyDevelopmentProfitPostTax",), "propertyDevelopmentProfitPostTax")
            denominator = metric(("underlyingBusinessProfit",), "underlyingBusinessProfit")
            bind_series(numerator, income.get("propertyDevelopmentProfitPostTax", []), cid + " numerator binding")
            bind_series(denominator, income.get("underlyingBusinessProfit", []), cid + " denominator binding")
            computed = [safe_div(numerator[i], denominator[i]) * 100 for i in range(3)]
        elif cid == "mtr_hk_rail_core_margin":
            numerator = metric(("ebitHkTransport", "hkTransportOperationsEBIT"), "ebitHkTransport")
            denominator = metric(("revenueHkTransport", "hkTransportOperationsRevenue"), "revenueHkTransport")
            bind_series(numerator, income.get("ebitHkTransport", []), cid + " numerator binding")
            bind_series(denominator, income.get("revenueHkTransport", []), cid + " denominator binding")
            computed = [safe_div(numerator[i], denominator[i]) * 100 for i in range(3)]
        elif cid == "mtr_revaluation_earnings_distortion":
            numerator = metric(("investmentPropertyFairValueGainLoss", "investmentPropertyFairValueMeasurement"), "investmentPropertyFairValueGainLoss")
            denominator = metric(("underlyingBusinessProfit",), "underlyingBusinessProfit")
            bind_series(numerator, income.get("investmentPropertyFairValueGainLoss", []), cid + " numerator binding")
            bind_series(denominator, income.get("underlyingBusinessProfit", []), cid + " denominator binding")
            computed = [safe_div(abs(numerator[i]), denominator[i]) * 100 for i in range(3)]
        elif cid == "mtr_adjusted_leverage_perpetuals":
            official = metric(("netDebtOfficialHkdMillion", "officialNetDebtHkdMillion"), "netDebtOfficialHkdMillion")
            perpetual = metric(("perpetualCapitalSecurities",), "perpetualCapitalSecurities")
            equity = metric(("ordinaryShareholdersEquity",), "ordinaryShareholdersEquity")
            bind_series(official, kpis.get("netDebtOfficialHkdMillion", []), cid + " official-debt binding")
            bind_series(perpetual, balance.get("perpetualCapitalSecurities", []), cid + " perpetual binding")
            bind_series(equity, balance.get("ordinaryShareholdersEquity", []), cid + " equity binding")
            computed = [safe_div(official[i] + perpetual[i], equity[i]) * 100 for i in range(3)]
        elif cid == "mtr_capex_intensity_and_fcf_gap":
            capex = metric(("capexTotal",), "capexTotal")
            ocf = metric(("operatingCashFlow_IFRS",), "operatingCashFlow_IFRS")
            maintenance = metric(("capexHkRailwayMaintenance",), "capexHkRailwayMaintenance")
            expansion = metric(("capexHkRailwayExpansion",), "capexHkRailwayExpansion")
            bind_series(capex, cashflow.get("capexTotal", []), cid + " CapEx binding")
            bind_series(ocf, cashflow.get("operatingCashFlow_IFRS", []), cid + " OCF binding")
            bind_series(maintenance, cashflow.get("capexHkRailwayMaintenance", []), cid + " maintenance binding")
            bind_series(expansion, cashflow.get("capexHkRailwayExpansion", []), cid + " expansion binding")
            computed = [safe_div(capex[i], ocf[i]) * 100 for i in range(3)]
        elif cid == "mtr_recurrent_dividend_coverage":
            recurrent = metric(("recurrentBusinessProfit",), "recurrentBusinessProfit")
            dividends, dividend_key = pick_series(
                metrics,
                ("ordinaryDividendsDeclared", "dividendsPaidOrdinary", "ordinaryDividendsPaid", "ordinaryDividends"),
                cid + ".metrics.dividends",
            )
            dividends = [number(dividends[index]) for index in range(3)]
            bind_series(recurrent, income.get("recurrentBusinessProfit", []), cid + " recurrent binding")
            if dividend_key == "dividendsPaidOrdinary":
                bind_series(dividends, cashflow.get("dividendsPaidOrdinary", []), cid + " dividend binding")
            computed = [safe_div(recurrent[i], dividends[i]) * 100 for i in range(3)]
        else:
            computed = [float("nan")] * 3
        for index, expected in enumerate(computed):
            actual = number(values[index]) if isinstance(values, list) and index < len(values) else float("nan")
            close(actual, expected, "%s valuesByYear[%d]" % (cid, index), PCT_TOL)
        latest = item.get("latestValue")
        if isinstance(values, list) and len(values) == 3:
            close(latest, values[-1], "%s latestValue" % cid, 1e-12)
        expected_status = status_for(number(latest), direction, thresholds)
        exact(item.get("status"), expected_status, "%s traffic light" % cid)
        stored_status = item.get("status")
        if isinstance(stored_status, str) and stored_status in status_counts:
            status_counts[stored_status] += 1
        else:
            status_counts["invalid"] += 1
        check_executive_first_sentence(item.get("cpaCommentary"), "%s.cpaCommentary" % cid)

    moat_cards = data.get("behavioralMoat")
    check(isinstance(moat_cards, list), "behavioralMoat must be an array")
    exact(len(moat_cards) if isinstance(moat_cards, list) else None, 3, "behavioral moat card count")
    if isinstance(moat_cards, list):
        for index, card in enumerate(moat_cards):
            if not isinstance(card, dict):
                check(False, "behavioralMoat[%d] must be an object" % index)
                continue
            check({"id", "title", "psychologyLogic", "financialImpact", "source"} <= set(card), "behavioralMoat[%d] incomplete" % index)
            check_executive_first_sentence(card.get("psychologyLogic"), "behavioralMoat[%d].psychologyLogic" % index)
            check_executive_first_sentence(card.get("financialImpact"), "behavioralMoat[%d].financialImpact" % index)

    assumptions = data.get("dcfAssumptionsBase") if isinstance(data.get("dcfAssumptionsBase"), dict) else {}
    exact(assumptions.get("valuationModel"), "fcff", "valuation model")
    exact(assumptions.get("projectionYears"), 5, "DCF projection years")
    assumption_fields = (
        "revenueCagr5YrBasePct", "grossMarginTargetPct", "ebitMarginTargetPct", "effectiveTaxRatePct",
        "capexPctOfRevenue", "daPctOfRevenue", "nwcChangePctOfRevenueDelta", "waccBasePct", "terminalGrowthPct",
    )
    for key in assumption_fields:
        check(finite(assumptions.get(key)), "Invalid DCF assumption %s" % key)

    def check_range(key, low, high):
        value = number(assumptions.get(key))
        check(finite(value) and low <= value <= high, "DCF %s=%r outside [%s, %s]" % (key, assumptions.get(key), low, high))

    check_range("waccBasePct", 6, 18)
    check_range("ebitMarginTargetPct", 5, 75)
    check_range("capexPctOfRevenue", 11, 16)
    check_range("revenueCagr5YrBasePct", -10, 60)
    check_range("terminalGrowthPct", 0, 5)
    check_range("grossMarginTargetPct", 0, 100)
    check_range("effectiveTaxRatePct", 0, 100)
    check(number(assumptions.get("daPctOfRevenue")) >= 0, "DCF D&A rate cannot be negative")
    check(number(assumptions.get("waccBasePct")) > number(assumptions.get("terminalGrowthPct")), "WACC must exceed terminal growth")

    latest_net_cash = -standard_net_debt[-1] if standard_net_debt else float("nan")
    dcf_result = compute_dcf(
        assumptions,
        value_at(income, "revenueTotal", 2),
        value_at(income, "operatingMarginPct", 2),
        latest_net_cash,
        snapshot_shares,
        number(meta.get("fxRateRmbToHkd")),
    )
    base_case = assumptions.get("baseCaseValuation") if isinstance(assumptions.get("baseCaseValuation"), dict) else {}
    required_base_results = {
        "explicitPeriodPv", "terminalValue", "pvTerminalValue", "enterpriseValue", "netCash",
        "equityValue", "perShareHkd", "referenceSharePriceHkd",
    }
    check(required_base_results <= set(base_case), "baseCaseValuation missing results: %s" % sorted(required_base_results - set(base_case)))
    for key in ("explicitPeriodPv", "terminalValue", "pvTerminalValue", "enterpriseValue", "netCash", "equityValue"):
        close(base_case.get(key), dcf_result[key], "baseCaseValuation.%s" % key, VALUATION_MONEY_TOL)
    close(base_case.get("perShareHkd"), dcf_result["perShareHkd"], "baseCaseValuation.perShareHkd", PER_SHARE_TOL)
    close(base_case.get("referenceSharePriceHkd"), reference_price, "baseCaseValuation reference price", 1e-12)
    if "upsideDownsidePct" in base_case:
        upside = (safe_div(dcf_result["perShareHkd"], reference_price) - 1) * 100
        close(base_case.get("upsideDownsidePct"), upside, "baseCaseValuation upside/downside", PCT_TOL)
    if "discountConvention" in base_case:
        exact(base_case.get("discountConvention"), "year_end", "DCF discount convention")
    validate_dcf_yearly_rows(base_case.get("yearlyProjection"), dcf_result["yearlyProjection"])

    sotp = assumptions.get("sotpRailPlusPropertyMemo") if isinstance(assumptions.get("sotpRailPlusPropertyMemo"), dict) else {}
    required_sotp = {
        "coreRecurrentEvHkdMillion", "standardNetDebtHkdMillion", "coreRecurrentEquityPerShareHkd",
        "propertyDevelopmentPipelinePvHkdMillion", "perpetualSecuritiesDeductionHkdMillion",
        "serviceConcessionLiabilityDeductionHkdMillion", "peakGrowthCapexDragPvHkdMillion",
        "sotpImpliedEquityHkdMillion", "sotpImpliedPerShareHkd", "ordinaryBookValuePerShareHkd",
        "investmentPropertiesPerShareHkd",
    }
    check(required_sotp <= set(sotp), "SOTP memo missing fields: %s" % sorted(required_sotp - set(sotp)))
    for key in required_sotp:
        check(finite(sotp.get(key)), "SOTP %s must be finite" % key)
    close(sotp.get("coreRecurrentEvHkdMillion"), dcf_result["enterpriseValue"], "SOTP core EV binding", VALUATION_MONEY_TOL)
    close(sotp.get("standardNetDebtHkdMillion"), standard_net_debt[-1], "SOTP standard net debt", VALUATION_MONEY_TOL)
    close(sotp.get("coreRecurrentEquityPerShareHkd"), dcf_result["perShareHkd"], "SOTP core per-share binding", PER_SHARE_TOL)
    close(sotp.get("perpetualSecuritiesDeductionHkdMillion"), value_at(balance, "perpetualCapitalSecurities", 2), "SOTP perpetual deduction", VALUATION_MONEY_TOL)
    close(sotp.get("serviceConcessionLiabilityDeductionHkdMillion"), value_at(balance, "obligationsUnderServiceConcession", 2), "SOTP service-concession deduction", VALUATION_MONEY_TOL)
    sotp_equity = (
        number(sotp.get("coreRecurrentEvHkdMillion")) - number(sotp.get("standardNetDebtHkdMillion"))
        + number(sotp.get("propertyDevelopmentPipelinePvHkdMillion")) - number(sotp.get("perpetualSecuritiesDeductionHkdMillion"))
        - number(sotp.get("serviceConcessionLiabilityDeductionHkdMillion")) - number(sotp.get("peakGrowthCapexDragPvHkdMillion"))
    )
    close(sotp.get("sotpImpliedEquityHkdMillion"), sotp_equity, "SOTP equity identity", VALUATION_MONEY_TOL)
    close(sotp.get("sotpImpliedPerShareHkd"), safe_div(sotp_equity, snapshot_shares), "SOTP per-share identity", PER_SHARE_TOL)
    close(sotp.get("ordinaryBookValuePerShareHkd"), value_at(kpis, "ordinaryBookValuePerShareHkd", 2), "SOTP ordinary BVPS binding", PER_SHARE_TOL)
    investment_ps = safe_div(value_at(balance, "investmentProperties", 2), snapshot_shares)
    close(sotp.get("investmentPropertiesPerShareHkd"), investment_ps, "SOTP investment properties per share", PER_SHARE_TOL)
    for key in (
        "propertyDevelopmentPipelinePvHkdMillion", "perpetualSecuritiesDeductionHkdMillion",
        "serviceConcessionLiabilityDeductionHkdMillion", "peakGrowthCapexDragPvHkdMillion",
    ):
        check(number(sotp.get(key)) >= 0, "SOTP %s cannot be negative" % key)
    validate_rationale(assumptions.get("rationale"), dcf_result, sotp, reference_price)

    credibility = data.get("managementCredibility") if isinstance(data.get("managementCredibility"), dict) else {}
    promises = credibility.get("promises")
    check(isinstance(promises, list), "managementCredibility.promises must be an array")
    if isinstance(promises, list):
        check(10 <= len(promises) <= 14, "Promise count %d outside 10-14" % len(promises))
        promise_ids = [item.get("id") for item in promises if isinstance(item, dict)]
        check(all(isinstance(promise_id, str) and promise_id for promise_id in promise_ids), "Every promise ID must be a non-empty string")
        exact(len({promise_id for promise_id in promise_ids if isinstance(promise_id, str)}), len(promises), "Promise IDs must be unique and present")
    score_map = {"exceeded": 100, "met": 100, "partial": 50, "missed": 0, "delayed": 0}
    promise_fields = (
        "dateOrReportMade", "executive", "category", "promiseStatement", "targetPeriod", "targetMetric",
        "actualResult", "sourcePromise", "sourceActual", "verificationNote", "scoringMethod",
    )
    for item in promises if isinstance(promises, list) else []:
        if not isinstance(item, dict):
            check(False, "Each management promise must be an object")
            continue
        promise_id = item.get("id", "<missing>")
        status = item.get("status")
        check(isinstance(status, str) and status in set(score_map) | {"ongoing", "pending"}, "Invalid promise status %r for %s" % (status, promise_id))
        exact(item.get("evidenceTier"), "T1", "Promise %s evidence tier" % promise_id)
        for key in promise_fields:
            bilingual(item.get(key), "promise %s.%s" % (promise_id, key))
        if isinstance(status, str) and status in score_map:
            matured_scores.append(score_map[status])
        elif isinstance(status, str) and status in {"ongoing", "pending"}:
            excluded_promises += 1
    check(bool(matured_scores), "Management score requires at least one matured promise")
    expected_score = sum(matured_scores) / len(matured_scores) if matured_scores else float("nan")
    close(credibility.get("overallScorePct"), expected_score, "Management overall score", PCT_TOL)

    evidence = data.get("evidenceSources")
    check(isinstance(evidence, list), "evidenceSources must be an array")
    urls = []
    for index, source in enumerate(evidence if isinstance(evidence, list) else []):
        if not isinstance(source, dict):
            check(False, "evidenceSources[%d] must be an object" % index)
            continue
        bilingual(source.get("title"), "evidenceSources[%d].title" % index)
        bilingual(source.get("scope"), "evidenceSources[%d].scope" % index)
        url = source.get("url")
        check(isinstance(url, str) and url.startswith("https://"), "Non-HTTPS evidence URL %r" % url)
        if isinstance(url, str):
            check(not re.search(r"(?:utm_|fbclid|gclid)", url, re.I), "Tracking evidence URL %s" % url)
            urls.append(url)
    exact(len(urls), len(set(urls)), "Evidence URLs must be unique")
    official_pattern = re.compile(r"^https://(?:[^/]+\.)?(?:mtr\.com\.hk|hkexnews\.hk)(?::\d+)?/", re.I)
    check(any(official_pattern.search(url) for url in urls), "Official MTR or HKEXnews evidence URL missing")
    check(any(re.search(r"^https://(?:[^/]+\.)?finance\.yahoo\.com/", url, re.I) for url in urls), "Yahoo Finance market URL missing")

    bridge_latest["standard"] = standard_net_debt[-1]
    bridge_latest["official"] = value_at(kpis, "netDebtOfficialHkdMillion", 2)
    bridge_latest["perpetual"] = value_at(kpis, "adjustedNetDebtInclPerpetualsHkdMillion", 2)
    bridge_latest["cpa"] = cpa_net_debt[-1]

    print("MTR validation checks: %d" % checks)
    print("Bilingual objects: %d" % bilingual_objects)
    print("Numeric annual arrays: %d" % numeric_arrays)
    print("Forensic status: %s" % status_counts)
    print("Management score: %s%% (%d matured promises; %d ongoing/pending excluded)" % (
        ("%0.1f" % number(credibility.get("overallScorePct"))), len(matured_scores), excluded_promises,
    ))
    dcf_print_values = tuple(format(value, ",.1f") for value in (
        dcf_result["explicitPeriodPv"], dcf_result["terminalValue"], dcf_result["pvTerminalValue"],
        dcf_result["enterpriseValue"], dcf_result["netCash"], dcf_result["equityValue"],
    )) + (format(dcf_result["perShareHkd"], ",.2f"),)
    print(
        "DCF: explicit PV=%s, terminal value=%s, terminal PV=%s, EV=%s, net cash=%s, equity=%s, per share=HK$%s"
        % dcf_print_values
    )
    print("SOTP: equity=%s HKD mn, per share=HK$%s, ordinary BVPS=HK$%s, investment properties/share=HK$%s" % (
        format(number(sotp.get("sotpImpliedEquityHkdMillion")), ",.1f"),
        format(number(sotp.get("sotpImpliedPerShareHkd")), ",.2f"),
        format(number(sotp.get("ordinaryBookValuePerShareHkd")), ",.2f"),
        format(number(sotp.get("investmentPropertiesPerShareHkd")), ",.2f"),
    ))
    print("FY2025 workbench standard net debt: %s HKD mn" % format(bridge_latest["standard"], ",.1f"))
    print("FY2025 official net debt: %s HKD mn" % format(bridge_latest["official"], ",.1f"))
    print("FY2025 official + perpetual net debt: %s HKD mn" % format(bridge_latest["perpetual"], ",.1f"))
    print("FY2025 CPA net debt incl. perpetuals and service concession: %s HKD mn" % format(bridge_latest["cpa"], ",.1f"))
    if errors:
        print("FAIL: %d error(s)" % len(errors))
        for index, error in enumerate(errors, 1):
            print("%03d. %s" % (index, error))
        raise SystemExit(1)
    print("PASS: all %d MTR CPA, schema, bilingual, forensic, credibility, FCFF and SOTP checks passed." % checks)


class FormulaTests(unittest.TestCase):
    def test_year_end_fcff_and_terminal_discount(self):
        assumptions = {
            "projectionYears": 2,
            "revenueCagr5YrBasePct": 0.0,
            "ebitMarginTargetPct": 10.0,
            "effectiveTaxRatePct": 0.0,
            "capexPctOfRevenue": 0.0,
            "daPctOfRevenue": 0.0,
            "nwcChangePctOfRevenueDelta": 0.0,
            "waccBasePct": 10.0,
            "terminalGrowthPct": 0.0,
        }
        result = compute_dcf(assumptions, 100.0, 10.0, 5.0, 10.0, 1.0)
        self.assertAlmostEqual(result["explicitPeriodPv"], 10 / 1.1 + 10 / 1.1 ** 2)
        self.assertAlmostEqual(result["terminalValue"], 100.0)
        self.assertAlmostEqual(result["pvTerminalValue"], 100 / 1.1 ** 2)
        self.assertAlmostEqual(result["enterpriseValue"], 100.0)
        self.assertAlmostEqual(result["equityValue"], 105.0)
        self.assertAlmostEqual(result["perShareHkd"], 10.5)

    def test_fcff_uses_incremental_revenue_for_nwc(self):
        assumptions = {
            "projectionYears": 1,
            "revenueCagr5YrBasePct": 10.0,
            "ebitMarginTargetPct": 20.0,
            "effectiveTaxRatePct": 25.0,
            "capexPctOfRevenue": 5.0,
            "daPctOfRevenue": 4.0,
            "nwcChangePctOfRevenueDelta": 2.0,
            "waccBasePct": 10.0,
            "terminalGrowthPct": 0.0,
        }
        result = compute_dcf(assumptions, 100.0, 20.0, 0.0, 10.0, 1.0)
        row = result["yearlyProjection"][0]
        self.assertAlmostEqual(row["revenue"], 110.0)
        self.assertAlmostEqual(row["nopat"], 16.5)
        self.assertAlmostEqual(row["nwcChange"], 0.2)
        self.assertAlmostEqual(row["fcff"], 16.5 + 4.4 - 5.5 - 0.2)

    def test_traffic_light_boundaries(self):
        self.assertEqual(status_for(35.0, "lower", {"green": 35.0, "yellow": 55.0}), "green")
        self.assertEqual(status_for(55.0, "lower", {"green": 35.0, "yellow": 55.0}), "yellow")
        self.assertEqual(status_for(55.01, "lower", {"green": 35.0, "yellow": 55.0}), "red")
        self.assertEqual(status_for(100.0, "higher", {"green": 100.0, "yellow": 75.0}), "green")
        self.assertEqual(status_for(74.99, "higher", {"green": 100.0, "yellow": 75.0}), "red")

    def test_rationale_number_formats(self):
        self.assertTrue(has_number("EV HK$12,345.7mn", 12345.67, 1))
        self.assertTrue(has_number("−HK$1,234.5mn", -1234.46, 1))
        self.assertFalse(has_number("EV HK$12,345.6mn", 12345.67, 1))
        self.assertTrue(has_number("HK$30.91", 30.906, 2))


if __name__ == "__main__":
    main()
