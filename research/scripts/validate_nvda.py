"""NVIDIA FY2024-FY2026 independent CPA, bilingual-schema and FCFF validation.

Standard library only. Every financial, forensic, credibility and valuation result
is recomputed from the delivered NVDA.US.json rather than trusted as stored.
"""
import json
import math
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA_PATH = ROOT / "data" / "companies" / "NVDA.US.json"
REPORT_PATH = ROOT / "research" / "raw-notes" / "nvidia_ai_compute_and_audit_report.md"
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


# 1. Top-level schema and raw-text hygiene.
required_top = {
    "meta", "historicalFinancials", "strategicInvestmentsAndCommitments", "nonGaapReconciliation",
    "customerAndGeoConcentration", "forensicChecks", "behavioralMoat", "dcfAssumptionsBase",
    "managementCredibility", "fieldSources", "calculationBaselines", "citations", "evidenceSources",
}
check(required_top <= set(data), f"Missing top-level sections: {sorted(required_top - set(data))}")
for forbidden in ("TBD", "TODO", "FIXME"):
    check(forbidden not in raw, f"Raw JSON contains placeholder {forbidden}")
for tracking in ("utm_", "fbclid", "gclid"):
    check(tracking not in raw.lower(), f"Raw JSON contains tracking marker {tracking}")
walk_bilingual(data)
check(bilingual_objects > 700, f"Expected extensive bilingual coverage, got {bilingual_objects}")

meta = data["meta"]
hf = data["historicalFinancials"]
income = hf["incomeStatement"]
balance = hf["balanceSheet"]
cashflow = hf["cashFlow"]
kpis = hf["operationalKPIs"]
labels = hf["customFieldLabels"]
field_sources = data["fieldSources"]
strategic = data["strategicInvestmentsAndCommitments"]
non_gaap = data["nonGaapReconciliation"]
customer_geo = data["customerAndGeoConcentration"]

exact(meta["schemaVersion"], "2.0", "schemaVersion")
exact(meta["ticker"], "NVDA.US", "ticker")
exact(meta["accountingStandard"], "US GAAP", "accounting standard")
exact(meta["reportingCurrency"], "USD", "reporting currency")
exact(meta["tradingCurrency"], "USD", "trading currency")
exact(meta["unit"], "USD_Million", "unit")
exact(meta["fiscalYears"], YEARS, "fiscal years")
close(meta["fxRateRmbToHkd"], 1.0, "FX compatibility multiplier", 1e-12)
exact(len(meta["overviewKpis"]), 4, "overview KPI count")
for i, card in enumerate(meta["overviewKpis"]):
    check(len(card["displayValue"]) <= 12, f"overviewKpis[{i}] displayValue too long")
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

