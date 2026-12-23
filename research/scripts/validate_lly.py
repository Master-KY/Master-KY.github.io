"""Eli Lilly FY2023-FY2025 independent CPA, bilingual-schema and FCFF validation.

Standard library only. Every financial, forensic, credibility and valuation result
is recomputed from LLY.US.json rather than trusted as stored.
"""
import json
import math
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA_PATH = ROOT / "data" / "companies" / "LLY.US.json"
REPORT_PATH = ROOT / "research" / "raw-notes" / "lilly_pharma_and_audit_report.md"
YEARS = ["FY2023", "FY2024", "FY2025"]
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
    valid = finite(actual) and finite(expected) and math.isclose(actual, expected, rel_tol=0.0, abs_tol=tolerance)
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
        return re.split("。", text, maxsplit=1)[0]
    return re.split(r"(?<=[.!?])\s+", text, maxsplit=1)[0]


# 1. Top-level schema and raw-text hygiene.
required_top = {
    "meta", "historicalFinancials", "pharmaPricingAndPipeline", "nonGaapReconciliation",
    "forensicChecks", "behavioralMoat", "dcfAssumptionsBase", "managementCredibility",
    "fieldSources", "calculationBaselines", "citations", "evidenceSources",
}
check(required_top <= set(data), f"Missing top-level sections: {sorted(required_top - set(data))}")
for forbidden in ("TBD", "TODO", "FIXME"):
    check(forbidden not in raw, f"Raw JSON contains placeholder {forbidden}")
for tracking in ("utm_", "fbclid", "gclid"):
    check(tracking not in raw.lower(), f"Raw JSON contains tracking marker {tracking}")
for phrase in ("大白话", "人话", "兜里", "脑洞", "Cool Stuff"):
    check(phrase not in raw, f"Raw JSON contains prohibited phrase {phrase}")
walk_bilingual(data)
check(bilingual_objects > 500, f"Expected extensive bilingual coverage, got {bilingual_objects}")

meta = data["meta"]
hf = data["historicalFinancials"]
income = hf["incomeStatement"]
balance = hf["balanceSheet"]
cashflow = hf["cashFlow"]
kpis = hf["operationalKPIs"]
labels = hf["customFieldLabels"]
field_sources = data["fieldSources"]
pharma = data["pharmaPricingAndPipeline"]
non_gaap = data["nonGaapReconciliation"]

exact(meta["schemaVersion"], "2.0", "schemaVersion")
exact(meta["ticker"], "LLY.US", "ticker")
exact(meta["accountingStandard"], "US GAAP", "accounting standard")
exact(meta["reportingCurrency"], "USD", "reporting currency")
exact(meta["tradingCurrency"], "USD", "trading currency")
exact(meta["unit"], "USD_Million", "unit")
exact(meta["fiscalYears"], YEARS, "fiscal years")
close(meta["fxRateRmbToHkd"], 1.0, "FX compatibility multiplier", 1e-12)
exact(len(meta["overviewKpis"]), 4, "overview KPI count")
for i, card in enumerate(meta["overviewKpis"]):
    check(isinstance(card["displayValue"], str), f"overviewKpis[{i}] displayValue must be a string")
    check(len(card["displayValue"]) <= 12, f"overviewKpis[{i}] displayValue too long")
    for key in ("label", "note", "source"):
        bilingual(card[key], f"overviewKpis[{i}].{key}")
for key in ("reportPath", "jsonPath", "validatorPath"):
    check(key in meta["auditTrail"], f"Missing auditTrail.{key}")
check(REPORT_PATH.is_file(), "Audit report does not exist")
if REPORT_PATH.is_file():
    report_text = REPORT_PATH.read_text(encoding="utf-8")
    check(len(report_text) > 30000, "Audit report is not sufficiently detailed")
    for heading in ("Core Financial Reconciliation", "Gross-to-Net", "Non-GAAP Reconciliation", "Six CPA Forensic Checks", "FCFF Base Scenario", "Management Commitment Verification"):
        check(heading in report_text, f"Audit report missing section: {heading}")
    for anchor in ("22,966", "6,521", "15,148", "1,314.47"):
        check(anchor in report_text, f"Audit report missing audited anchor: {anchor}")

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

