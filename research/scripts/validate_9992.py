"""Independent CPA tie-out and bilingual-integrity checks for 9992.HK.

Deliberately limited to Python's standard library. This script does not import
or trust the builder's calculations: every forensic metric is recomputed from
the final financial statement arrays and IP revenue details.
"""
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA_PATH = ROOT / "data" / "companies" / "9992.HK.json"
INDEX_PATH = ROOT / "data" / "companies.json"

errors = []
checks = 0
bilingual_objects = 0
numeric_arrays = 0


def check(condition, message):
    global checks
    checks += 1
    if not condition:
        errors.append(message)


def close(actual, expected, label, tolerance=0.11):
    check(
        actual is not None and expected is not None and math.isclose(actual, expected, abs_tol=tolerance),
        f"{label}: expected {expected}, got {actual}",
    )


def growth(current, previous):
    return None if current is None or previous is None else (current / previous - 1) * 100


def walk_bilingual(value, path="$"):
    global bilingual_objects
    if isinstance(value, dict):
        keys = set(value)
        if keys & {"zh", "en"}:
            bilingual_objects += 1
            check(keys >= {"zh", "en"}, f"{path}: bilingual object must contain both zh and en")
            for language in ("zh", "en"):
                text = value.get(language)
                check(isinstance(text, str) and bool(text.strip()), f"{path}.{language}: must be a non-empty string")
        for key, child in value.items():
            walk_bilingual(child, f"{path}.{key}")
    elif isinstance(value, list):
        for index, child in enumerate(value):
            walk_bilingual(child, f"{path}[{index}]")


def check_three_years(value, path="$"):
    global numeric_arrays
    if isinstance(value, dict):
        for key, child in value.items():
            check_three_years(child, f"{path}.{key}")
    elif isinstance(value, list):
        if all(item is None or isinstance(item, (int, float)) for item in value):
            numeric_arrays += 1
            check(len(value) == 3, f"{path}: expected three annual observations, got {len(value)}")


try:
    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    index = json.loads(INDEX_PATH.read_text(encoding="utf-8"))
except (OSError, json.JSONDecodeError) as exc:
    print("《CPA 数据与双语完整性体检报告》")
    print(f"致命错误 / Fatal error: {exc}")
    raise SystemExit(1)

check(data["meta"]["ticker"] == "9992.HK", "Ticker must be 9992.HK")
check(data["meta"]["fiscalYears"] == ["FY2022", "FY2023", "FY2024"], "Fiscal-year order must be FY2022–FY2024")
check(index["defaultTicker"] == "9992.HK", "Company index default ticker mismatch")
check(any(company["ticker"] == "9992.HK" and company["status"] == "live" for company in index["companies"]), "9992.HK must be live in company index")

history = data["historicalFinancials"]
income = history["incomeStatement"]
balance = history["balanceSheet"]
cash = history["cashFlow"]
kpis = history["operationalKPIs"]
check_three_years(history, "$.historicalFinancials")
check_three_years(data["fieldSources"], "$.fieldSources")
walk_bilingual(data)

required_income = {
    "revenueTotal", "revenueMainland", "revenueOverseasAndHKMT", "costOfSales", "grossProfit",
    "grossMarginPct", "grossMarginMainlandPct", "grossMarginOverseasPct", "sellingAndDistributionExp",
    "adminExp", "operatingProfitEBIT", "netProfitIFRS", "netProfitNonIFRS", "shareBasedCompensation",
    "depreciationPPE", "depreciationROUAssets_IFRS16", "amortizationIntangibles", "operatingMarginPct",
}
required_balance = {
    "cashAndEquivalents", "termDepositsAndShortTermInvestments", "tradeReceivables", "inventoryGross",
    "inventoryProvision", "inventoryNet", "rightOfUseAssets_IFRS16", "intangibleAssets", "tradePayables",
    "contractLiabilities", "bankBorrowingsTotal", "leaseLiabilitiesTotal_IFRS16", "totalEquity",
}
required_cash = {
    "operatingCashFlow_IFRS", "capexPPE", "capexIntangibles", "leasePrincipalAndInterestPaid_IFRS16",
    "dividendsPaid", "shareBuybacks", "leaseAdjustedOCF", "freeCashFlow_LeaseAdjusted",
}
required_kpis = {
    "registeredMembersMillion", "memberRepeatPurchaseRatePct", "proprietaryAndExclusiveIPRevenuePct",
    "top1IPRevenuePct", "top5IPsRevenuePct", "mainlandRetailStores", "overseasRetailStores",
}
for section_name, section, required in (
    ("incomeStatement", income, required_income),
    ("balanceSheet", balance, required_balance),
    ("cashFlow", cash, required_cash),
    ("operationalKPIs", kpis, required_kpis),
):
    check(required <= set(section), f"{section_name}: missing fields {sorted(required - set(section))}")

