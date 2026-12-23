"""Costco FY2024-FY2026 independent CPA, bilingual-schema and FCFF validation.

Standard library only. Financial statements, operating metrics, forensic lights,
management scoring and valuation are recomputed from the delivered COST.US.json.
"""
import json
import math
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA_PATH = ROOT / "data" / "companies" / "COST.US.json"
REPORT_PATH = ROOT / "research" / "raw-notes" / "costco_membership_and_audit_report.md"
YEARS = ["FY2024", "FY2025", "FY2026"]
errors = []
checks = 0
bilingual_objects = 0
numeric_arrays = 0


def reject_constant(value):
    raise ValueError(f"Non-finite JSON constant: {value}")


raw = DATA_PATH.read_text(encoding="utf-8")
data = json.loads(raw, parse_constant=reject_constant)


def check(condition, message):
    global checks
    checks += 1
    if not condition:
        errors.append(message)


def finite(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def close(actual, expected, label, tolerance=0.011):
    valid = finite(actual) and finite(expected) and math.isclose(
        actual, expected, rel_tol=0.0, abs_tol=tolerance
    )
    check(valid, f"{label}: expected {expected}, got {actual}, tolerance {tolerance}")


def exact(actual, expected, label):
    check(actual == expected, f"{label}: expected {expected!r}, got {actual!r}")


def bilingual(value, path):
    check(isinstance(value, dict), f"{path}: must be a bilingual object")
    if not isinstance(value, dict):
        return
    exact(set(value), {"zh", "en"}, f"{path} language keys")
    for lang in ("zh", "en"):
        text = value.get(lang)
        check(isinstance(text, str) and bool(text.strip()), f"{path}.{lang}: must be non-empty text")
    if isinstance(value.get("en"), str):
        check(not re.search(r"[\u3400-\u9fff]", value["en"]), f"{path}.en: contains untranslated Chinese")


def walk_bilingual(value, path="$"):
    global bilingual_objects
    if isinstance(value, dict):
        check("tc" not in value, f"{path}: tc key is forbidden")
        if "zh" in value or "en" in value:
            bilingual_objects += 1
            bilingual(value, path)
        for key, child in value.items():
            walk_bilingual(child, f"{path}.{key}")
    elif isinstance(value, list):
        for index, child in enumerate(value):
            walk_bilingual(child, f"{path}[{index}]")


def numeric_series(series, path, allow_null=False):
    global numeric_arrays
    numeric_arrays += 1
    check(isinstance(series, list), f"{path}: must be an array")
    if not isinstance(series, list):
        return
    exact(len(series), 3, f"{path} length")
    for i, value in enumerate(series):
        check(finite(value) or (allow_null and value is None), f"{path}[{i}]: invalid number {value!r}")


def average(a, b):
    return (a + b) / 2


def rounded(value, digits=1):
    return round(value, digits)


def status_for(value, direction, thresholds):
    if direction == "lower":
        if value <= thresholds["green"]:
            return "green"
        if value <= thresholds["yellow"]:
            return "yellow"
        return "red"
    if value >= thresholds["green"]:
        return "green"
    if value >= thresholds["yellow"]:
        return "yellow"
    return "red"


def has_number(text, value, digits=1):
    candidates = {f"{value:,.{digits}f}", f"{value:.{digits}f}"}
    return any(candidate in text for candidate in candidates)


def first_sentence(text, lang):
    if lang == "zh":
        return re.split(r"。", text, maxsplit=1)[0]
    match = re.search(r"(?<=[A-Za-z\)])\.(?:\s|$)", text)
    return text[:match.start()] if match else text


def check_executive_sentence(value, path):
    for lang in ("zh", "en"):
        sentence = first_sentence(value[lang], lang)
        if lang == "zh":
            length = len(re.sub(r"\s+", "", sentence))
            check(22 <= length <= 45, f"{path}.zh first sentence has {length} characters, expected 22-45")
        else:
            words = re.findall(r"\b[\w$%.-]+\b", sentence)
            check(15 <= len(words) <= 28, f"{path}.en first sentence has {len(words)} words, expected 15-28")
            check(not re.search(r"\b(?:U\.S\.|e\.g\.|vs\.)", sentence), f"{path}.en first sentence has an unsafe abbreviation")


# 1. Top-level schema, text hygiene, cards and audit trail.
required_top = {
    "meta", "historicalFinancials", "membershipAndInventoryDetails", "forensicChecks",
    "behavioralMoat", "dcfAssumptionsBase", "managementCredibility", "fieldSources",
    "calculationBaselines", "citations", "evidenceSources",
}
check(required_top <= set(data), f"Missing top-level sections: {sorted(required_top - set(data))}")
for forbidden in ("TBD", "TODO", "FIXME", "大白话", "人话", "兜里", "脑洞", "Cool Stuff"):
    check(forbidden not in raw, f"Raw JSON contains prohibited text {forbidden}")
for tracking in ("utm_", "fbclid", "gclid"):
    check(tracking not in raw.lower(), f"Raw JSON contains tracking marker {tracking}")
walk_bilingual(data)
check(bilingual_objects > 400, f"Expected extensive bilingual coverage, got {bilingual_objects}")

meta = data["meta"]
hf = data["historicalFinancials"]
income = hf["incomeStatement"]
balance = hf["balanceSheet"]
cashflow = hf["cashFlow"]
kpis = hf["operationalKPIs"]
labels = hf["customFieldLabels"]
field_sources = data["fieldSources"]
details = data["membershipAndInventoryDetails"]

exact(meta["schemaVersion"], "2.0", "schemaVersion")
exact(meta["ticker"], "COST.US", "ticker")
exact(meta["accountingStandard"], "US GAAP", "accounting standard")
exact(meta["reportingCurrency"], "USD", "reporting currency")
exact(meta["tradingCurrency"], "USD", "trading currency")
exact(meta["unit"], "USD_Million", "unit")
exact(meta["fiscalYears"], YEARS, "fiscal years")
close(meta["fxRateRmbToHkd"], 1.0, "FX compatibility multiplier", 1e-12)
exact(len(meta["overviewKpis"]), 4, "overview KPI count")
for i, card in enumerate(meta["overviewKpis"]):
    check(isinstance(card["displayValue"], str), f"overviewKpis[{i}] displayValue must be text")
    check(len(card["displayValue"]) <= 12, f"overviewKpis[{i}] displayValue too long")
    for key in ("label", "note", "source"):
        bilingual(card[key], f"overviewKpis[{i}].{key}")
for key in ("reportPath", "jsonPath", "validatorPath"):
    check(key in meta["auditTrail"], f"Missing auditTrail.{key}")
check(REPORT_PATH.is_file(), "Audit report does not exist")

summary = meta["gallerySummary"]
check(len(summary["heroMetric"]) <= 8, "heroMetric exceeds 8 characters")
check(len(summary["heroMetricLabel"]["zh"]) <= 10, "heroMetricLabel.zh too long")
check(len(summary["heroMetricLabel"]["en"]) <= 24, "heroMetricLabel.en too long")
check(len(summary["shortHook"]["zh"]) <= 28, "shortHook.zh too long")
check(len(summary["shortHook"]["en"]) <= 68, "shortHook.en too long")
check(len(summary["specimenMetric"]["zh"]) <= 12, "specimenMetric.zh too long")
check(len(summary["specimenMetric"]["en"]) <= 24, "specimenMetric.en too long")
check(len(summary["specimenSub"]["zh"]) <= 22, "specimenSub.zh too long")
check(len(summary["specimenSub"]["en"]) <= 52, "specimenSub.en too long")

# 2. Exact financial field sets, annual arrays, labels, order and source locators.
required_income = {
    "netSales", "membershipFees", "revenueTotal", "merchandiseCosts", "merchandiseGrossProfit",
    "merchandiseGrossMarginPct", "grossProfit", "grossMarginPct", "sgaExp",
    "preopeningAndOtherOperatingExp", "operatingProfitEBIT", "operatingMarginPct",
    "merchandiseOnlyOperatingProfit", "interestExpense", "interestIncomeAndOtherNet",
    "profitBeforeTax", "incomeTaxExpense", "netProfitIFRS", "lifoChargeOrCredit",
    "shareBasedCompensation", "depreciationAndAmortization",
}
required_balance = {
    "cashAndEquivalents", "termDepositsAndShortTermInvestments", "tradeReceivables", "inventoryNet",
    "otherCurrentAssets", "propertyAndEquipmentNet", "operatingLeaseAssets", "otherLongTermAssets",
    "totalAssets", "tradePayables", "accruedSalariesAndBenefits", "accruedMemberRewards",
    "deferredMembershipFees", "shortTermDebt", "longTermDebt", "bankBorrowingsTotal",
    "operatingLeaseLiabilitiesCurrent", "operatingLeaseLiabilitiesNoncurrent",
    "leaseLiabilitiesTotal_IFRS16", "totalLiabilities", "totalEquity",
}
required_cashflow = {
    "operatingCashFlow_IFRS", "capexPPE", "freeCashFlow", "dividendsPaid", "shareBuybacks",
    "netDebtIssuance",
}
required_kpis = {
    "warehousesEndCount", "ownedWarehouseSharePct", "paidHouseholdMembersMillion",
    "totalCardholdersMillion", "executiveMembersSharePct", "usCanadaRenewalRatePct",
    "worldwideRenewalRatePct", "membershipFeesToEbitPct", "apToInventoryPct", "dioDays",
    "dsoDays", "dpoDays", "cashConversionCycleDays", "netCashUsdMillion", "periodEndSharesMillion",
    "dilutedSharesMillion", "epsDilutedGaapUsd", "dpsRegularUsd", "roePct",
}
sections = [
    ("incomeStatement", income, required_income),
    ("balanceSheet", balance, required_balance),
    ("cashFlow", cashflow, required_cashflow),
    ("operationalKPIs", kpis, required_kpis),
]
for section_name, section, required in sections:
    exact(set(section), required, f"{section_name} field set")
    exact(set(field_sources[section_name]), set(section), f"fieldSources.{section_name} field set")
    exact(set(hf["statementOrder"][section_name]), set(section), f"statementOrder.{section_name} field set")
    exact(len(hf["statementOrder"][section_name]), len(section), f"statementOrder.{section_name} uniqueness")
    for key, series in section.items():
        numeric_series(series, f"{section_name}.{key}", allow_null=key == "lifoChargeOrCredit")
        check(key in labels, f"Missing customFieldLabels.{key}")
        sources = field_sources[section_name][key]
        exact(len(sources), 3, f"fieldSources.{section_name}.{key} length")
        for i, source in enumerate(sources):
            bilingual(source, f"fieldSources.{section_name}.{key}[{i}]")
            check("p." in source["en"], f"Missing printed-page locator: {section_name}.{key}[{i}]")

exact(set(hf["tabLabels"]), {"incomeStatement", "balanceSheet", "cashFlow", "operationalKPIs"}, "tab label sections")
for key in data["citations"]:
    check(key in labels, f"Citation key {key} lacks a custom field label")
for key, value in labels.items():
    bilingual(value, f"customFieldLabels.{key}")

# 3. Market-pulse finite-number and USD compatibility contract.
for key in ("cashAndEquivalents", "termDepositsAndShortTermInvestments", "bankBorrowingsTotal", "leaseLiabilitiesTotal_IFRS16"):
    series = balance[key]
    check(len(series) == 3 and all(finite(x) for x in series), f"Market-pulse invalid balance field {key}")
for key in ("revenueTotal", "operatingMarginPct"):
    series = income[key]
    check(len(series) == 3 and all(finite(x) for x in series), f"Market-pulse invalid income field {key}")
close(meta["latestMarketSnapshot"]["dilutedSharesMillion"], kpis["dilutedSharesMillion"][-1], "Snapshot diluted shares", 1e-12)
close(meta["latestMarketSnapshot"]["referenceSharePriceHkd"], 1047.70, "Reference close", 1e-12)
check("2026-12-22" in meta["latestMarketSnapshot"]["source"]["en"], "Snapshot date missing")
check("USD" in meta["latestMarketSnapshot"]["source"]["en"], "Snapshot actual currency missing")

# 4. Independently recomputed statement identities and annual KPIs.
for i, year in enumerate(YEARS):
    close(income["netSales"][i] + income["membershipFees"][i], income["revenueTotal"][i], f"{year} total revenue", 2.0)
    close(income["netSales"][i] - income["merchandiseCosts"][i], income["merchandiseGrossProfit"][i], f"{year} merchandise gross profit")
    close(rounded(income["merchandiseGrossProfit"][i] / income["netSales"][i] * 100, 1), income["merchandiseGrossMarginPct"][i], f"{year} merchandise margin", 0.051)
    close(income["revenueTotal"][i] - income["merchandiseCosts"][i], income["grossProfit"][i], f"{year} gross profit")
    close(rounded(income["grossProfit"][i] / income["revenueTotal"][i] * 100, 1), income["grossMarginPct"][i], f"{year} total gross margin", 0.051)
    close(income["grossProfit"][i] - income["sgaExp"][i] - income["preopeningAndOtherOperatingExp"][i], income["operatingProfitEBIT"][i], f"{year} operating income")
    close(rounded(income["operatingProfitEBIT"][i] / income["revenueTotal"][i] * 100, 1), income["operatingMarginPct"][i], f"{year} operating margin", 0.051)
    close(income["operatingProfitEBIT"][i] - income["membershipFees"][i], income["merchandiseOnlyOperatingProfit"][i], f"{year} merchandise-only operating profit")
    close(income["operatingProfitEBIT"][i] - income["interestExpense"][i] + income["interestIncomeAndOtherNet"][i], income["profitBeforeTax"][i], f"{year} pre-tax bridge")
    close(income["profitBeforeTax"][i] - income["incomeTaxExpense"][i], income["netProfitIFRS"][i], f"{year} net income")
    close(balance["shortTermDebt"][i] + balance["longTermDebt"][i], balance["bankBorrowingsTotal"][i], f"{year} total debt")
    close(balance["operatingLeaseLiabilitiesCurrent"][i] + balance["operatingLeaseLiabilitiesNoncurrent"][i], balance["leaseLiabilitiesTotal_IFRS16"][i], f"{year} ASC 842 lease total")
    close(balance["totalLiabilities"][i] + balance["totalEquity"][i], balance["totalAssets"][i], f"{year} accounting equation")
    close(cashflow["operatingCashFlow_IFRS"][i] - cashflow["capexPPE"][i], cashflow["freeCashFlow"][i], f"{year} free cash flow")
    expected_net_cash = balance["cashAndEquivalents"][i] + balance["termDepositsAndShortTermInvestments"][i] - balance["bankBorrowingsTotal"][i] - balance["leaseLiabilitiesTotal_IFRS16"][i]
    close(kpis["netCashUsdMillion"][i], expected_net_cash, f"{year} net cash")
    close(rounded(income["membershipFees"][i] / income["operatingProfitEBIT"][i] * 100, 1), kpis["membershipFeesToEbitPct"][i], f"{year} membership-to-EBIT", 0.051)
    close(rounded(balance["tradePayables"][i] / balance["inventoryNet"][i] * 100, 1), kpis["apToInventoryPct"][i], f"{year} AP-to-inventory", 0.051)
    close(rounded(income["netProfitIFRS"][i] / kpis["dilutedSharesMillion"][i], 2), kpis["epsDilutedGaapUsd"][i], f"{year} diluted EPS", 0.0051)
    close(details["ownedLandAndBuildingWarehousesCount"][i] + details["leasedWarehousesCount"][i], kpis["warehousesEndCount"][i], f"{year} property count")
    close(rounded(details["ownedLandAndBuildingWarehousesCount"][i] / kpis["warehousesEndCount"][i] * 100, 1), kpis["ownedWarehouseSharePct"][i], f"{year} owned warehouse share", 0.051)
    close(details["deferredMembershipFeesClosing"][i], balance["deferredMembershipFees"][i], f"{year} deferred fee closing binding")
    if i:
        close(details["deferredMembershipFeesOpening"][i], details["deferredMembershipFeesClosing"][i - 1], f"{year} deferred fee roll-forward")
    lifo_detail = details["lifoChargeAnnual"][i]
    lifo_income = income["lifoChargeOrCredit"][i]
    if lifo_detail is None and lifo_income is None:
        pass
    else:
        close(lifo_detail, lifo_income, f"{year} LIFO charge binding")
    reserve = details["cumulativeLifoReserve"][i]
    fifo = details["fifoEquivalentInventory"][i]
    if reserve is not None and fifo is not None:
        close(balance["inventoryNet"][i] + reserve, fifo, f"{year} FIFO-equivalent inventory")
    else:
        check(reserve is None and fifo is None, f"{year} undisclosed LIFO reserve and FIFO value must both remain null")

close(details["deferredMembershipFeesOpening"][0], 2337, "FY2024 opening deferred fee baseline")
close(sum(item["value"] for item in hf["revenueMix"]), income["revenueTotal"][-1], "FY2026 revenueMix sum", 2.0)
close(hf["revenueMixDenominator"], income["revenueTotal"][-1], "FY2026 revenueMix denominator")
exact(len(hf["revenueMix"]), 5, "revenueMix item count")
check(all(443.0 <= value <= 444.0 for value in kpis["periodEndSharesMillion"]), "Period-end shares are outside the audited range")
close(kpis["periodEndSharesMillion"][1], 443.237, "FY2025 period-end shares", 1e-12)
close(balance["propertyAndEquipmentNet"][-1], 35633, "FY2026 net PPE")
close(income["netSales"][-1], 297247, "FY2026 net sales")

# 5. FY2023 baselines, average-balance turnover, cash cycle and ROE.
base = data["calculationBaselines"]["FY2023"]
for key in ("tradeReceivables", "inventoryNet", "tradePayables", "totalEquity", "revenueTotal"):
    check(finite(base[key]), f"Missing FY2023 baseline {key}")
previous_ar = [base["tradeReceivables"]] + balance["tradeReceivables"][:-1]
previous_inventory = [base["inventoryNet"]] + balance["inventoryNet"][:-1]
previous_ap = [base["tradePayables"]] + balance["tradePayables"][:-1]
previous_equity = [base["totalEquity"]] + balance["totalEquity"][:-1]
for i, year in enumerate(YEARS):
    avg_ar = average(previous_ar[i], balance["tradeReceivables"][i])
    avg_inventory = average(previous_inventory[i], balance["inventoryNet"][i])
    avg_ap = average(previous_ap[i], balance["tradePayables"][i])
    dio = avg_inventory / income["merchandiseCosts"][i] * 365
    dso = avg_ar / income["revenueTotal"][i] * 365
    dpo = avg_ap / income["merchandiseCosts"][i] * 365
    close(rounded(dio, 1), kpis["dioDays"][i], f"{year} DIO", 0.051)
    close(rounded(dso, 1), kpis["dsoDays"][i], f"{year} DSO", 0.051)
    close(rounded(dpo, 1), kpis["dpoDays"][i], f"{year} DPO", 0.051)
    close(rounded(dio + dso - dpo, 1), kpis["cashConversionCycleDays"][i], f"{year} CCC", 0.051)
    roe = income["netProfitIFRS"][i] / average(previous_equity[i], balance["totalEquity"][i]) * 100
    close(rounded(roe, 1), kpis["roePct"][i], f"{year} ROE", 0.051)
check("53-week" in base["source"]["en"] and "2023-09-03" in base["source"]["en"], "FY2023 53-week comparability warning missing")

# 6. Membership, inventory-detail arrays, sources and disclosure limitations.
required_details = {
    "lifoChargeAnnual", "cumulativeLifoReserve", "fifoEquivalentInventory",
    "deferredMembershipFeesOpening", "deferredMembershipFeesClosing", "executiveMemberSalesSharePct",
    "executiveRewardSalesReduction", "kirklandSignatureSalesShareNote", "ownedLandAndBuildingWarehousesCount",
    "leasedWarehousesCount", "postFy2026SpecialDividendNote",
}
exact(set(details), required_details, "membershipAndInventoryDetails field set")
exact(set(field_sources["membershipAndInventoryDetails"]), set(details), "membership detail source field set")
for key, value in details.items():
    if isinstance(value, list):
        numeric_series(value, f"membershipAndInventoryDetails.{key}", allow_null=True)
        check(key in labels, f"Missing membership detail label {key}")
    source = field_sources["membershipAndInventoryDetails"][key]
    if isinstance(source, list):
        exact(len(source), 3, f"membership detail source length {key}")
        for item in source:
            check("p." in item["en"], f"Membership detail source lacks printed page {key}")
    else:
        bilingual(source, f"membership detail source {key}")
        check("p." in source["en"] or "management" in source["en"].lower(), f"Membership note source lacks locator {key}")
check(details["lifoChargeAnnual"][0] is None, "FY2024 unquantified LIFO benefit must remain null")
check(all(value is None for value in details["cumulativeLifoReserve"]), "Undisclosed cumulative LIFO reserves must remain null")
check(all(value is None for value in details["fifoEquivalentInventory"]), "Unavailable FIFO-equivalent inventories must remain null")
check("not disclosed" in details["kirklandSignatureSalesShareNote"]["en"].lower() or "no sales amount" in details["kirklandSignatureSalesShareNote"]["en"].lower(), "Kirkland disclosure limitation missing")
for token in ("30", "13.3", "2026"):
    check(token in details["postFy2026SpecialDividendNote"]["en"], f"Subsequent special-dividend note missing {token}")

# 7. Six independent forensic recomputations and objective traffic lights.
exact(len(data["forensicChecks"]), 6, "forensic check count")
expected_ids = {
    "retail_membership_profit_concentration", "retail_merchandise_margin_discipline",
    "retail_renewal_and_deferred_quality", "retail_ap_inventory_float",
    "retail_fcf_cash_conversion", "retail_sbc_buyback_dilution_check",
}
exact({item["id"] for item in data["forensicChecks"]}, expected_ids, "forensic IDs")
for item in data["forensicChecks"]:
    cid = item["id"]
    metrics = item["metrics"]
    for key, series in metrics.items():
        numeric_series(series, f"forensicChecks.{cid}.metrics.{key}", allow_null=True)
        check(key in labels, f"Missing forensic metric label {cid}.{key}")
    computed = []
    for i in range(3):
        if cid == "retail_membership_profit_concentration":
            close(metrics["membershipFees"][i], income["membershipFees"][i], f"{cid} fee binding {i}")
            close(metrics["operatingProfitEBIT"][i], income["operatingProfitEBIT"][i], f"{cid} EBIT binding {i}")
            value = metrics["membershipFees"][i] / metrics["operatingProfitEBIT"][i] * 100
        elif cid == "retail_merchandise_margin_discipline":
            value = (metrics["netSales"][i] - metrics["merchandiseCosts"][i]) / metrics["netSales"][i] * 100
        elif cid == "retail_renewal_and_deferred_quality":
            value = metrics["worldwideRenewalRatePct"][i]
            close(value, kpis["worldwideRenewalRatePct"][i], f"{cid} renewal binding {i}")
        elif cid == "retail_ap_inventory_float":
            value = metrics["tradePayables"][i] / metrics["inventoryNet"][i] * 100
        elif cid == "retail_fcf_cash_conversion":
            close(metrics["operatingCashFlow_IFRS"][i] - metrics["capexPPE"][i], metrics["freeCashFlow"][i], f"{cid} FCF binding {i}")
            value = metrics["freeCashFlow"][i] / metrics["netProfitIFRS"][i] * 100
        else:
            value = metrics["shareBasedCompensation"][i] / metrics["shareBuybacks"][i] * 100
        computed.append(value)
    for i, value in enumerate(computed):
        close(item["valuesByYear"][i], rounded(value, 1), f"{cid} valuesByYear[{i}]", 0.051)
    close(item["latestValue"], item["valuesByYear"][-1], f"{cid} latestValue", 1e-12)
    exact(item["status"], status_for(item["latestValue"], item["direction"], item["thresholds"]), f"{cid} status")
    check(item["direction"] in {"higher", "lower"}, f"{cid} invalid direction")
    exact(item["unit"], "pct", f"{cid} unit")
    bilingual(item["cpaCommentary"], f"{cid}.cpaCommentary")
    bilingual(item["calculation"], f"{cid}.calculation")
    bilingual(item["source"], f"{cid}.source")
    check_executive_sentence(item["cpaCommentary"], f"{cid}.cpaCommentary")

status_counts = {status: sum(item["status"] == status for item in data["forensicChecks"]) for status in ("green", "yellow", "red")}
exact(status_counts, {"green": 3, "yellow": 2, "red": 1}, "forensic traffic-light counts")

# 8. Behavioral moat structure and executive first-sentence discipline.
exact(len(data["behavioralMoat"]), 3, "behavioral moat card count")
for i, card in enumerate(data["behavioralMoat"]):
    for key in ("title", "psychologyLogic", "financialImpact", "source"):
        bilingual(card[key], f"behavioralMoat[{i}].{key}")
    for key in ("psychologyLogic", "financialImpact"):
        check_executive_sentence(card[key], f"behavioralMoat[{i}].{key}")

# 9. Independent year-end FCFF DCF and complete rationale reconciliation.
a = data["dcfAssumptionsBase"]
exact(a["valuationModel"], "fcff", "valuation model")
exact(a["projectionYears"], 5, "DCF projection years")
for key in ("revenueCagr5YrBasePct", "grossMarginTargetPct", "ebitMarginTargetPct", "effectiveTaxRatePct", "capexPctOfRevenue", "daPctOfRevenue", "nwcChangePctOfRevenueDelta", "waccBasePct", "terminalGrowthPct"):
    check(finite(a[key]), f"Invalid DCF assumption {key}")
check(a["waccBasePct"] > a["terminalGrowthPct"], "WACC must exceed terminal growth")
check(3.5 <= a["ebitMarginTargetPct"] <= 4.8, "Target EBIT margin outside prudent retail range")
base_revenue = income["revenueTotal"][-1]
base_margin = income["operatingMarginPct"][-1]
wacc = a["waccBasePct"] / 100
terminal_growth = a["terminalGrowthPct"] / 100
previous = base_revenue
explicit_pv = 0.0
rows = []
for year in range(1, a["projectionYears"] + 1):
    revenue = base_revenue * (1 + a["revenueCagr5YrBasePct"] / 100) ** year
    margin = base_margin + (a["ebitMarginTargetPct"] - base_margin) * year / a["projectionYears"]
    ebit = revenue * margin / 100
    nopat = ebit * (1 - a["effectiveTaxRatePct"] / 100)
    da = revenue * a["daPctOfRevenue"] / 100
    capex = revenue * a["capexPctOfRevenue"] / 100
    nwc = (revenue - previous) * a["nwcChangePctOfRevenueDelta"] / 100
    fcff = nopat + da - capex - nwc
    discount_factor = 1 / (1 + wacc) ** year
    pv = fcff * discount_factor
    rows.append({"fcff": fcff, "df": discount_factor, "pv": pv})
    explicit_pv += pv
    previous = revenue
terminal_value = rows[-1]["fcff"] * (1 + terminal_growth) / (wacc - terminal_growth)
pv_terminal = terminal_value * rows[-1]["df"]
enterprise_value = explicit_pv + pv_terminal
net_cash = kpis["netCashUsdMillion"][-1]
equity_value = enterprise_value + net_cash
per_share = equity_value / kpis["dilutedSharesMillion"][-1]
scenario_difference = (per_share / meta["latestMarketSnapshot"]["referenceSharePriceHkd"] - 1) * 100
close(explicit_pv, 30244.34472234432, "DCF explicit-period PV", 0.01)
close(pv_terminal, 144009.51994016493, "DCF terminal PV", 0.01)
close(enterprise_value, 174253.86466250924, "DCF enterprise value", 0.01)
close(net_cash, 12533, "DCF net cash", 0.01)
close(equity_value, 186786.86466250924, "DCF equity value", 0.01)
close(per_share, 420.28694175310955, "DCF per-share USD", 0.0001)
close(scenario_difference, -59.88480082532123, "DCF scenario difference", 0.0001)
for lang in ("zh", "en"):
    rationale = a["rationale"][lang]
    check(has_number(rationale, explicit_pv, 1), f"DCF rationale.{lang} missing explicit PV")
    check(has_number(rationale, pv_terminal, 1), f"DCF rationale.{lang} missing terminal PV")
    check(has_number(rationale, enterprise_value, 1), f"DCF rationale.{lang} missing EV")
    check(has_number(rationale, equity_value, 1), f"DCF rationale.{lang} missing equity value")
    check(f"{per_share:.2f}" in rationale, f"DCF rationale.{lang} missing per-share result")
    check("1,047.70" in rationale, f"DCF rationale.{lang} missing reference price")
    check(f"{scenario_difference:.1f}%" in rationale, f"DCF rationale.{lang} missing scenario difference")

# 10. Management credibility, evidence tiers and maturity exclusions.
credibility = data["managementCredibility"]
promises = credibility["promises"]
check(10 <= len(promises) <= 14, f"Promise count {len(promises)} outside 10-14")
exact(len({item["id"] for item in promises}), len(promises), "Promise IDs must be unique")
score_map = {"exceeded": 100, "met": 100, "partial": 50, "missed": 0, "delayed": 0}
scores = []
for promise in promises:
    check(promise["status"] in set(score_map) | {"ongoing", "pending"}, f"Invalid promise status {promise['status']}")
    check(promise["evidenceTier"] == "T1", f"Promise {promise['id']} is not Tier-1")
    for key in ("dateOrReportMade", "executive", "category", "promiseStatement", "targetPeriod", "targetMetric", "actualResult", "sourcePromise", "sourceActual", "verificationNote", "scoringMethod"):
        bilingual(promise[key], f"promise {promise['id']}.{key}")
    check(promise["achievementRatioPct"] is None or finite(promise["achievementRatioPct"]), f"Promise {promise['id']} achievement ratio is invalid")
    if promise["status"] in score_map:
        scores.append(score_map[promise["status"]])
    if "not yet complete" in promise["targetPeriod"]["en"].lower():
        exact(promise["status"], "ongoing", f"Immature promise {promise['id']} must be ongoing")
    for source_key in ("sourcePromise", "sourceActual"):
        text = promise[source_key]["en"]
        check("http" in text or "Form 10-" in text or "release" in text.lower(), f"Promise {promise['id']} {source_key} lacks a source locator")
close(credibility["overallScorePct"], rounded(sum(scores) / len(scores), 1), "Management overall score", 0.051)
check(scores, "No matured management promises")
check(any(promise["status"] == "ongoing" for promise in promises), "No ongoing FY2027 plan is identified")

# 11. Evidence-source integrity and report-to-data audit anchors.
urls = []
evidence_text = []
for i, source in enumerate(data["evidenceSources"]):
    bilingual(source["title"], f"evidenceSources[{i}].title")
    bilingual(source["scope"], f"evidenceSources[{i}].scope")
    url = source["url"]
    check(url.startswith("https://"), f"Non-HTTPS evidence URL {url}")
    check(not re.search(r"(?:utm_|fbclid|gclid)", url, re.I), f"Tracking evidence URL {url}")
    urls.append(url)
    evidence_text.append(source["title"]["en"] + " " + source["scope"]["en"] + " " + url)
exact(len(urls), len(set(urls)), "Evidence URLs must be unique")
for accession in ("000090983224000049", "000090983225000101", "000090983226000093"):
    check(any(accession in url for url in urls), f"Accession URL missing {accession}")
check(any("finance.yahoo.com" in url for url in urls), "Yahoo market URL missing")
joined_evidence = "\n".join(evidence_text)
check("Q1 FY2027" in joined_evidence or "FY2027 Q1" in joined_evidence, "Q1 FY2027 official evidence missing")
check("special dividend" in joined_evidence.lower() and "30" in joined_evidence, "Late-2026 special-dividend official evidence missing")

report = REPORT_PATH.read_text(encoding="utf-8") if REPORT_PATH.is_file() else ""
for token in ("FY2024", "FY2025", "FY2026", "ASC 606", "ASC 842", "LIFO", "420.29", "1,047.70", "59.9%", "3 绿", "2 黄", "1 红", "443.237", "35,633", "297,247"):
    check(token in report, f"Audit report missing key anchor {token}")
for url in urls:
    if "sec.gov/Archives" in url:
        check(url in report, f"Audit report missing official SEC URL {url}")

print(f"COST validation checks: {checks}")
print(f"Bilingual objects: {bilingual_objects}")
print(f"Numeric annual arrays: {numeric_arrays}")
print(f"Forensic status: {status_counts}")
print(f"Management score: {credibility['overallScorePct']:.1f}% ({len(scores)} matured promises)")
print(f"DCF: EV={enterprise_value:,.1f}, net cash={net_cash:,.1f}, equity={equity_value:,.1f}, per share=US${per_share:.2f}")
if errors:
    print(f"FAIL: {len(errors)} error(s)")
    for index, error in enumerate(errors, 1):
        print(f"{index:03d}. {error}")
    raise SystemExit(1)
print(f"PASS: all {checks} COST CPA, schema, bilingual, forensic, credibility and DCF checks passed.")