# 2. Financial field sets, finite arrays, labels, order and sources.
required_income = {
    "revenueTotal", "revenueMounjaro", "revenueZepbound", "revenueTirzepatideTotal",
    "revenueVerzenio", "revenueJardiance", "revenueTaltz", "revenueTrulicity", "revenueOtherProducts",
    "revenueCardiometabolic", "revenueOncology", "revenueImmunology", "revenueNeuroscience",
    "revenueOtherTherapeutic", "costOfSales", "grossProfit", "grossMarginPct", "researchAndDevelopmentExp",
    "sgaExp", "operatingProfitBeforeIprd", "acquiredIprdExp", "assetImpairmentAndSpecialCharges",
    "operatingProfitEBIT", "operatingMarginPct", "otherIncomeExpenseNet", "profitBeforeTax",
    "incomeTaxExpense", "netProfitIFRS", "netProfitNonIFRS", "shareBasedCompensation", "depreciationAndAmortization",
}
required_balance = {
    "cashAndEquivalents", "termDepositsAndShortTermInvestments", "tradeReceivables", "inventoryNet",
    "inventoryWorkInProcess", "prepaidExpensesAndOtherCurrentAssets", "propertyAndEquipmentNet",
    "constructionInProgress", "goodwill", "otherIntangiblesNet", "longTermInvestments", "totalAssets",
    "tradePayables", "salesRebatesAndDiscountsAccrual", "shortTermDebt", "longTermDebt", "bankBorrowingsTotal",
    "operatingLeaseLiabilitiesCurrent", "operatingLeaseLiabilitiesNoncurrent", "leaseLiabilitiesTotal_IFRS16",
    "totalLiabilities", "totalEquity",
}
required_cashflow = {
    "operatingCashFlow_IFRS", "capexPPE", "acquiredIprdAndIntangiblesCashOutflow", "freeCashFlow",
    "allInFreeCashFlow", "dividendsPaid", "shareBuybacks", "netDebtIssuance",
}
required_kpis = {
    "tirzepatideRevenueSharePct", "topThreeWholesalersSharePct", "rebateAccrualToRevenuePct",
    "rdAndIprdToRevenuePct", "cipToNetPpePct", "dioDays", "dsoDays", "dpoDays", "cashConversionCycleDays",
    "netDebtUsdMillion", "netDebtToEbitdaX", "periodEndSharesMillion", "dilutedSharesMillion",
    "epsDilutedGaapUsd", "epsDilutedNonGaapUsd", "dpsUsd", "roePct",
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
        allow_null = section_name == "operationalKPIs" and key == "topThreeWholesalersSharePct"
        numeric_series(series, f"{section_name}.{key}", allow_null=allow_null)
        check(key in labels, f"Missing customFieldLabels.{key}")
        sources = field_sources[section_name][key]
        exact(len(sources), 3, f"fieldSources.{section_name}.{key} length")
        for i, source in enumerate(sources):
            bilingual(source, f"fieldSources.{section_name}.{key}[{i}]")
            check("p." in source["en"] or "printed page" in source["en"], f"Missing page locator: {section_name}.{key}[{i}]")

exact(set(hf["tabLabels"]), {"incomeStatement", "balanceSheet", "cashFlow", "operationalKPIs"}, "tab label sections")
required_labels = set(labels)
for _, section, _ in sections:
    required_labels |= set(section)
for item in data["forensicChecks"]:
    required_labels |= set(item["metrics"])
required_labels |= set(data["citations"])
required_labels |= {key for key, value in non_gaap.items() if isinstance(value, list)}
check(required_labels <= set(labels), f"Missing custom labels: {sorted(required_labels - set(labels))}")
for key, value in labels.items():
    bilingual(value, f"customFieldLabels.{key}")

# 3. Market-pulse zero-error contract.
for key in ("cashAndEquivalents", "termDepositsAndShortTermInvestments", "bankBorrowingsTotal", "leaseLiabilitiesTotal_IFRS16"):
    series = balance[key]
    check(len(series) == 3 and all(finite(x) for x in series), f"Market-pulse invalid balance field {key}")
for key in ("revenueTotal", "operatingMarginPct"):
    series = income[key]
    check(len(series) == 3 and all(finite(x) for x in series), f"Market-pulse invalid income field {key}")
close(meta["latestMarketSnapshot"]["dilutedSharesMillion"], kpis["dilutedSharesMillion"][-1], "Snapshot diluted shares", 1e-12)
check(finite(meta["latestMarketSnapshot"]["referenceSharePriceHkd"]), "Reference close is not finite")
check("Yahoo Finance" in meta["latestMarketSnapshot"]["source"]["en"], "Yahoo source missing")
check(re.search(r"2026-\d{2}-\d{2}", meta["latestMarketSnapshot"]["source"]["en"]) is not None, "Snapshot date missing")

# 4. Revenue, income-statement, balance-sheet and cash-flow identities.
product_keys = ("revenueMounjaro", "revenueZepbound", "revenueVerzenio", "revenueJardiance", "revenueTaltz", "revenueTrulicity", "revenueOtherProducts")
therapy_keys = ("revenueCardiometabolic", "revenueOncology", "revenueImmunology", "revenueNeuroscience", "revenueOtherTherapeutic")
for i, year in enumerate(YEARS):
    close(income["revenueMounjaro"][i] + income["revenueZepbound"][i], income["revenueTirzepatideTotal"][i], f"{year} tirzepatide subtotal")
    close(sum(income[key][i] for key in product_keys), income["revenueTotal"][i], f"{year} product revenue sum", 2.0)
    close(sum(income[key][i] for key in therapy_keys), income["revenueTotal"][i], f"{year} therapy revenue sum", 2.0)
    close(income["revenueTotal"][i] - income["costOfSales"][i], income["grossProfit"][i], f"{year} gross profit")
    close(income["grossProfit"][i] - income["researchAndDevelopmentExp"][i] - income["sgaExp"][i], income["operatingProfitBeforeIprd"][i], f"{year} pre-IPR&D operating profit")
    close(income["operatingProfitBeforeIprd"][i] - income["acquiredIprdExp"][i], income["operatingProfitEBIT"][i], f"{year} Core EBIT")
    close(rounded(income["grossProfit"][i] / income["revenueTotal"][i] * 100, 1), income["grossMarginPct"][i], f"{year} gross margin", 0.051)
    close(rounded(income["operatingProfitEBIT"][i] / income["revenueTotal"][i] * 100, 1), income["operatingMarginPct"][i], f"{year} Core EBIT margin", 0.051)
    close(income["operatingProfitEBIT"][i] - income["assetImpairmentAndSpecialCharges"][i] - income["otherIncomeExpenseNet"][i], income["profitBeforeTax"][i], f"{year} pre-tax bridge")
    close(income["profitBeforeTax"][i] - income["incomeTaxExpense"][i], income["netProfitIFRS"][i], f"{year} net income")
    close(balance["shortTermDebt"][i] + balance["longTermDebt"][i], balance["bankBorrowingsTotal"][i], f"{year} total debt")
    close(balance["operatingLeaseLiabilitiesCurrent"][i] + balance["operatingLeaseLiabilitiesNoncurrent"][i], balance["leaseLiabilitiesTotal_IFRS16"][i], f"{year} total lease liabilities")
    close(balance["totalLiabilities"][i] + balance["totalEquity"][i], balance["totalAssets"][i], f"{year} accounting equation")
    close(cashflow["operatingCashFlow_IFRS"][i] - cashflow["capexPPE"][i], cashflow["freeCashFlow"][i], f"{year} free cash flow")
    close(cashflow["freeCashFlow"][i] - cashflow["acquiredIprdAndIntangiblesCashOutflow"][i], cashflow["allInFreeCashFlow"][i], f"{year} all-in free cash flow")
    expected_net_debt = balance["bankBorrowingsTotal"][i] - balance["cashAndEquivalents"][i] - balance["termDepositsAndShortTermInvestments"][i]
    close(kpis["netDebtUsdMillion"][i], expected_net_debt, f"{year} net debt")
    expected_net_cash = balance["cashAndEquivalents"][i] + balance["termDepositsAndShortTermInvestments"][i] - balance["bankBorrowingsTotal"][i] - balance["leaseLiabilitiesTotal_IFRS16"][i]
    close(expected_net_cash, -expected_net_debt - balance["leaseLiabilitiesTotal_IFRS16"][i], f"{year} net-cash bridge")
    close(rounded(income["revenueTirzepatideTotal"][i] / income["revenueTotal"][i] * 100, 1), kpis["tirzepatideRevenueSharePct"][i], f"{year} tirzepatide share", 0.051)
    close(rounded(balance["salesRebatesAndDiscountsAccrual"][i] / income["revenueTotal"][i] * 100, 1), kpis["rebateAccrualToRevenuePct"][i], f"{year} rebate accrual ratio", 0.051)
    close(rounded((income["researchAndDevelopmentExp"][i] + income["acquiredIprdExp"][i]) / income["revenueTotal"][i] * 100, 1), kpis["rdAndIprdToRevenuePct"][i], f"{year} R&D and IPR&D ratio", 0.051)
    close(rounded(balance["constructionInProgress"][i] / balance["propertyAndEquipmentNet"][i] * 100, 1), kpis["cipToNetPpePct"][i], f"{year} CIP ratio", 0.051)
    close(rounded(kpis["netDebtUsdMillion"][i] / (income["operatingProfitEBIT"][i] + income["depreciationAndAmortization"][i]), 2), kpis["netDebtToEbitdaX"][i], f"{year} leverage", 0.0051)
close(sum(item["value"] for item in hf["revenueMix"]), income["revenueTotal"][-1], "FY2025 revenueMix sum", 2.0)
exact(len(hf["revenueMix"]), 7, "revenueMix item count")
# Direct anchors prevent the Note 7 comparative columns from being reversed.
exact(balance["termDepositsAndShortTermInvestments"], [109.1, 155, 105], "Note 7 short-term investment year order")
exact(income["revenueMounjaro"][-1], 22966, "FY2025 Mounjaro official component sum")
exact(balance["otherIntangiblesNet"][-1], 6521, "FY2025 other intangibles official balance")

# 5. Non-GAAP annual reconciliation.
for key, series in non_gaap.items():
    if isinstance(series, list):
        numeric_series(series, f"nonGaapReconciliation.{key}")
        check(key in labels, f"Missing Non-GAAP label {key}")
        check(key in field_sources["nonGaapReconciliation"], f"Missing Non-GAAP source {key}")
non_gaap_adjustments = [key for key in non_gaap if key.startswith("adj") and key != "adjIncomeTaxEffects" and isinstance(non_gaap[key], list)]
for i, year in enumerate(YEARS):
    close(non_gaap["preTaxAdjustmentsTotal"][i], sum(non_gaap[key][i] for key in non_gaap_adjustments), f"{year} pre-tax Non-GAAP adjustments")
    result = non_gaap["gaapNetIncome"][i] + non_gaap["preTaxAdjustmentsTotal"][i] + non_gaap["adjIncomeTaxEffects"][i]
    close(result, non_gaap["nonGaapNetIncome"][i], f"{year} GAAP-to-Non-GAAP net income")
    # FY2023 is 5,240.4 in the earnings release and 5,240 in the rounded 10-K comparative.
    close(non_gaap["gaapNetIncome"][i], income["netProfitIFRS"][i], f"{year} Non-GAAP bridge GAAP opening", 0.411)
    close(non_gaap["nonGaapNetIncome"][i], income["netProfitNonIFRS"][i], f"{year} Non-GAAP bridge closing")

# 6. FY2022 baselines, turnover days and ROE.
base = data["calculationBaselines"]["FY2022"]
for key in ("tradeReceivables", "inventoryNet", "tradePayables", "totalEquity", "revenueTotal"):
    check(finite(base[key]), f"Missing FY2022 baseline {key}")
bilingual(base["source"], "calculationBaselines.FY2022.source")
previous_ar = [base["tradeReceivables"]] + balance["tradeReceivables"][:-1]
previous_inventory = [base["inventoryNet"]] + balance["inventoryNet"][:-1]
previous_ap = [base["tradePayables"]] + balance["tradePayables"][:-1]
previous_equity = [base["totalEquity"]] + balance["totalEquity"][:-1]
for i, year in enumerate(YEARS):
    dio = average(previous_inventory[i], balance["inventoryNet"][i]) / income["costOfSales"][i] * 365
    dso = average(previous_ar[i], balance["tradeReceivables"][i]) / income["revenueTotal"][i] * 365
    dpo = average(previous_ap[i], balance["tradePayables"][i]) / income["costOfSales"][i] * 365
    close(rounded(dio, 1), kpis["dioDays"][i], f"{year} DIO", 0.051)
    close(rounded(dso, 1), kpis["dsoDays"][i], f"{year} DSO", 0.051)
    close(rounded(dpo, 1), kpis["dpoDays"][i], f"{year} DPO", 0.051)
    close(rounded(dio + dso - dpo, 1), kpis["cashConversionCycleDays"][i], f"{year} CCC", 0.051)
    roe = income["netProfitIFRS"][i] / average(previous_equity[i], balance["totalEquity"][i]) * 100
    close(rounded(roe, 1), kpis["roePct"][i], f"{year} ROE", 0.051)

# 7. Pharmaceutical pricing, wholesalers, patents and capacity evidence.
wholesalers = pharma["wholesalers"]
exact(set(wholesalers), {"mcKesson", "cencora", "cardinalHealth"}, "wholesaler field set")
for key, item in wholesalers.items():
    numeric_series(item["revenueSharePct"], f"wholesalers.{key}.revenueSharePct", allow_null=True)
    bilingual(item["name"], f"wholesalers.{key}.name")
    for i, source in enumerate(item["source"]):
        bilingual(source, f"wholesalers.{key}.source[{i}]")
for i, year in enumerate(YEARS):
    values = [wholesalers[key]["revenueSharePct"][i] for key in wholesalers]
    if all(value is None for value in values):
        check(kpis["topThreeWholesalersSharePct"][i] is None, f"{year} undisclosed wholesaler share must remain null")
    else:
        close(sum(values), kpis["topThreeWholesalersSharePct"][i], f"{year} top-three wholesaler share")
range_disclosure = pharma["wholesalerDisclosure"]
for key in ("eachWholesalerMinimumPct", "eachWholesalerMaximumPct", "combinedImpliedMinimumPct", "combinedImpliedMaximumPct"):
    numeric_series(range_disclosure[key], f"wholesalerDisclosure.{key}")
for i, year in enumerate(YEARS):
    close(range_disclosure["combinedImpliedMinimumPct"][i], 3 * range_disclosure["eachWholesalerMinimumPct"][i], f"{year} implied combined minimum")
    close(range_disclosure["combinedImpliedMaximumPct"][i], 3 * range_disclosure["eachWholesalerMaximumPct"][i], f"{year} implied combined maximum")
bilingual(range_disclosure["note"], "wholesalerDisclosure.note")
rollforward = pharma["rebateRollforward"]
for key in ("openingBalance", "reductionOfNetSales", "cashPayments", "closingBalance", "fivePercentLiabilityChangeRevenueSensitivity", "approximateUsShareOfLiabilityPct"):
    numeric_series(rollforward[key], f"rebateRollforward.{key}")
for i, year in enumerate(YEARS):
    calculated_closing = rollforward["openingBalance"][i] + rollforward["reductionOfNetSales"][i] + rollforward["cashPayments"][i]
    close(rollforward["closingBalance"][i], calculated_closing, f"{year} significant-US rebate roll-forward", 1.011)
check(len(pharma["patentExpiries"]) >= 5, "Patent table must cover at least five products")
for i, item in enumerate(pharma["patentExpiries"]):
    bilingual(item["product"], f"patentExpiries[{i}].product")
    bilingual(item["source"], f"patentExpiries[{i}].source")
check(len(pharma["capacityProjects"]) >= 3, "At least three capacity projects required")

# 8. Six independent forensic recomputations and objective traffic lights.
exact(len(data["forensicChecks"]), 6, "forensic check count")
expected_ids = {
    "pharma_single_molecule_concentration", "pharma_gtn_rebate_accrual_ratio", "pharma_acquired_iprd_drag",
    "pharma_fcf_cash_conversion", "pharma_cip_manufacturing_overhang", "pharma_wholesaler_and_leverage_check",
}
exact({item["id"] for item in data["forensicChecks"]}, expected_ids, "forensic IDs")
for item in data["forensicChecks"]:
    cid = item["id"]
    metrics = item["metrics"]
    for key, series in metrics.items():
        numeric_series(series, f"forensicChecks.{cid}.metrics.{key}", allow_null=key == "topThreeWholesalersSharePct")
        check(key in labels, f"Missing forensic metric label {cid}.{key}")
    computed = []
    for i in range(3):
        if cid == "pharma_single_molecule_concentration":
            value = metrics["revenueTirzepatideTotal"][i] / metrics["revenueTotal"][i] * 100
        elif cid == "pharma_gtn_rebate_accrual_ratio":
            value = metrics["salesRebatesAndDiscountsAccrual"][i] / metrics["revenueTotal"][i] * 100
        elif cid == "pharma_acquired_iprd_drag":
            value = metrics["acquiredIprdExp"][i] / (metrics["profitBeforeTax"][i] + metrics["acquiredIprdExp"][i]) * 100
        elif cid == "pharma_fcf_cash_conversion":
            value = (metrics["operatingCashFlow_IFRS"][i] - metrics["capexPPE"][i]) / metrics["netProfitIFRS"][i] * 100
            close(metrics["operatingCashFlow_IFRS"][i] - metrics["capexPPE"][i] - metrics["acquiredIprdAndIntangiblesCashOutflow"][i], metrics["allInFreeCashFlow"][i], f"{cid} all-in FCF {i}")
        elif cid == "pharma_cip_manufacturing_overhang":
            value = metrics["constructionInProgress"][i] / metrics["propertyAndEquipmentNet"][i] * 100
        else:
            value = metrics["netDebtUsdMillion"][i] / (metrics["operatingProfitEBIT"][i] + metrics["depreciationAndAmortization"][i])
            close(metrics["dividendsPaid"][i] + metrics["shareBuybacks"][i], metrics["shareholderReturnsTotal"][i], f"{cid} shareholder returns {i}")
        computed.append(value)
    for i, value in enumerate(computed):
        close(item["valuesByYear"][i], rounded(value, 2), f"{cid} valuesByYear[{i}]", 0.0051)
    close(item["latestValue"], item["valuesByYear"][-1], f"{cid} latestValue", 1e-12)
    exact(item["status"], status_for(item["latestValue"], item["direction"], item["thresholds"]), f"{cid} status")
    check(item["direction"] in {"higher", "lower"}, f"{cid} invalid direction")
    check(item["unit"] in {"pct", "x"}, f"{cid} invalid unit")
    for key in ("name", "calculation", "cpaCommentary", "source"):
        bilingual(item[key], f"{cid}.{key}")
    for lang, minimum, maximum in (("zh", 22, 45), ("en", 15, 28)):
        sentence = first_sentence(item["cpaCommentary"][lang], lang)
        measure = len(sentence) if lang == "zh" else len(sentence.split())
        check(minimum <= measure <= maximum, f"{cid} first-sentence {lang} length {measure}")

status_counts = {status: sum(item["status"] == status for item in data["forensicChecks"]) for status in ("green", "yellow", "red")}

# 9. Behavioral moat structure and executive-first sentences.
exact(len(data["behavioralMoat"]), 3, "behavioral moat card count")
for i, card in enumerate(data["behavioralMoat"]):
    for key in ("title", "psychologyLogic", "financialImpact", "source"):
        bilingual(card[key], f"behavioralMoat[{i}].{key}")
    for key in ("psychologyLogic", "financialImpact"):
        for lang, minimum, maximum in (("zh", 22, 45), ("en", 15, 28)):
            sentence = first_sentence(card[key][lang], lang)
            measure = len(sentence) if lang == "zh" else len(sentence.split())
            check(minimum <= measure <= maximum, f"behavioralMoat[{i}].{key} first-sentence {lang} length {measure}")

# 10. Independent year-end FCFF DCF and rationale reconciliation.
a = data["dcfAssumptionsBase"]
exact(a["valuationModel"], "fcff", "valuation model")
exact(a["projectionYears"], 5, "DCF projection years")
assumption_ranges = {
    "revenueCagr5YrBasePct": (12.0, 16.0), "grossMarginTargetPct": (80.0, 83.0),
    "ebitMarginTargetPct": (40.0, 45.0), "effectiveTaxRatePct": (18.0, 20.0),
    "capexPctOfRevenue": (8.5, 11.5), "daPctOfRevenue": (3.5, 5.0),
    "nwcChangePctOfRevenueDelta": (8.0, 15.0), "waccBasePct": (8.5, 9.5),
    "terminalGrowthPct": (3.0, 3.5),
}
for key, bounds in assumption_ranges.items():
    check(finite(a[key]) and bounds[0] <= a[key] <= bounds[1], f"Invalid DCF assumption {key}")
check(a["waccBasePct"] > a["terminalGrowthPct"], "WACC must exceed terminal growth")
exact(a["comparableMultiples"]["targetPERange"], [22.0, 32.0], "target PE range")
exact(a["comparableMultiples"]["targetEvEbitdaRange"], [17.0, 25.0], "target EV/EBITDA range")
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
net_cash = -kpis["netDebtUsdMillion"][-1] - balance["leaseLiabilitiesTotal_IFRS16"][-1]
equity_value = enterprise_value + net_cash
per_share = equity_value / kpis["dilutedSharesMillion"][-1]
reference_price = meta["latestMarketSnapshot"]["referenceSharePriceHkd"]
scenario_difference = (per_share / reference_price - 1) * 100
for lang in ("zh", "en"):
    rationale = a["rationale"][lang]
    check(has_number(rationale, explicit_pv, 1), f"DCF rationale.{lang} missing explicit PV")
    check(has_number(rationale, pv_terminal, 1), f"DCF rationale.{lang} missing terminal PV")
    check(has_number(rationale, enterprise_value, 1), f"DCF rationale.{lang} missing EV")
    check(has_number(rationale, equity_value, 1), f"DCF rationale.{lang} missing equity value")
    check(f"{per_share:.2f}" in rationale, f"DCF rationale.{lang} missing per-share result")
    check(f"{reference_price:.2f}" in rationale, f"DCF rationale.{lang} missing reference price")
    check(f"{scenario_difference:.1f}" in rationale, f"DCF rationale.{lang} missing scenario difference")

# 11. Management credibility scoring and maturity rules.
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
    if promise["status"] in score_map:
        scores.append(score_map[promise["status"]])
    if promise["targetPeriod"]["en"] == "FY2026":
        check(promise["status"] in {"ongoing", "pending"}, f"FY2026 promise {promise['id']} must remain open")
check(scores, "No matured management promises")
close(credibility["overallScorePct"], rounded(sum(scores) / len(scores), 1), "Management overall score", 0.051)

# 12. Evidence-source integrity and source coverage.
urls = []
for i, source in enumerate(data["evidenceSources"]):
    bilingual(source["title"], f"evidenceSources[{i}].title")
    bilingual(source["scope"], f"evidenceSources[{i}].scope")
    url = source["url"]
    check(url.startswith("https://"), f"Non-HTTPS evidence URL {url}")
    check(not re.search(r"(?:utm_|fbclid|gclid)", url, re.I), f"Tracking evidence URL {url}")
    urls.append(url)
exact(len(urls), len(set(urls)), "Evidence URLs must be unique")
for accession in ("000005947826000013", "000005947825000067", "000005947824000065"):
    check(any(accession in url for url in urls), f"SEC accession URL missing: {accession}")
check(any("finance.yahoo.com" in url for url in urls), "Yahoo market URL missing")
for key, sources in field_sources["nonGaapReconciliation"].items():
    exact(len(sources), 3, f"nonGaapReconciliation.{key} source length")
    for i, source in enumerate(sources):
        bilingual(source, f"nonGaapReconciliation.{key} source {i}")

print(f"LLY validation checks: {checks}")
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
print(f"PASS: all {checks} LLY CPA, schema, bilingual, forensic, credibility and DCF checks passed.")