# Statement-level tie-outs, tolerating only disclosed one-decimal rounding.
for i, year in enumerate(data["meta"]["fiscalYears"]):
    close(income["revenueMainland"][i] + income["revenueOverseasAndHKMT"][i], income["revenueTotal"][i], f"{year} mainland + overseas = revenue")
    close(income["revenueTotal"][i] - income["costOfSales"][i], income["grossProfit"][i], f"{year} revenue - cost = gross profit")
    close(balance["inventoryGross"][i] - balance["inventoryProvision"][i], balance["inventoryNet"][i], f"{year} gross inventory - provision = net inventory")
    close(cash["operatingCashFlow_IFRS"][i] - cash["leasePrincipalAndInterestPaid_IFRS16"][i], cash["leaseAdjustedOCF"][i], f"{year} lease-adjusted OCF")
    close(cash["leaseAdjustedOCF"][i] - cash["capexPPE"][i] - cash["capexIntangibles"][i], cash["freeCashFlow_LeaseAdjusted"][i], f"{year} lease-adjusted FCF")
    close(income["operatingProfitEBIT"][i] / income["revenueTotal"][i] * 100, income["operatingMarginPct"][i], f"{year} operating margin", 0.051)

baseline = data["calculationBaselines"]["FY2021"]
previous_revenue = [baseline["revenueTotal"]] + income["revenueTotal"][:-1]
previous_inventory = [baseline["inventoryNet"]] + balance["inventoryNet"][:-1]
previous_ar = [baseline["tradeReceivables"]] + balance["tradeReceivables"][:-1]
previous_overseas = [None] + income["revenueOverseasAndHKMT"][:-1]

recomputed = {
    "cashQuality": [],
    "inventoryGrowthPct": [],
    "revenueGrowthPct": [],
    "dioDays": [],
    "provisionRatePct": [],
    "nonIfrsGapPct": [],
    "sbcToNetIfsPct": [],
    "receivablesGrowthPct": [],
    "overseasRevenueGrowthPct": [],
    "dsoDays": [],
    "leaseLiabilitiesToEbitX": [],
    "top1IPRevenuePct": [],
    "top5IPsRevenuePct": [],
}
for i in range(3):
    recomputed["cashQuality"].append(cash["leaseAdjustedOCF"][i] / income["netProfitIFRS"][i])
    recomputed["inventoryGrowthPct"].append(growth(balance["inventoryNet"][i], previous_inventory[i]))
    recomputed["revenueGrowthPct"].append(growth(income["revenueTotal"][i], previous_revenue[i]))
    recomputed["dioDays"].append((previous_inventory[i] + balance["inventoryNet"][i]) / 2 / income["costOfSales"][i] * 365)
    recomputed["provisionRatePct"].append(balance["inventoryProvision"][i] / balance["inventoryGross"][i] * 100)
    recomputed["nonIfrsGapPct"].append((income["netProfitNonIFRS"][i] / income["netProfitIFRS"][i] - 1) * 100)
    recomputed["sbcToNetIfsPct"].append(income["shareBasedCompensation"][i] / income["netProfitIFRS"][i] * 100)
    recomputed["receivablesGrowthPct"].append(growth(balance["tradeReceivables"][i], previous_ar[i]))
    recomputed["overseasRevenueGrowthPct"].append(growth(income["revenueOverseasAndHKMT"][i], previous_overseas[i]))
    recomputed["dsoDays"].append((previous_ar[i] + balance["tradeReceivables"][i]) / 2 / income["revenueTotal"][i] * 365)
    recomputed["leaseLiabilitiesToEbitX"].append(balance["leaseLiabilitiesTotal_IFRS16"][i] / income["operatingProfitEBIT"][i])

check(len(data["ipPortfolio"]) == 3, "IP portfolio must contain three years")
for i, annual_ips in enumerate(data["ipPortfolio"]):
    check(annual_ips["year"] == data["meta"]["fiscalYears"][i], f"IP portfolio year mismatch at index {i}")
    check(len(annual_ips["items"]) == 5, f"{annual_ips['year']}: expected five disclosed IP records")
    ranked = sorted(annual_ips["items"], key=lambda item: item["revenue"], reverse=True)
    recomputed["top1IPRevenuePct"].append(ranked[0]["revenue"] / income["revenueTotal"][i] * 100)
    recomputed["top5IPsRevenuePct"].append(sum(item["revenue"] for item in ranked[:5]) / income["revenueTotal"][i] * 100)
    close(kpis["top1IPRevenuePct"][i], recomputed["top1IPRevenuePct"][-1], f"{annual_ips['year']} independently recomputed Top 1 IP share", 0.051)
    close(kpis["top5IPsRevenuePct"][i], recomputed["top5IPsRevenuePct"][-1], f"{annual_ips['year']} independently recomputed Top 5 IP share", 0.11)

