#!/usr/bin/env python3
"""Independent standard-library validation for the Haidilao 6862.HK data pack."""

import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
JSON_PATH = ROOT / "data" / "companies" / "6862.HK.json"
RAW = JSON_PATH.read_text(encoding="utf-8")
DATA = json.loads(RAW, parse_constant=lambda value: (_ for _ in ()).throw(ValueError(value)))

PASS_COUNT = 0
FAILURES = []


def check(condition, label):
    global PASS_COUNT
    if condition:
        PASS_COUNT += 1
        print(f"PASS | {label}")
    else:
        FAILURES.append(label)
        print(f"FAIL | {label}")


def finite(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def close(actual, expected, tolerance, label):
    check(finite(actual) and finite(expected) and abs(actual - expected) <= tolerance,
          f"{label}: actual={actual!r}, expected={expected!r}, tolerance={tolerance}")


def bilingual(value):
    return (isinstance(value, dict) and set(value) == {"zh", "en"}
            and all(isinstance(value.get(key), str) and value[key].strip() for key in ("zh", "en")))


def numeric_array(value, length=3, allow_null=False):
    if not isinstance(value, list) or len(value) != length:
        return False
    return all((value_item is None and allow_null) or finite(value_item) for value_item in value)


def expected_status(value, direction, thresholds):
    if direction == "higher":
        if value >= thresholds["green"]:
            return "green"
        if value >= thresholds["yellow"]:
            return "yellow"
        return "red"
    if direction == "lower":
        if value <= thresholds["green"]:
            return "green"
        if value <= thresholds["yellow"]:
            return "yellow"
        return "red"
    return "unknown"


def compute_dcf():
    meta = DATA["meta"]
    historical = DATA["historicalFinancials"]
    income = historical["incomeStatement"]
    balance = historical["balanceSheet"]
    assumptions = DATA["dcfAssumptionsBase"]
    years = assumptions["projectionYears"]
    growth = assumptions["revenueCagr5YrBasePct"] / 100
    wacc = assumptions["waccBasePct"] / 100
    terminal_growth = assumptions["terminalGrowthPct"] / 100
    base_revenue = income["revenueTotal"][-1]
    base_margin = income["operatingMarginPct"][-1]
    target_margin = assumptions["ebitMarginTargetPct"]
    projected = []
    previous_revenue = base_revenue
    enterprise_value = 0.0
    for year in range(1, years + 1):
        revenue = base_revenue * (1 + growth) ** year
        margin = base_margin + (target_margin - base_margin) * year / years
        ebit = revenue * margin / 100
        nopat = ebit * (1 - assumptions["effectiveTaxRatePct"] / 100)
        da = revenue * assumptions["daPctOfRevenue"] / 100
        capex = revenue * assumptions["capexPctOfRevenue"] / 100
        nwc_change = (revenue - previous_revenue) * assumptions["nwcChangePctOfRevenueDelta"] / 100
        fcff = nopat + da - capex - nwc_change
        discount_factor = 1 / (1 + wacc) ** year
        pv_fcff = fcff * discount_factor
        enterprise_value += pv_fcff
        projected.append({
            "year": year,
            "revenue": revenue,
            "ebitMarginPct": margin,
            "fcff": fcff,
            "pvFcff": pv_fcff,
            "discountFactor": discount_factor,
        })
        previous_revenue = revenue
    terminal_value = projected[-1]["fcff"] * (1 + terminal_growth) / (wacc - terminal_growth)
    pv_terminal_value = terminal_value * projected[-1]["discountFactor"]
    enterprise_value += pv_terminal_value
    net_cash = (
        balance["cashAndEquivalents"][-1]
        + balance["termDepositsAndShortTermInvestments"][-1]
        - balance["bankBorrowingsTotal"][-1]
        - balance["leaseLiabilitiesTotal_IFRS16"][-1]
    )
    equity_value = enterprise_value + net_cash
    per_share_hkd = (
        equity_value / meta["latestMarketSnapshot"]["dilutedSharesMillion"]
        * meta["fxRateRmbToHkd"]
    )
    return {
        "projected": projected,
        "terminalValue": terminal_value,
        "pvTerminalValue": pv_terminal_value,
        "enterpriseValue": enterprise_value,
        "netCash": net_cash,
        "equityValue": equity_value,
        "perShareHkd": per_share_hkd,
    }


print("=== 6862.HK Haidilao independent validation ===")
meta = DATA["meta"]
historical = DATA["historicalFinancials"]
income = historical["incomeStatement"]
balance = historical["balanceSheet"]
cash_flow = historical["cashFlow"]
operations = historical["operationalKPIs"]
years = meta["fiscalYears"]
check(meta["schemaVersion"] == "2.0", "Schema version is 2.0")
check(meta["ticker"] == "6862.HK", "Ticker is 6862.HK")
check(years == ["FY2023", "FY2024", "FY2025"], "Audited fiscal-year sequence is FY2023-FY2025")
check(meta["accountingStandard"] == "IFRS" and meta["reportingCurrency"] == "RMB"
      and meta["tradingCurrency"] == "HKD" and meta["unit"] == "RMB_Million",
      "IFRS / RMB million / HKD trading-currency contract")
check(finite(meta["fxRateRmbToHkd"]) and 0.5 < meta["fxRateRmbToHkd"] < 2.0,
      f"RMB to HKD rate is plausible: {meta['fxRateRmbToHkd']}")
check(finite(meta["latestMarketSnapshot"]["referenceSharePriceHkd"])
      and meta["latestMarketSnapshot"]["referenceSharePriceHkd"] > 0,
      f"Reference share price is positive: HK${meta['latestMarketSnapshot']['referenceSharePriceHkd']}")
check(finite(meta["latestMarketSnapshot"]["dilutedSharesMillion"])
      and meta["latestMarketSnapshot"]["dilutedSharesMillion"] > 0,
      f"Diluted weighted-average shares: {meta['latestMarketSnapshot']['dilutedSharesMillion']} million")
check(len(meta["overviewKpis"]) == 4, "Exactly four overview KPI cards")
check(meta["auditTrail"] == {
    "reportPath": "../research/raw-notes/haidilao_dining_and_audit_report.md",
    "jsonPath": "../data/companies/6862.HK.json",
    "validatorPath": "../research/scripts/validate_haidilao.py",
}, "Audit-trail paths match the isolated deliverables")

required_income = [
    "revenueTotal", "revenueCoreRestaurants", "revenueDeliveryAndOther", "costOfSales",
    "grossProfit", "grossMarginPct", "employeeCosts", "propertyRentalsAndRelatedExp",
    "depreciationPPE", "depreciationROUAssets_IFRS16", "amortizationIntangibles",
    "impairmentLossesPPEAndROU", "operatingProfitEBIT", "operatingMarginPct",
    "netProfitIFRS", "attributableProfit", "minorityInterestProfit", "profitBeforeTax",
    "incomeTaxExpense", "financeCosts", "depreciationAndAmortization",
]
required_balance = [
    "cashAndEquivalents", "bankDepositsOverThreeMonths", "otherDebtFinancialAssets",
    "fvtplFinancialAssets", "fvtociListedEquitySecurities", "termDepositsAndShortTermInvestments",
    "bankAndOtherBorrowings", "bondsPayable", "bankBorrowingsTotal",
    "leaseLiabilitiesTotal_IFRS16", "tradeReceivables", "inventoryNet",
    "rightOfUseAssets_IFRS16", "tradePayables", "totalEquity",
]
required_cash_flow = [
    "operatingCashFlow_IFRS", "capexPPE", "capexIntangibles",
    "leasePrincipalAndInterestPaid_IFRS16", "leaseAdjustedOCF",
    "freeCashFlow_LeaseAdjusted", "dividendsPaid", "shareBuybacks",
]
required_operations = [
    "avgTableTurnoverRateX", "avgSpendingPerGuestRmb", "totalHaidilaoStores",
    "franchiseStores", "otherBrandStores", "laborAndRentRatioPct", "payoutRatioPct",
    "dilutedSharesMillion", "declaredDividendsTotal",
]
section_specs = [
    ("incomeStatement", income, required_income),
    ("balanceSheet", balance, required_balance),
    ("cashFlow", cash_flow, required_cash_flow),
    ("operationalKPIs", operations, required_operations),
]
for section_name, section, required_keys in section_specs:
    for key in required_keys:
        allow_null = section_name == "operationalKPIs" and key == "otherBrandStores"
        check(key in section and numeric_array(section.get(key), len(years), allow_null=allow_null),
              f"{section_name}.{key} is a {len(years)}-year numeric array (null only where undisclosed)")

for index, year in enumerate(years):
    close(income["revenueCoreRestaurants"][index] + income["revenueDeliveryAndOther"][index],
          income["revenueTotal"][index], 0.11, f"{year} revenue disaggregation")
    close(income["revenueTotal"][index] - income["costOfSales"][index],
          income["grossProfit"][index], 0.11, f"{year} food-cost gross profit")
    close(income["grossProfit"][index] / income["revenueTotal"][index] * 100,
          income["grossMarginPct"][index], 0.051, f"{year} food-cost gross margin")
    close(income["operatingProfitEBIT"][index] / income["revenueTotal"][index] * 100,
          income["operatingMarginPct"][index], 0.051, f"{year} operating margin")
    close(income["profitBeforeTax"][index] + income["financeCosts"][index],
          income["operatingProfitEBIT"][index], 0.11, f"{year} PBT-to-EBIT bridge (EBIT includes interest income)")
    close(income["profitBeforeTax"][index] - income["incomeTaxExpense"][index],
          income["netProfitIFRS"][index], 0.11, f"{year} profit-before-tax to net-profit bridge")
    close(income["attributableProfit"][index] + income["minorityInterestProfit"][index],
          income["netProfitIFRS"][index], 0.11, f"{year} profit attribution bridge")
    close(income["depreciationPPE"][index] + income["depreciationROUAssets_IFRS16"][index]
          + income["amortizationIntangibles"][index], income["depreciationAndAmortization"][index],
          0.11, f"{year} depreciation-and-amortisation disaggregation")
    close(balance["bankDepositsOverThreeMonths"][index] + balance["otherDebtFinancialAssets"][index]
          + balance["fvtplFinancialAssets"][index] + balance["fvtociListedEquitySecurities"][index],
          balance["termDepositsAndShortTermInvestments"][index], 0.11,
          f"{year} term-deposit and financial-investment bridge")
    close(balance["bankAndOtherBorrowings"][index] + balance["bondsPayable"][index],
          balance["bankBorrowingsTotal"][index], 0.11, f"{year} interest-bearing debt bridge")
    close(cash_flow["operatingCashFlow_IFRS"][index] - cash_flow["leasePrincipalAndInterestPaid_IFRS16"][index],
          cash_flow["leaseAdjustedOCF"][index], 0.11, f"{year} IFRS 16 lease-adjusted OCF")
    close(cash_flow["leaseAdjustedOCF"][index] - cash_flow["capexPPE"][index] - cash_flow["capexIntangibles"][index],
          cash_flow["freeCashFlow_LeaseAdjusted"][index], 0.11, f"{year} lease-adjusted FCF")
    close((income["employeeCosts"][index] + income["depreciationROUAssets_IFRS16"][index]
           + income["propertyRentalsAndRelatedExp"][index]) / income["revenueTotal"][index] * 100,
          operations["laborAndRentRatioPct"][index], 0.051, f"{year} labor-and-rent rigidity ratio")
    close(operations["declaredDividendsTotal"][index] / income["attributableProfit"][index] * 100,
          operations["payoutRatioPct"][index], 0.051, f"{year} declared-dividend payout ratio")

revenue_mix_total = sum(item["value"] for item in historical["revenueMix"])
close(revenue_mix_total, income["revenueTotal"][-1], 0.11, "Latest-year revenueMix sums to total revenue")
check(10000 < income["revenueTotal"][-1] < 100000,
      f"Latest revenue magnitude is RMB million, not RMB thousand: {income['revenueTotal'][-1]}")
for key in ("cashAndEquivalents", "termDepositsAndShortTermInvestments",
            "bankBorrowingsTotal", "leaseLiabilitiesTotal_IFRS16"):
    check(all(finite(value) for value in balance[key]), f"Market-pulse bridge key {key} contains no null/NaN")

assumptions = DATA["dcfAssumptionsBase"]
required_assumptions = [
    "projectionYears", "revenueCagr5YrBasePct", "grossMarginTargetPct", "ebitMarginTargetPct",
    "effectiveTaxRatePct", "capexPctOfRevenue", "daPctOfRevenue", "nwcChangePctOfRevenueDelta",
    "waccBasePct", "terminalGrowthPct",
]
check(all(key in assumptions and finite(assumptions[key]) for key in required_assumptions),
      "All ten FCFF assumptions are present and finite")
check(assumptions["projectionYears"] == 5, "DCF projection horizon is five years")
check(assumptions["waccBasePct"] > assumptions["terminalGrowthPct"], "WACC exceeds terminal growth")
check(assumptions["nwcChangePctOfRevenueDelta"] == 0.0,
      "DCF does not permanently capitalise supplier-financing releases")
check(assumptions["comparableMultiples"]["peers"] == [
    "Yum China (9987.HK)", "Jiumaojiu (9922.HK)", "Super Hi (9658.HK)", "Darden Restaurants (DRI)"
], "Comparable-company peer list matches the dining research scope")
dcf = compute_dcf()
base_case = assumptions["baseCaseValuation"]
close(base_case["enterpriseValueRmbMillion"], dcf["enterpriseValue"], 0.11,
      "Independent five-year year-end FCFF enterprise value")
close(base_case["netCashRmbMillion"], dcf["netCash"], 0.11, "Independent broad net-cash bridge")
close(base_case["equityValueRmbMillion"], dcf["equityValue"], 0.11, "Independent DCF equity value")
close(base_case["perShareHkd"], dcf["perShareHkd"], 0.011, "Independent DCF value per share in HKD")
price_ratio = dcf["perShareHkd"] / meta["latestMarketSnapshot"]["referenceSharePriceHkd"]
check(0.2 <= price_ratio <= 5.0,
      f"DCF/reference-price magnitude check: HK${dcf['perShareHkd']:.2f} vs HK${meta['latestMarketSnapshot']['referenceSharePriceHkd']:.2f}, ratio={price_ratio:.2f}x")
for row in dcf["projected"]:
    print(f"INFO | DCF FY+{row['year']}: revenue={row['revenue']:.1f}, EBIT margin={row['ebitMarginPct']:.2f}%, "
          f"FCFF={row['fcff']:.1f}, PV FCFF={row['pvFcff']:.1f}")

checks = {item["id"]: item for item in DATA["forensicChecks"]}
expected_thresholds = {
    "hdl_lease_adjusted_cash_quality": ("higher", "x", 1.0, 0.75),
    "hdl_table_turnover_health": ("higher", "x", 3.8, 3.2),
    "hdl_labor_and_rent_rigidity": ("lower", "pct", 36.0, 42.0),
    "hdl_store_impairment_ratio": ("lower", "pct", 3.0, 8.0),
    "hdl_lease_leverage_rigidity": ("lower", "x", 1.2, 2.2),
    "hdl_payout_sustainability": ("lower", "pct", 70.0, 90.0),
}
check(len(checks) == 6 and set(checks) == set(expected_thresholds), "Exactly six unique dining forensic checks")
metric_sources = {
    "operatingCashFlow_IFRS": cash_flow,
    "leasePrincipalAndInterestPaid_IFRS16": cash_flow,
    "netProfitIFRS": income,
    "avgTableTurnoverRateX": operations,
    "sameStoreTableTurnoverRateX": operations,
    "avgSpendingPerGuestRmb": operations,
    "totalHaidilaoStores": operations,
    "employeeCosts": income,
    "depreciationROUAssets_IFRS16": income,
    "propertyRentalsAndRelatedExp": income,
    "revenueTotal": income,
    "impairmentLossesPPEAndROU": income,
    "operatingProfitEBIT": income,
    "leaseLiabilitiesTotal_IFRS16": balance,
    "declaredDividendsTotal": operations,
    "attributableProfit": income,
    "dividendsPaid": cash_flow,
    "freeCashFlow_LeaseAdjusted": cash_flow,
}
for check_id, (direction, unit, green, yellow) in expected_thresholds.items():
    item = checks[check_id]
    check(item["direction"] == direction and item["unit"] == unit
          and item["thresholds"] == {"green": green, "yellow": yellow},
          f"{check_id} direction/unit/threshold contract")
    metrics = item["metrics"]
    values = []
    for index in range(len(years)):
        if check_id == "hdl_lease_adjusted_cash_quality":
            value = ((metrics["operatingCashFlow_IFRS"][index] - metrics["leasePrincipalAndInterestPaid_IFRS16"][index])
                     / metrics["netProfitIFRS"][index])
        elif check_id == "hdl_table_turnover_health":
            value = metrics["avgTableTurnoverRateX"][index]
        elif check_id == "hdl_labor_and_rent_rigidity":
            value = ((metrics["employeeCosts"][index] + metrics["depreciationROUAssets_IFRS16"][index]
                      + metrics["propertyRentalsAndRelatedExp"][index]) / metrics["revenueTotal"][index] * 100)
        elif check_id == "hdl_store_impairment_ratio":
            value = metrics["impairmentLossesPPEAndROU"][index] / metrics["operatingProfitEBIT"][index] * 100
        elif check_id == "hdl_lease_leverage_rigidity":
            value = metrics["leaseLiabilitiesTotal_IFRS16"][index] / metrics["operatingProfitEBIT"][index]
        else:
            value = metrics["declaredDividendsTotal"][index] / metrics["attributableProfit"][index] * 100
        values.append(value)
    tolerance = 0.0051 if unit == "x" else 0.051
    for index, year in enumerate(years):
        close(item["valuesByYear"][index], values[index], tolerance, f"{check_id} {year} recomputation")
    close(item["latestValue"], item["valuesByYear"][-1], 0.0, f"{check_id} latestValue matches FY2025")
    expected = expected_status(item["latestValue"], direction, item["thresholds"])
    check(item["status"] == expected, f"{check_id} latest status is {expected}")
    for metric_name, metric_values in metrics.items():
        check(metric_name in metric_sources, f"{check_id} metric {metric_name} has a registered source section")
        if metric_name in metric_sources:
            check(metric_values == metric_sources[metric_name][metric_name],
                  f"{check_id} metric {metric_name} equals audited statement/KPI arrays")

labels = historical["customFieldLabels"]
label_paths = []
for section_name, section, _ in section_specs:
    for key in section:
        if not bilingual(labels.get(key)):
            label_paths.append(f"{section_name}.{key}")
for item in DATA["forensicChecks"]:
    for key in item["metrics"]:
        if not bilingual(labels.get(key)):
            label_paths.append(f"forensicChecks.{item['id']}.metrics.{key}")
check(not label_paths, f"Bilingual labels cover every financial and forensic metric key; missing={label_paths}")

field_sources = DATA["fieldSources"]
for section_name, section, _ in section_specs:
    missing = []
    for key in section:
        sources = field_sources.get(section_name, {}).get(key)
        if not isinstance(sources, list) or len(sources) != len(years) or not all(bilingual(source) for source in sources):
            missing.append(key)
    check(not missing, f"fieldSources.{section_name} provides three bilingual annual citations per field; missing={missing}")

bilingual_errors = []
bilingual_count = 0

def scan_bilingual(value, path="$"):
    global bilingual_count
    if isinstance(value, dict):
        if "zh" in value or "en" in value:
            bilingual_count += 1
            if not bilingual(value):
                bilingual_errors.append(path)
        for key, child in value.items():
            scan_bilingual(child, f"{path}.{key}")
    elif isinstance(value, list):
        for index, child in enumerate(value):
            scan_bilingual(child, f"{path}[{index}]")

scan_bilingual(DATA)
check(not bilingual_errors, f"All {bilingual_count} bilingual objects have non-empty zh/en; errors={bilingual_errors}")
required_citations = ["incomeStatement", "balanceSheetAndNotes", "cashFlowAndLeaseOutflow", "operationalKPIs"]
check(all(bilingual(historical["citations"].get(key)) for key in required_citations),
      "Four required historicalFinancials citation blocks are bilingual")
check(all(bilingual(item.get(field)) for item in historical["revenueMix"] for field in ("label",)),
      "RevenueMix labels are bilingual")
check(all(bilingual(item.get(field)) for item in meta["overviewKpis"] for field in ("label", "displayValue", "note")),
      "Overview KPI cards are bilingual")
check(all(bilingual(item.get(field)) for item in DATA["behavioralMoat"]
          for field in ("title", "psychologyLogic", "financialImpact", "source")),
      "Behavioral-moat sections are bilingual")
check(all(bilingual(item.get(field)) for item in DATA["forensicChecks"]
          for field in ("name", "calculation", "cpaCommentary", "source")),
      "Forensic narrative fields are bilingual")
check(bilingual(assumptions.get("rationale")), "DCF rationale is bilingual")
check(all(bilingual(item.get(field)) for item in DATA["evidenceSources"] for field in ("title", "scope"))
      and all(str(item.get("url", "")).startswith(("https://", "http://")) for item in DATA["evidenceSources"]),
      "Evidence register has bilingual titles/scopes and real URLs")

credibility = DATA["managementCredibility"]
promises = credibility["promises"]
allowed_statuses = {"exceeded", "met", "partial", "missed", "delayed", "ongoing", "pending"}
check(len(promises) >= 8, f"Management credibility contains at least eight promises: {len(promises)}")
check(all(item["status"] in allowed_statuses for item in promises), "All promise statuses use the allowed vocabulary")
check(all(item["achievementRatioPct"] is None for item in promises), "Status-based scoring is not overridden by achievement ratios")
score_values = []
for item in promises:
    status = item["status"]
    if status in {"ongoing", "pending"}:
        continue
    score = 100 if status in {"met", "exceeded"} else 50 if status == "partial" else 0
    score_values.append(score)
    print(f"INFO | Credibility {item['id']}: {status}, score={score}")
expected_score = sum(score_values) / len(score_values) if score_values else 0
close(credibility["overallScorePct"], expected_score, 0.051,
      f"Management score excludes ongoing/pending ({len(score_values)} scored promises)")
required_promise_fields = [
    "dateOrReportMade", "executive", "category", "promiseStatement", "targetPeriod", "targetMetric",
    "actualResult", "sourcePromise", "sourceActual", "verificationNote", "scoringMethod",
]
promise_bilingual_errors = [f"{item.get('id')}.{field}" for item in promises for field in required_promise_fields
                            if not bilingual(item.get(field))]
check(not promise_bilingual_errors, f"Every management-promise narrative field is bilingual; errors={promise_bilingual_errors}")

for forbidden in ("originReferrer", "项目任务书", "根据提示词", "作战指令"):
    check(forbidden not in RAW, f"Forbidden watermark absent: {forbidden}")

print("=== Validation summary ===")
print(f"INFO | Fiscal years: {', '.join(years)}")
print(f"INFO | Latest revenue: RMB {income['revenueTotal'][-1]:.1f} million")
print(f"INFO | Latest attributable profit: RMB {income['attributableProfit'][-1]:.1f} million")
print(f"INFO | Latest lease-adjusted FCF: RMB {cash_flow['freeCashFlow_LeaseAdjusted'][-1]:.1f} million")
for check_id in expected_thresholds:
    print(f"INFO | {check_id}: {checks[check_id]['latestValue']} {checks[check_id]['unit']}, {checks[check_id]['status']}")
print(f"INFO | Base DCF: HK${dcf['perShareHkd']:.2f}/share; reference price: HK${meta['latestMarketSnapshot']['referenceSharePriceHkd']:.2f}")
if FAILURES:
    print(f"RESULT | {PASS_COUNT} passed; {len(FAILURES)} failed")
    raise SystemExit(1)
print(f"RESULT | ALL PASS — {PASS_COUNT} assertions, 0 failures")