# 2. Financial field sets, finite arrays, labels, order and sources.
required_income = {
    "revenueTotal", "revenueDataCenter", "revenueDataCenterCompute", "revenueDataCenterNetworking",
    "revenueGaming", "revenueProViz", "revenueAutomotive", "revenueOemAndOther",
    "revenueComputeAndNetworkingSegment", "revenueGraphicsSegment",
    "operatingProfitComputeAndNetworkingSegment", "operatingProfitGraphicsSegment", "operatingProfitAllOther",
    "costOfSales", "grossProfit", "grossMarginPct", "grossMarginNonGaapPct",
    "inventoryAndPurchaseObligationProvisions", "researchAndDevelopmentExp", "sgaExp", "operatingExpensesTotal",
    "operatingProfitEBIT", "operatingMarginPct", "operatingProfitNonGaap", "interestIncome", "interestExpense",
    "otherIncomeExpenseNet", "totalOtherIncomeNet", "profitBeforeTax", "incomeTaxExpense", "netProfitIFRS",
    "netProfitNonIFRS", "shareBasedCompensation", "depreciationAndAmortization",
}
required_balance = {
    "cashAndEquivalents", "termDepositsAndShortTermInvestments", "tradeReceivables", "inventoryNet",
    "prepaidExpensesAndOtherCurrentAssets", "propertyAndEquipmentNet", "operatingLeaseAssets",
    "nonMarketableEquitySecurities", "goodwillAndIntangiblesNet", "totalAssets", "tradePayables",
    "accruedAndOtherCurrentLiabilities", "shortTermDebt", "longTermDebt", "bankBorrowingsTotal",
    "operatingLeaseLiabilitiesCurrent", "operatingLeaseLiabilitiesNoncurrent", "leaseLiabilitiesTotal_IFRS16",
    "totalLiabilities", "totalEquity",
}
required_cashflow = {
    "operatingCashFlow_IFRS", "capexPPE", "principalPaymentsOnPpeAndIntangibles", "freeCashFlow",
    "sbcAdjustedFcf", "dividendsPaid", "shareBuybacks",
}
required_kpis = {
    "dataCenterRevenueSharePct", "topDirectCustomersCombinedSharePct", "topDirectCustomerSharePct",
    "supplyCommitmentsTotalUsdMillion", "cloudServiceAgreementsUsdMillion", "dioDays", "dsoDays", "dpoDays",
    "cashConversionCycleDays", "rdToRevenuePct", "sbcToRevenuePct", "sbcToBuybacksPct", "netCashUsdMillion",
    "periodEndSharesMillion", "dilutedSharesMillion", "epsDilutedGaapUsd", "epsDilutedNonGaapUsd", "dpsUsd", "roePct",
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
        numeric_series(series, f"{section_name}.{key}")
        check(key in labels, f"Missing customFieldLabels.{key}")
        sources = field_sources[section_name][key]
        exact(len(sources), 3, f"fieldSources.{section_name}.{key} length")
        for i, source in enumerate(sources):
            bilingual(source, f"fieldSources.{section_name}.{key}[{i}]")
            check("p." in source["en"] or "printed pages" in source["en"], f"Missing page locator: {section_name}.{key}[{i}]")

for section_name in hf["tabLabels"]:
    check(section_name in dict((name, section) for name, section, _ in sections), f"Unexpected tab {section_name}")
exact(set(hf["tabLabels"]), {"incomeStatement", "balanceSheet", "cashFlow", "operationalKPIs"}, "tab label sections")
for key in data["citations"]:
    check(key in labels, f"Citation key {key} lacks a custom field label")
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
close(meta["latestMarketSnapshot"]["referenceSharePriceHkd"], 123.28, "Reference close", 1e-12)
check("2026-12-16" in meta["latestMarketSnapshot"]["source"]["en"], "Snapshot date missing")

# 4. Revenue, income-statement, balance-sheet and cash-flow identities.
for i, year in enumerate(YEARS):
    market_sum = sum(income[key][i] for key in ("revenueDataCenter", "revenueGaming", "revenueProViz", "revenueAutomotive", "revenueOemAndOther"))
    close(market_sum, income["revenueTotal"][i], f"{year} specialized-market revenue sum", 2.0)
    close(income["revenueDataCenterCompute"][i] + income["revenueDataCenterNetworking"][i], income["revenueDataCenter"][i], f"{year} Data Center split")
    close(income["revenueComputeAndNetworkingSegment"][i] + income["revenueGraphicsSegment"][i], income["revenueTotal"][i], f"{year} reportable-segment revenue")
    close(income["operatingProfitComputeAndNetworkingSegment"][i] + income["operatingProfitGraphicsSegment"][i] + income["operatingProfitAllOther"][i], income["operatingProfitEBIT"][i], f"{year} segment-to-GAAP EBIT bridge")
    close(income["revenueTotal"][i] - income["costOfSales"][i], income["grossProfit"][i], f"{year} gross profit")
    close(income["grossProfit"][i] - income["researchAndDevelopmentExp"][i] - income["sgaExp"][i], income["operatingProfitEBIT"][i], f"{year} GAAP EBIT")
    close(income["researchAndDevelopmentExp"][i] + income["sgaExp"][i], income["operatingExpensesTotal"][i], f"{year} operating expenses")
    close(rounded(income["grossProfit"][i] / income["revenueTotal"][i] * 100, 1), income["grossMarginPct"][i], f"{year} GAAP gross margin", 0.051)
    close(rounded(income["operatingProfitEBIT"][i] / income["revenueTotal"][i] * 100, 1), income["operatingMarginPct"][i], f"{year} GAAP EBIT margin", 0.051)
    close(income["operatingProfitEBIT"][i] + income["interestIncome"][i] - income["interestExpense"][i] + income["otherIncomeExpenseNet"][i], income["profitBeforeTax"][i], f"{year} pre-tax bridge")
    close(income["interestIncome"][i] - income["interestExpense"][i] + income["otherIncomeExpenseNet"][i], income["totalOtherIncomeNet"][i], f"{year} other income bridge")
    close(income["profitBeforeTax"][i] - income["incomeTaxExpense"][i], income["netProfitIFRS"][i], f"{year} net income")
    close(balance["shortTermDebt"][i] + balance["longTermDebt"][i], balance["bankBorrowingsTotal"][i], f"{year} total debt")
    close(balance["operatingLeaseLiabilitiesCurrent"][i] + balance["operatingLeaseLiabilitiesNoncurrent"][i], balance["leaseLiabilitiesTotal_IFRS16"][i], f"{year} total lease liabilities")
    close(balance["totalLiabilities"][i] + balance["totalEquity"][i], balance["totalAssets"][i], f"{year} accounting equation")
    close(cashflow["operatingCashFlow_IFRS"][i] - cashflow["capexPPE"][i] - cashflow["principalPaymentsOnPpeAndIntangibles"][i], cashflow["freeCashFlow"][i], f"{year} official FCF")
    close(cashflow["freeCashFlow"][i] - income["shareBasedCompensation"][i], cashflow["sbcAdjustedFcf"][i], f"{year} SBC-adjusted FCF")
    expected_net_cash = balance["cashAndEquivalents"][i] + balance["termDepositsAndShortTermInvestments"][i] - balance["bankBorrowingsTotal"][i] - balance["leaseLiabilitiesTotal_IFRS16"][i]
    close(kpis["netCashUsdMillion"][i], expected_net_cash, f"{year} net cash")
    close(rounded(income["revenueDataCenter"][i] / income["revenueTotal"][i] * 100, 1), kpis["dataCenterRevenueSharePct"][i], f"{year} Data Center share", 0.051)
    close(rounded(income["researchAndDevelopmentExp"][i] / income["revenueTotal"][i] * 100, 1), kpis["rdToRevenuePct"][i], f"{year} R&D ratio", 0.051)
    close(rounded(income["shareBasedCompensation"][i] / income["revenueTotal"][i] * 100, 1), kpis["sbcToRevenuePct"][i], f"{year} SBC revenue ratio", 0.051)
    close(rounded(income["shareBasedCompensation"][i] / cashflow["shareBuybacks"][i] * 100, 1), kpis["sbcToBuybacksPct"][i], f"{year} SBC buyback ratio", 0.051)

close(sum(item["value"] for item in hf["revenueMix"]), income["revenueTotal"][-1], "FY2026 revenueMix sum", 2.0)
exact(len(hf["revenueMix"]), 5, "revenueMix item count")
check(all(24000 <= value <= 25000 for value in kpis["dilutedSharesMillion"]), "Diluted shares are not split-adjusted")
check(all(24000 <= value <= 25000 for value in kpis["periodEndSharesMillion"]), "Period-end shares are not split-adjusted")

# 5. Non-GAAP annual reconciliation.
for key, series in non_gaap.items():
    if isinstance(series, list):
        numeric_series(series, f"nonGaapReconciliation.{key}")
        check(key in labels, f"Missing Non-GAAP label {key}")
        check(key in field_sources["nonGaapReconciliation"], f"Missing Non-GAAP source {key}")
for i, year in enumerate(YEARS):
    pre_tax = sum(non_gaap[key][i] for key in ("adjStockBasedCompensation", "adjAcquisitionRelatedAndOtherCosts", "adjOtherOperating", "adjOtherGainsLossesInvestments", "adjOtherNonOperating"))
    close(non_gaap["preTaxAdjustmentsTotal"][i], pre_tax, f"{year} pre-tax Non-GAAP adjustments")
    result = non_gaap["gaapNetIncome"][i] + pre_tax + non_gaap["adjIncomeTaxImpact"][i] + non_gaap["adjObbbaTaxExpense"][i]
    close(result, non_gaap["nonGaapNetIncome"][i], f"{year} GAAP-to-Non-GAAP net income")
    close(non_gaap["gaapNetIncome"][i], income["netProfitIFRS"][i], f"{year} Non-GAAP bridge GAAP opening")
    close(non_gaap["nonGaapNetIncome"][i], income["netProfitNonIFRS"][i], f"{year} Non-GAAP bridge closing")
    close(non_gaap["adjStockBasedCompensation"][i], income["shareBasedCompensation"][i], f"{year} Non-GAAP SBC")
check("Q1 FY2027" in non_gaap["accountingPolicyChangeNote"]["en"], "SBC policy change missing")

# 6. FY2023 baselines, turnover days, growth and ROE.
base = data["calculationBaselines"]["FY2023"]
for key in ("tradeReceivables", "inventoryNet", "tradePayables", "totalEquity", "revenueTotal"):
    check(finite(base[key]), f"Missing FY2023 baseline {key}")
previous_ar = [base["tradeReceivables"]] + balance["tradeReceivables"][:-1]
previous_inventory = [base["inventoryNet"]] + balance["inventoryNet"][:-1]
previous_ap = [base["tradePayables"]] + balance["tradePayables"][:-1]
previous_equity = [base["totalEquity"]] + balance["totalEquity"][:-1]
previous_revenue = [base["revenueTotal"]] + income["revenueTotal"][:-1]
for i, year in enumerate(YEARS):
    avg_ar = average(previous_ar[i], balance["tradeReceivables"][i])
    avg_inventory = average(previous_inventory[i], balance["inventoryNet"][i])
    avg_ap = average(previous_ap[i], balance["tradePayables"][i])
    dio = avg_inventory / income["costOfSales"][i] * 365
    dso = avg_ar / income["revenueTotal"][i] * 365
    dpo = avg_ap / income["costOfSales"][i] * 365
    close(rounded(dio, 1), kpis["dioDays"][i], f"{year} DIO", 0.051)
    close(rounded(dso, 1), kpis["dsoDays"][i], f"{year} DSO", 0.051)
    close(rounded(dpo, 1), kpis["dpoDays"][i], f"{year} DPO", 0.051)
    close(rounded(dio + dso - dpo, 1), kpis["cashConversionCycleDays"][i], f"{year} CCC", 0.051)
    roe = income["netProfitIFRS"][i] / average(previous_equity[i], balance["totalEquity"][i]) * 100
    close(rounded(roe, 1), kpis["roePct"][i], f"{year} ROE", 0.051)

# 7. Strategic investments, commitments and geographic evidence.
for key, series in strategic.items():
    if isinstance(series, list):
        numeric_series(series, f"strategicInvestmentsAndCommitments.{key}", allow_null=True)
        check(key in labels, f"Missing strategic label {key}")
        check(key in field_sources["strategicInvestmentsAndCommitments"], f"Missing strategic source {key}")
for i, year in enumerate(YEARS):
    close(strategic["marketableSecuritiesReported"][i], balance["termDepositsAndShortTermInvestments"][i], f"{year} reported marketable securities")
    close(strategic["publiclyHeldEquityWithinMarketableSecurities"][i] + strategic["publiclyHeldEquityWithinOtherAssets"][i], strategic["publiclyHeldEquitySecurities"][i], f"{year} listed-equity total")
    close(strategic["marketableSecuritiesReported"][i] - strategic["publiclyHeldEquityWithinMarketableSecurities"][i], strategic["marketableSecuritiesDebtOnly"][i], f"{year} debt-only marketable securities")
    close(kpis["netCashUsdMillion"][i] - strategic["publiclyHeldEquityWithinMarketableSecurities"][i], strategic["netCashExPublicEquityUsdMillion"][i], f"{year} ex-public-equity net cash")
    close(strategic["supplyAndPurchaseObligations"][i], kpis["supplyCommitmentsTotalUsdMillion"][i], f"{year} supply commitment detail")
    close(strategic["multiYearCloudServiceAgreements"][i], kpis["cloudServiceAgreementsUsdMillion"][i], f"{year} cloud commitment detail")
    close(strategic["nonMarketableEquitySecurities"][i], balance["nonMarketableEquitySecurities"][i], f"{year} private-equity detail")
    close(customer_geo["topDirectCustomersCombinedSharePct"][i], kpis["topDirectCustomersCombinedSharePct"][i], f"{year} customer-concentration detail")
    shares = [item["revenueSharePct"] for item in customer_geo["directCustomersRevenueAtLeast10Pct"][year]["customers"]]
    close(sum(shares), customer_geo["directCustomersRevenueAtLeast10Pct"][year]["combinedSharePct"], f"{year} direct-customer sum")
    ar = customer_geo["periodEndAccountsReceivableAtLeast10Pct"][year]
    close(sum(ar["customerSharesPct"]), ar["combinedSharePct"], f"{year} receivables-customer sum")
    close(max(shares), kpis["topDirectCustomerSharePct"][i], f"{year} largest direct customer")

for group_name in ("billingLocationRevenue", "customerHeadquartersRevenue"):
    group = customer_geo[group_name]
    for key, series in group.items():
        if isinstance(series, list):
            numeric_series(series, f"customerAndGeoConcentration.{group_name}.{key}", allow_null=True)
    for i in range(2 if group_name == "billingLocationRevenue" else 3):
        component_keys = [key for key in group if key not in {"totalRevenue", "source"}]
        close(sum(group[key][i] for key in component_keys), group["totalRevenue"][i], f"{group_name} geographic sum {i}")
check(customer_geo["billingLocationRevenue"]["singapore"][2] is None, "FY2026 Singapore billing must remain null")
check("less than 2%" in customer_geo["singaporeBillingFootnote"]["en"] or "below 2%" in customer_geo["singaporeBillingFootnote"]["en"], "Singapore shipment footnote missing")

# 8. Six independent forensic recomputations and label coverage.
exact(len(data["forensicChecks"]), 6, "forensic check count")
expected_ids = {
    "semi_supply_commitment_overhang", "semi_customer_concentration", "semi_inventory_provision_drag",
    "semi_sbc_adjusted_cash_conversion", "semi_receivables_dso_quality", "semi_cloud_and_equity_exposure",
}
exact({item["id"] for item in data["forensicChecks"]}, expected_ids, "forensic IDs")
for item in data["forensicChecks"]:
    cid = item["id"]
    metrics = item["metrics"]
    for key, series in metrics.items():
        numeric_series(series, f"forensicChecks.{cid}.metrics.{key}")
        check(key in labels, f"Missing forensic metric label {cid}.{key}")
    computed = []
    for i in range(3):
        if cid == "semi_supply_commitment_overhang":
            value = metrics["supplyAndPurchaseObligations"][i] / metrics["costOfSales"][i]
            close(metrics["costOfSales"][i], income["costOfSales"][i], f"{cid} cost binding {i}")
        elif cid == "semi_customer_concentration":
            value = metrics["topDirectCustomersCombinedSharePct"][i]
            close(value, kpis["topDirectCustomersCombinedSharePct"][i], f"{cid} concentration binding {i}")
        elif cid == "semi_inventory_provision_drag":
            value = metrics["inventoryAndPurchaseObligationProvisions"][i] / metrics["revenueTotal"][i] * 100
        elif cid == "semi_sbc_adjusted_cash_conversion":
            close(metrics["freeCashFlow"][i] - metrics["shareBasedCompensation"][i], metrics["sbcAdjustedFcf"][i], f"{cid} adjusted FCF {i}")
            value = metrics["sbcAdjustedFcf"][i] / metrics["gaapNetIncome"][i]
        elif cid == "semi_receivables_dso_quality":
            expected_average = average(previous_ar[i], metrics["tradeReceivables"][i])
            close(metrics["averageTradeReceivables"][i], rounded(expected_average, 1), f"{cid} average AR {i}", 0.051)
            close(metrics["receivablesGrowthPct"][i], rounded((metrics["tradeReceivables"][i] / previous_ar[i] - 1) * 100, 1), f"{cid} AR growth {i}", 0.051)
            close(metrics["revenueGrowthPct"][i], rounded((metrics["revenueTotal"][i] / previous_revenue[i] - 1) * 100, 1), f"{cid} revenue growth {i}", 0.051)
            value = expected_average / metrics["revenueTotal"][i] * 365
        else:
            value = (metrics["multiYearCloudServiceAgreements"][i] + metrics["nonMarketableEquitySecurities"][i]) / metrics["totalEquity"][i] * 100
        computed.append(value)
    digits = 1 if item["unit"] == "days" else 2
    for i, value in enumerate(computed):
        close(item["valuesByYear"][i], rounded(value, digits), f"{cid} valuesByYear[{i}]", 0.051 if digits == 1 else 0.0051)
    close(item["latestValue"], item["valuesByYear"][-1], f"{cid} latestValue", 1e-12)
    exact(item["status"], status_for(item["latestValue"], item["direction"], item["thresholds"]), f"{cid} status")
    check(item["direction"] in {"higher", "lower"}, f"{cid} invalid direction")
    check(item["unit"] in {"pct", "x", "days"}, f"{cid} invalid unit")
    bilingual(item["cpaCommentary"], f"{cid}.cpaCommentary")
    bilingual(item["calculation"], f"{cid}.calculation")
    bilingual(item["source"], f"{cid}.source")

status_counts = {status: sum(item["status"] == status for item in data["forensicChecks"]) for status in ("green", "yellow", "red")}
exact(status_counts, {"green": 0, "yellow": 3, "red": 3}, "forensic traffic-light counts")

# 9. Behavioral moat structure.
exact(len(data["behavioralMoat"]), 3, "behavioral moat card count")
for i, card in enumerate(data["behavioralMoat"]):
    for key in ("title", "psychologyLogic", "financialImpact", "source"):
        bilingual(card[key], f"behavioralMoat[{i}].{key}")

# 10. Independent year-end FCFF DCF and rationale reconciliation.
a = data["dcfAssumptionsBase"]
exact(a["valuationModel"], "fcff", "valuation model")
exact(a["projectionYears"], 5, "DCF projection years")
for key in ("revenueCagr5YrBasePct", "grossMarginTargetPct", "ebitMarginTargetPct", "effectiveTaxRatePct", "capexPctOfRevenue", "daPctOfRevenue", "nwcChangePctOfRevenueDelta", "waccBasePct", "terminalGrowthPct"):
    check(finite(a[key]), f"Invalid DCF assumption {key}")
check(a["waccBasePct"] > a["terminalGrowthPct"], "WACC must exceed terminal growth")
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
close(explicit_pv, 550927.9884192363, "DCF explicit-period PV", 0.01)
close(terminal_value, 2793138.790280005, "DCF terminal value", 0.01)
close(pv_terminal, 1695434.9287791625, "DCF terminal PV", 0.01)
close(enterprise_value, 2246362.9171983986, "DCF enterprise value", 0.01)
close(net_cash, 51144, "DCF net cash", 0.01)
close(equity_value, 2297506.9171983986, "DCF equity value", 0.01)
close(per_share, 93.7222369747246, "DCF per-share USD", 0.0001)
for lang in ("zh", "en"):
    rationale = a["rationale"][lang]
    check(has_number(rationale, explicit_pv, 1), f"DCF rationale.{lang} missing explicit PV")
    check(has_number(rationale, pv_terminal, 1), f"DCF rationale.{lang} missing terminal PV")
    check(has_number(rationale, enterprise_value, 1), f"DCF rationale.{lang} missing EV")
    check(has_number(rationale, equity_value, 1), f"DCF rationale.{lang} missing equity value")
    check(f"{per_share:.2f}" in rationale, f"DCF rationale.{lang} missing per-share result")
    check("123.28" in rationale, f"DCF rationale.{lang} missing reference price")

# 11. Management credibility scoring and maturity rules.
credibility = data["managementCredibility"]
promises = credibility["promises"]
check(10 <= len(promises) <= 14, f"Promise count {len(promises)} outside 10-14")
exact(len({item["id"] for item in promises}), len(promises), "Promise IDs must be unique")
score_map = {"exceeded": 100, "met": 100, "partial": 50, "missed": 0, "delayed": 0}
scores = []
for i, promise in enumerate(promises):
    check(promise["status"] in set(score_map) | {"ongoing", "pending"}, f"Invalid promise status {promise['status']}")
    check(promise["evidenceTier"] == "T1", f"Promise {promise['id']} is not Tier-1")
    for key in ("dateOrReportMade", "executive", "category", "promiseStatement", "targetPeriod", "targetMetric", "actualResult", "sourcePromise", "sourceActual", "verificationNote", "scoringMethod"):
        bilingual(promise[key], f"promise {promise['id']}.{key}")
    if promise["status"] in score_map:
        scores.append(score_map[promise["status"]])
close(credibility["overallScorePct"], rounded(sum(scores) / len(scores), 1), "Management overall score", 0.051)
exact(len(scores), 11, "Matured promise count")
exact(sum(promise["status"] == "ongoing" for promise in promises), 3, "Ongoing promise count")
exact(next(promise for promise in promises if promise["id"] == "P06")["status"], "missed", "H20 margin guidance status")

# 12. Evidence-source integrity and detailed source coverage.
urls = []
for i, source in enumerate(data["evidenceSources"]):
    bilingual(source["title"], f"evidenceSources[{i}].title")
    bilingual(source["scope"], f"evidenceSources[{i}].scope")
    url = source["url"]
    check(url.startswith("https://"), f"Non-HTTPS evidence URL {url}")
    check(not re.search(r"(?:utm_|fbclid|gclid)", url, re.I), f"Tracking evidence URL {url}")
    urls.append(url)
exact(len(urls), len(set(urls)), "Evidence URLs must be unique")
check(any("000104581026000021" in url for url in urls), "FY2026 accession URL missing")
check(any("finance.yahoo.com" in url for url in urls), "Yahoo market URL missing")
for section_name in ("strategicInvestmentsAndCommitments", "nonGaapReconciliation"):
    for key, sources in field_sources[section_name].items():
        exact(len(sources), 3, f"{section_name}.{key} source length")
        for i, source in enumerate(sources):
            bilingual(source, f"{section_name}.{key} source {i}")

print(f"NVDA validation checks: {checks}")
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
print(f"PASS: all {checks} NVDA CPA, schema, bilingual, forensic, credibility and DCF checks passed.")