required_checks = {
    "ifrs16_cash_quality", "inventory_divergence_and_provision", "ip_concentration_risk",
    "non_ifrs_sbc_gap", "ar_channel_stuffing_check", "lease_leverage_rigidity",
}
forensics = {item["id"]: item for item in data["forensicChecks"]}
check(set(forensics) == required_checks, f"Forensic check IDs mismatch: {sorted(set(forensics) ^ required_checks)}")
for item in data["forensicChecks"]:
    check(len(item["valuesByYear"]) == 3, f"{item['id']}: valuesByYear must have three observations")
    for metric_name, metric_values in item.get("metrics", {}).items():
        check(len(metric_values) == 3, f"{item['id']}.{metric_name}: must have three observations")

for i, year in enumerate(data["meta"]["fiscalYears"]):
    close(forensics["ifrs16_cash_quality"]["valuesByYear"][i], recomputed["cashQuality"][i], f"{year} cash quality", 0.0051)
    rounded_divergence = round(recomputed["inventoryGrowthPct"][i], 1) - round(recomputed["revenueGrowthPct"][i], 1)
    close(forensics["inventory_divergence_and_provision"]["valuesByYear"][i], rounded_divergence, f"{year} inventory/revenue divergence", 0.051)
    for metric in ("inventoryGrowthPct", "revenueGrowthPct", "dioDays", "provisionRatePct"):
        close(forensics["inventory_divergence_and_provision"]["metrics"][metric][i], recomputed[metric][i], f"{year} {metric}", 0.051)
    for metric in ("top1IPRevenuePct", "top5IPsRevenuePct"):
        close(forensics["ip_concentration_risk"]["metrics"][metric][i], recomputed[metric][i], f"{year} forensic {metric}", 0.11)
    for metric in ("nonIfrsGapPct", "sbcToNetIfsPct"):
        close(forensics["non_ifrs_sbc_gap"]["metrics"][metric][i], recomputed[metric][i], f"{year} {metric}", 0.051)
    close(forensics["non_ifrs_sbc_gap"]["valuesByYear"][i], recomputed["nonIfrsGapPct"][i], f"{year} Non-IFRS gap series", 0.051)
    for metric in ("receivablesGrowthPct", "overseasRevenueGrowthPct", "dsoDays"):
        expected = recomputed[metric][i]
        actual = forensics["ar_channel_stuffing_check"]["metrics"][metric][i]
        if expected is None:
            check(actual is None, f"{year} {metric}: expected null")
        else:
            close(actual, expected, f"{year} {metric}", 0.051)
    close(forensics["ar_channel_stuffing_check"]["valuesByYear"][i], recomputed["dsoDays"][i], f"{year} DSO series", 0.051)
    close(forensics["lease_leverage_rigidity"]["valuesByYear"][i], recomputed["leaseLiabilitiesToEbitX"][i], f"{year} lease liability / EBIT", 0.0051)

promises = data["managementCredibility"]["promises"]
check(len(promises) >= 5, "At least five management promises are required")
check(len(promises) == 12, "The completed evidence set should contain 12 promises")
statuses = [promise["status"] for promise in promises]
check(statuses.count("exceeded") == 9 and statuses.count("met") == 2 and statuses.count("missed") == 1, "Promise status counts must be 9 exceeded / 2 met / 1 missed")
expected_score = sum(0 if status == "missed" else 100 for status in statuses) / len(statuses)
close(data["managementCredibility"]["overallScorePct"], expected_score, "Management credibility arithmetic mean", 0.051)
for promise in promises:
    if promise["evidenceTier"].startswith("T2"):
        check(promise["sourceActual"]["zh"].startswith("T1 官方披露"), f"{promise['id']}: official actual result must remain T1 even when promise evidence is T2")

print("《CPA 数据与双语完整性体检报告》")
print(f"公司 / Company: {data['meta']['name']['zh']} ({data['meta']['ticker']})")
print(f"期间 / Period: {', '.join(data['meta']['fiscalYears'])}")
print(f"历史数值序列 / Historical numeric arrays: {numeric_arrays}")
print(f"双语对象 / Bilingual objects: {bilingual_objects}")
print(f"独立勾稽与复算 / Independent assertions: {checks}")
print(f"管理层承诺 / Management promises: {len(promises)}")
print(f"会计排雷 / Forensic checks: {len(forensics)}")
if errors:
    print(f"结果 / Result: FAILED — {len(errors)} issue(s)")
    for number, error in enumerate(errors, 1):
        print(f"{number}. {error}")
    raise SystemExit(1)
print("结果 / Result: PASS — 三表勾稽、六项排雷独立复算、管理层评分与双语完整性全部通过。")
