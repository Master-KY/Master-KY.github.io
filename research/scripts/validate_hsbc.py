"""HSBC 数据包的独立银行 CPA 勾稽、排雷、估值与双语完整性体检。

仅依赖 Python 标准库；所有比率均从最终 0005.HK.json 的底层原数复算，
不导入 build_hsbc 或任何中间结果。财年数量完全由 meta.fiscalYears 决定。
"""
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA_PATH = ROOT / "data" / "companies" / "0005.HK.json"

errors = []
checks = 0
bilingual_objects = 0
numeric_arrays = 0


def check(condition, message):
    global checks
    checks += 1
    if not condition:
        errors.append(message)


def finite(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def close(actual, expected, label, tolerance=0.11):
    valid = finite(actual) and finite(expected) and math.isclose(
        actual, expected, rel_tol=0.0, abs_tol=tolerance
    )
    check(valid, f"{label}：独立复算应为 {expected}，实际为 {actual}，容差 {tolerance}")


def check_precision(value, digits, label):
    valid = finite(value) and math.isclose(value, round(value, digits), rel_tol=0.0, abs_tol=1e-9)
    check(valid, f"{label}：数值最多保留 {digits} 位小数，实际为 {value}")


def at(series, index):
    return series[index] if isinstance(series, list) and -len(series) <= index < len(series) else None


def add(*values):
    return sum(values) if all(finite(value) for value in values) else None


def subtract(first, second):
    return first - second if finite(first) and finite(second) else None


def multiply(first, second):
    return first * second if finite(first) and finite(second) else None


def divide(numerator, denominator):
    return numerator / denominator if finite(numerator) and finite(denominator) and denominator != 0 else None


def average(first, second):
    return divide(add(first, second), 2)


def percent(numerator, denominator):
    return multiply(divide(numerator, denominator), 100)


def as_dict(value):
    return value if isinstance(value, dict) else {}


def check_numeric_series(series, path, year_count, allow_null=False):
    global numeric_arrays
    numeric_arrays += 1
    check(isinstance(series, list), f"{path}：必须是数值数组")
    if not isinstance(series, list):
        return
    check(len(series) == year_count, f"{path}：应有 {year_count} 个逐年观测值，实际为 {len(series)}")
    for index, value in enumerate(series):
        check((allow_null and value is None) or finite(value), f"{path}[{index}]：只允许有限数字{'或 null' if allow_null else ''}，实际为 {value!r}")


def walk_numeric_arrays(value, path, year_count):
    if isinstance(value, dict):
        for key, child in value.items():
            walk_numeric_arrays(child, f"{path}.{key}", year_count)
    elif isinstance(value, list):
        if all(item is None or (isinstance(item, (int, float)) and not isinstance(item, bool)) for item in value):
            check_numeric_series(value, path, year_count)
        else:
            for index, child in enumerate(value):
                walk_numeric_arrays(child, f"{path}[{index}]", year_count)


def walk_field_sources(value, path, year_count):
    if isinstance(value, dict):
        for key, child in value.items():
            walk_field_sources(child, f"{path}.{key}", year_count)
    elif isinstance(value, list):
        check(len(value) == year_count, f"{path}：逐年来源列表应有 {year_count} 项，实际为 {len(value)}")


def walk_bilingual(value, path="$"):
    global bilingual_objects
    if isinstance(value, dict):
        keys = set(value)
        if keys & {"zh", "en"}:
            bilingual_objects += 1
            check(keys >= {"zh", "en"}, f"{path}：双语对象必须同时含 zh 和 en")
            for language in ("zh", "en"):
                text = value.get(language)
                check(isinstance(text, str) and bool(text.strip()), f"{path}.{language}：必须是非空字符串")
        for key, child in value.items():
            walk_bilingual(child, f"{path}.{key}")
    elif isinstance(value, list):
        for index, child in enumerate(value):
            walk_bilingual(child, f"{path}[{index}]")


def check_required_bilingual(value, path):
    check(isinstance(value, dict), f"{path}：必须是 zh/en 双语对象")
    if not isinstance(value, dict):
        return
    check(set(value) >= {"zh", "en"}, f"{path}：必须同时含 zh 和 en")
    for language in ("zh", "en"):
        text = value.get(language)
        check(isinstance(text, str) and bool(text.strip()), f"{path}.{language}：必须是非空字符串")


def status_for(value, direction, thresholds):
    if not finite(value) or not isinstance(thresholds, dict):
        return None
    green, yellow = thresholds.get("green"), thresholds.get("yellow")
    if not finite(green) or not finite(yellow):
        return None
    if direction == "higher":
        return "green" if value >= green else "yellow" if value >= yellow else "red"
    if direction == "lower":
        return "green" if value <= green else "yellow" if value <= yellow else "red"
    return None


def residual_income(assumptions, shares, fx):
    years = assumptions.get("projectionYears")
    opening = assumptions.get("baseBookValue")
    base_roe = assumptions.get("baseRoePct")
    target_roe = assumptions.get("roeTargetPct")
    ke_pct = assumptions.get("costOfEquityPct")
    payout_pct = assumptions.get("payoutRatioPct")
    g_pct = assumptions.get("terminalGrowthPct")
    if not all(finite(v) for v in (opening, base_roe, target_roe, ke_pct, payout_pct, g_pct, shares, fx)):
        return None
    if not isinstance(years, int) or isinstance(years, bool) or years < 1:
        return None
    ke, payout, g = ke_pct / 100, payout_pct / 100, g_pct / 100
    if opening <= 0 or shares <= 0 or fx <= 0 or ke <= g or not 0 <= payout <= 1:
        return None
    explicit_pv = 0.0
    for year in range(1, years + 1):
        roe_pct = base_roe + (target_roe - base_roe) * year / years
        net_income = opening * roe_pct / 100
        dividends = max(0.0, net_income * payout)
        closing = opening + net_income - dividends
        residual = net_income - opening * ke
        explicit_pv += residual / (1 + ke) ** year
        opening = closing
    terminal = ((target_roe / 100 - ke) * opening) / (ke - g)
    pv_terminal = terminal / (1 + ke) ** years
    equity = max(0.0, assumptions["baseBookValue"] + explicit_pv + pv_terminal)
    return {
        "equityValue": equity,
        "perShareHkd": equity / shares * fx,
        "impliedPb": equity / assumptions["baseBookValue"],
        "explicitPeriodPv": explicit_pv,
        "pvTerminalValue": pv_terminal,
    }


try:
    raw_text = DATA_PATH.read_text(encoding="utf-8")
    data = json.loads(raw_text)
except (OSError, json.JSONDecodeError) as exc:
    print("《HSBC 银行 CPA 数据、估值与双语完整性体检报告》")
    print(f"致命错误：{exc}")
    raise SystemExit(1)

if not isinstance(data, dict):
    print("《HSBC 银行 CPA 数据、估值与双语完整性体检报告》")
    print("致命错误：JSON 顶层必须是对象。")
    raise SystemExit(1)

meta = as_dict(data.get("meta"))
history = as_dict(data.get("historicalFinancials"))
income = as_dict(history.get("incomeStatement"))
balance = as_dict(history.get("balanceSheet"))
cash = as_dict(history.get("cashFlow"))
kpis = as_dict(history.get("operationalKPIs"))
management = as_dict(data.get("managementCredibility"))
assumptions = as_dict(data.get("dcfAssumptionsBase"))

years = meta.get("fiscalYears")
check(isinstance(years, list) and len(years) == 3, "meta.fiscalYears：必须包含三个完整财年")
years = years if isinstance(years, list) else []
year_count = len(years)
check(years == ["FY2023", "FY2024", "FY2025"], "研究区间必须严格为 FY2023、FY2024、FY2025")
check(len(set(years)) == year_count, "meta.fiscalYears：财年不得重复")
check(meta.get("schemaVersion") == "2.0", "meta.schemaVersion：必须为 2.0")
check(meta.get("ticker") == "0005.HK", "meta.ticker：必须为 0005.HK")
check(meta.get("accountingStandard") == "IFRS", "meta.accountingStandard：必须为 IFRS")
check(meta.get("reportingCurrency") == "USD", "meta.reportingCurrency：必须为 USD")
check(meta.get("tradingCurrency") == "HKD", "meta.tradingCurrency：必须为 HKD")
check(meta.get("unit") == "USD_Million", "meta.unit：必须为 USD_Million")
check(finite(meta.get("fxRateRmbToHkd")) and 7.70 <= meta.get("fxRateRmbToHkd") <= 7.90, "USD/HKD 兼容换算键必须位于 [7.70, 7.90]")

for path in ("meta.name", "meta.sector", "meta.tagline", "meta.unitLabel", "meta.moatSection.nav", "meta.moatSection.title", "meta.moatSection.note"):
    value = data
    for part in path.split("."):
        value = as_dict(value).get(part)
    check_required_bilingual(value, path)

snapshot = as_dict(meta.get("latestMarketSnapshot"))
shares = snapshot.get("dilutedSharesMillion")
reference_price = snapshot.get("referenceSharePriceHkd")
check(finite(shares) and shares > 0, "latestMarketSnapshot.dilutedSharesMillion：必须为正的期末普通股股数")
check(finite(reference_price) and reference_price > 0, "latestMarketSnapshot.referenceSharePriceHkd：必须为正的港元收盘价")
check_required_bilingual(snapshot.get("source"), "latestMarketSnapshot.source")
trail = as_dict(meta.get("auditTrail"))
check(trail.get("reportPath") == "../research/raw-notes/hsbc_banking_and_audit_report.md", "auditTrail.reportPath 不匹配")
check(trail.get("jsonPath") == "../data/companies/0005.HK.json", "auditTrail.jsonPath 不匹配")
check(trail.get("validatorPath") == "../research/scripts/validate_hsbc.py", "auditTrail.validatorPath 不匹配")

walk_numeric_arrays(history, "$.historicalFinancials", year_count)
field_sources = as_dict(data.get("fieldSources"))
check(bool(field_sources), "fieldSources：必须提供逐字段、逐年官方出处")
walk_field_sources(field_sources, "$.fieldSources", year_count)
walk_bilingual(data)
normalized_text = json.dumps(data, ensure_ascii=False)
for forbidden in ("originReferrer" + "=kimi", "项目" + "任务书", "根据" + "提示词", "作战" + "指令"):
    check(forbidden not in raw_text and forbidden not in normalized_text, f"全文件禁用字样扫描：不得出现 {forbidden}")

required_income = {
    "revenueTotal", "netInterestIncome", "nonInterestIncome", "feeAndCommissionIncome",
    "operatingExpensesTotal", "preProvisionOperatingProfit", "creditImpairmentLosses",
    "profitBeforeTax", "operatingMarginPct", "netProfitIFRS", "attributableOrdinaryProfit",
    "netInterestMarginPct", "costToIncomeRatioPct",
}
required_balance = {
    "loansAndAdvancesGross", "loanLossAllowance", "loansAndAdvancesNet",
    "investmentSecuritiesTotal", "interbankAssets", "totalAssets", "customerDeposits",
    "totalLiabilities", "ordinaryShareholdersEquity", "tangibleCommonEquity", "totalEquity",
    "riskWeightedAssets", "cashAndEquivalents", "termDepositsAndShortTermInvestments",
    "bankBorrowingsTotal", "leaseLiabilitiesTotal_IFRS16", "debtSecuritiesInIssue", "subordinatedLiabilities",
}
required_cash = {"operatingCashFlow_IFRS", "dividendsPaid", "shareBuybacks"}
required_kpis = {
    "netInterestMarginPct", "nonInterestIncomeSharePct", "costToIncomeRatioPct", "nplRatioPct",
    "provisionCoverageRatioPct", "creditCostBps", "cet1RatioPct", "loanToDepositRatioPct",
    "rotePct", "roePct", "tbvps", "bvps", "dps", "payoutRatioPct", "dilutedSharesMillion",
}
for section_name, section, required in (
    ("incomeStatement", income, required_income), ("balanceSheet", balance, required_balance),
    ("cashFlow", cash, required_cash), ("operationalKPIs", kpis, required_kpis),
):
    check(required <= set(section), f"{section_name}：缺少字段 {sorted(required - set(section))}")
    for key in set(section):
        check_numeric_series(section.get(key), f"{section_name}.{key}", year_count)
        check(key in as_dict(field_sources.get(section_name)), f"fieldSources.{section_name}.{key}：缺少逐年来源")

# 所有工作台展示的报表与排雷明细均须具有双语标签。
custom_labels = as_dict(history.get("customFieldLabels"))
for key, value in custom_labels.items():
    check_required_bilingual(value, f"customFieldLabels.{key}")
defined_common = set(required_income | required_balance | required_cash | required_kpis)
known_workbench_labels = defined_common | {"feeIncomeSharePct"}
for section_name, section in (("incomeStatement", income), ("balanceSheet", balance), ("cashFlow", cash), ("operationalKPIs", kpis)):
    for key in section:
        check(key in known_workbench_labels or key in custom_labels, f"{section_name}.{key}：缺少工作台双语标签")
for key in defined_common:
    # 核心键虽已有工作台内置标签，customFieldLabels 若提供仍须完整。
    if key in custom_labels:
        check_required_bilingual(custom_labels[key], f"customFieldLabels.{key}")

baselines = as_dict(data.get("calculationBaselines"))
baseline = as_dict(baselines.get("FY2022"))
check(finite(baseline.get("loansAndAdvancesGross")), "calculationBaselines.FY2022.loansAndAdvancesGross：必须为有限数字")
check(finite(baseline.get("ordinaryShareholdersEquity")), "calculationBaselines.FY2022.ordinaryShareholdersEquity：必须为有限数字")
check_required_bilingual(baseline.get("source"), "calculationBaselines.FY2022.source")

recomputed = {name: [] for name in ("nim", "creditCost", "stage3", "cet1", "cir", "ldr", "nonInterestShare", "feeShare", "roe")}
stage3_loans = as_dict(data.get("bankingRiskDetails")).get("stage3LoansGross")
stage3_allowance = as_dict(data.get("bankingRiskDetails")).get("stage3LoanLossAllowance")
cet1_capital = as_dict(data.get("bankingRiskDetails")).get("cet1Capital")
average_iea = as_dict(data.get("bankingRiskDetails")).get("averageInterestEarningAssets")
for detail_key, series in (("stage3LoansGross", stage3_loans), ("stage3LoanLossAllowance", stage3_allowance), ("cet1Capital", cet1_capital), ("averageInterestEarningAssets", average_iea)):
    check_numeric_series(series, f"bankingRiskDetails.{detail_key}", year_count)

for index in range(year_count):
    year = years[index]
    revenue = at(income.get("revenueTotal"), index)
    nii = at(income.get("netInterestIncome"), index)
    non_nii = at(income.get("nonInterestIncome"), index)
    fees = at(income.get("feeAndCommissionIncome"), index)
    opex = at(income.get("operatingExpensesTotal"), index)
    ppop = at(income.get("preProvisionOperatingProfit"), index)
    pbt = at(income.get("profitBeforeTax"), index)
    gross_loans = at(balance.get("loansAndAdvancesGross"), index)
    allowance = at(balance.get("loanLossAllowance"), index)
    net_loans = at(balance.get("loansAndAdvancesNet"), index)
    deposits = at(balance.get("customerDeposits"), index)
    rwa = at(balance.get("riskWeightedAssets"), index)
    ecl = at(income.get("creditImpairmentLosses"), index)
    stage3 = at(stage3_loans, index)
    stage3_ecl = at(stage3_allowance, index)
    ordinary_equity = at(balance.get("ordinaryShareholdersEquity"), index)
    ordinary_profit = at(income.get("attributableOrdinaryProfit"), index)
    previous_loans = baseline.get("loansAndAdvancesGross") if index == 0 else at(balance.get("loansAndAdvancesGross"), index - 1)
    previous_equity = baseline.get("ordinaryShareholdersEquity") if index == 0 else at(balance.get("ordinaryShareholdersEquity"), index - 1)
    avg_loans = average(previous_loans, gross_loans)

    close(add(nii, non_nii), revenue, f"{year} NII + Non-Interest = Revenue")
    close(subtract(revenue, opex), ppop, f"{year} Revenue - Opex = PPOP")
    close(subtract(gross_loans, allowance), net_loans, f"{year} Gross Loans - Allowance = Net Loans")
    close(percent(pbt, revenue), at(income.get("operatingMarginPct"), index), f"{year} PBT / Revenue = Operating Margin", 0.051)
    close(percent(opex, revenue), at(income.get("costToIncomeRatioPct"), index), f"{year} Opex / Revenue = CIR", 0.051)
    close(at(kpis.get("netInterestMarginPct"), index), at(income.get("netInterestMarginPct"), index), f"{year} NIM 跨表一致", 0.0)
    close(at(kpis.get("costToIncomeRatioPct"), index), at(income.get("costToIncomeRatioPct"), index), f"{year} CIR 跨表一致", 0.0)
    close(at(balance.get("investmentSecuritiesTotal"), index), at(balance.get("termDepositsAndShortTermInvestments"), index), f"{year} Financial Investments 兼容键一致", 0.0)
    close(add(at(balance.get("debtSecuritiesInIssue"), index), at(balance.get("subordinatedLiabilities"), index)), at(balance.get("bankBorrowingsTotal"), index), f"{year} Debt Securities + Subordinated Liabilities", 0.0)
    for field in ("cashAndEquivalents", "termDepositsAndShortTermInvestments", "bankBorrowingsTotal", "leaseLiabilitiesTotal_IFRS16"):
        check(finite(at(balance.get(field), index)), f"{year} balanceSheet.{field}：market-pulse 兼容键禁止 null")

    recomputed["nim"].append(percent(nii, at(average_iea, index)))
    recomputed["creditCost"].append(multiply(divide(ecl, avg_loans), 10000))
    recomputed["stage3"].append(percent(stage3, gross_loans))
    recomputed["cet1"].append(percent(at(cet1_capital, index), rwa))
    recomputed["cir"].append(percent(opex, revenue))
    recomputed["ldr"].append(percent(net_loans, deposits))
    recomputed["nonInterestShare"].append(percent(non_nii, revenue))
    recomputed["feeShare"].append(percent(fees, revenue))
    recomputed["roe"].append(percent(ordinary_profit, average(previous_equity, ordinary_equity)))
    close(percent(stage3_ecl, stage3), at(kpis.get("provisionCoverageRatioPct"), index), f"{year} Stage 3 allowance / Stage 3 loans", 0.051)

close(sum(as_dict(item).get("value") for item in history.get("revenueMix", []) if finite(as_dict(item).get("value"))), at(income.get("revenueTotal"), year_count - 1), "revenueMix 合计 = 最新财年 Revenue", 0.0)
check(len(history.get("revenueMix", [])) == 2, "revenueMix：必须仅含 NII 与 Non-Interest 两项")
for index, item in enumerate(history.get("revenueMix", [])):
    check_required_bilingual(as_dict(item).get("label"), f"revenueMix[{index}].label")

for key, series_name, tolerance in (
    ("nonInterestIncomeSharePct", "nonInterestShare", 0.051), ("feeIncomeSharePct", "feeShare", 0.051),
    ("creditCostBps", "creditCost", 0.051), ("nplRatioPct", "stage3", 0.051),
    ("cet1RatioPct", "cet1", 0.051), ("loanToDepositRatioPct", "ldr", 0.051),
):
    for index in range(year_count):
        close(at(kpis.get(key), index), at(recomputed[series_name], index), f"{years[index]} operationalKPIs.{key}", tolerance)
        check_precision(at(kpis.get(key), index), 1, f"{years[index]} operationalKPIs.{key}")
for index in range(year_count):
    close(at(kpis.get("roePct"), index), at(recomputed["roe"], index), f"{years[index]} 官方 RoE 与两点平均交叉核验", 0.21)

# TBVPS/BVPS 使用与年报 TNAV/BV 一致的期末普通股股数。
close(divide(at(balance.get("tangibleCommonEquity"), -1), shares), at(kpis.get("tbvps"), -1), "TCE / 期末股数 = 最新 TBVPS", 0.05)
close(divide(at(balance.get("ordinaryShareholdersEquity"), -1), shares), at(kpis.get("bvps"), -1), "Ordinary equity / 期末股数 = 最新 BVPS", 0.05)
check(finite(at(kpis.get("dilutedSharesMillion"), -1)) and at(kpis.get("dilutedSharesMillion"), -1) > 0, "KPI 加权平均摊薄股数必须为正；不得与 TBVPS 的期末股数口径混淆")

required_check_specs = {
    "bank_nim_resilience": {"direction": "higher", "green": 1.50, "yellow": 1.30, "unit": "pct", "series": "nim", "digits": 2, "tolerance": 0.011},
    "bank_credit_cost_and_ecl": {"direction": "lower", "green": 35, "yellow": 50, "unit": "bps", "series": "creditCost", "digits": 1, "tolerance": 0.051},
    "bank_stage3_npl_ratio": {"direction": "lower", "green": 2.0, "yellow": 3.0, "unit": "pct", "series": "stage3", "digits": 2, "tolerance": 0.011},
    "bank_cet1_capital_buffer": {"direction": "higher", "green": 14.0, "yellow": 13.0, "unit": "pct", "series": "cet1", "digits": 1, "tolerance": 0.051},
    "bank_cost_to_income_efficiency": {"direction": "lower", "green": 50.0, "yellow": 58.0, "unit": "pct", "series": "cir", "digits": 1, "tolerance": 0.051},
    "bank_loan_to_deposit_liquidity": {"direction": "lower", "green": 75.0, "yellow": 85.0, "unit": "pct", "series": "ldr", "digits": 1, "tolerance": 0.051},
}
forensic_items = data.get("forensicChecks")
check(isinstance(forensic_items, list), "forensicChecks：必须是数组")
forensic_items = forensic_items if isinstance(forensic_items, list) else []
forensics = {}
for index, item in enumerate(forensic_items):
    if not isinstance(item, dict):
        check(False, f"forensicChecks[{index}]：必须是对象")
        continue
    check_id = item.get("id")
    check(isinstance(check_id, str) and bool(check_id), f"forensicChecks[{index}].id：必须非空")
    if not isinstance(check_id, str):
        continue
    check(check_id not in forensics, f"forensicChecks：ID {check_id} 不得重复")
    forensics[check_id] = item
    for field in ("name", "calculation", "cpaCommentary", "source"):
        check_required_bilingual(item.get(field), f"{check_id}.{field}")
    for metric_name in as_dict(item.get("metrics")):
        check(metric_name in known_workbench_labels or metric_name in custom_labels, f"{check_id}.metrics.{metric_name}：缺少工作台双语标签")
    walk_numeric_arrays(as_dict(item.get("metrics")), f"$.forensicChecks.{check_id}.metrics", year_count)
check(set(forensics) == set(required_check_specs), f"六项排雷 ID 必须精确匹配；差异 {sorted(set(forensics) ^ set(required_check_specs))}")

for check_id, spec in required_check_specs.items():
    if check_id not in forensics:
        continue
    item = forensics[check_id]
    check(item.get("direction") == spec["direction"], f"{check_id}.direction 错误")
    check(item.get("unit") == spec["unit"], f"{check_id}.unit 错误")
    thresholds = as_dict(item.get("thresholds"))
    close(thresholds.get("green"), spec["green"], f"{check_id}.thresholds.green", 1e-9)
    close(thresholds.get("yellow"), spec["yellow"], f"{check_id}.thresholds.yellow", 1e-9)
    values = item.get("valuesByYear")
    check_numeric_series(values, f"{check_id}.valuesByYear", year_count)
    for index in range(year_count):
        actual = at(values, index)
        close(actual, at(recomputed[spec["series"]], index), f"{years[index]} {check_id} 独立复算", spec["tolerance"])
        check_precision(actual, spec["digits"], f"{years[index]} {check_id}.valuesByYear")
    latest = at(values, -1)
    close(item.get("latestValue"), latest, f"{check_id}.latestValue", 0.0)
    expected_status = status_for(latest, item.get("direction"), thresholds)
    check(expected_status is not None, f"{check_id}：无法判色")
    check(item.get("status") == expected_status, f"{check_id}.status：应为 {expected_status}，实际 {item.get('status')}")

# 排雷底数与报表原数逐项绑定；比率正确不能抵消底数来源错误。
metric_sources = {
    "bank_nim_resilience": {"netInterestIncome": income.get("netInterestIncome"), "averageInterestEarningAssets": average_iea},
    "bank_credit_cost_and_ecl": {"creditImpairmentLosses": income.get("creditImpairmentLosses"), "loansAndAdvancesGross": balance.get("loansAndAdvancesGross")},
    "bank_stage3_npl_ratio": {"stage3LoansGross": stage3_loans, "stage3LoanLossAllowance": stage3_allowance, "loansAndAdvancesGross": balance.get("loansAndAdvancesGross"), "loanLossAllowance": balance.get("loanLossAllowance")},
    "bank_cet1_capital_buffer": {"cet1Capital": cet1_capital, "riskWeightedAssets": balance.get("riskWeightedAssets")},
    "bank_cost_to_income_efficiency": {"operatingExpensesTotal": income.get("operatingExpensesTotal"), "revenueTotal": income.get("revenueTotal")},
    "bank_loan_to_deposit_liquidity": {"loansAndAdvancesNet": balance.get("loansAndAdvancesNet"), "customerDeposits": balance.get("customerDeposits")},
}
for check_id, sources in metric_sources.items():
    if check_id not in forensics:
        continue
    metrics = as_dict(forensics[check_id].get("metrics"))
    for metric_name, source_series in sources.items():
        check(metric_name in metrics, f"{check_id}.metrics：缺少底数 {metric_name}")
        for index in range(year_count):
            close(at(metrics.get(metric_name), index), at(source_series, index), f"{years[index]} {check_id}.metrics.{metric_name} 与官方原数一致", 0.0)
    if check_id == "bank_credit_cost_and_ecl":
        for index in range(year_count):
            previous = baseline.get("loansAndAdvancesGross") if index == 0 else at(balance.get("loansAndAdvancesGross"), index - 1)
            expected_average = average(previous, at(balance.get("loansAndAdvancesGross"), index))
            close(at(metrics.get("averageGrossCustomerLoans"), index), expected_average, f"{years[index]} 平均客户贷款独立复算", 0.051)

# 剩余收益模型独立逐年复算，禁止 FCFF 参数混入银行基准情景。
check(assumptions.get("valuationModel") == "residual_income", "银行估值必须启用 residual_income")
check(assumptions.get("projectionYears") == 5, "银行估值显性预测期必须为 5 年")
for field in ("baseBookValue", "baseRoePct", "roeTargetPct", "costOfEquityPct", "payoutRatioPct", "terminalGrowthPct"):
    check(finite(assumptions.get(field)), f"dcfAssumptionsBase.{field}：必须为有限数字")
check(assumptions.get("baseBookValue") == at(balance.get("tangibleCommonEquity"), -1), "baseBookValue 必须等于最新 TCE")
check(assumptions.get("baseRoePct") == at(kpis.get("rotePct"), -1), "baseRoePct 必须等于最新官方 ROTE")
check(assumptions.get("terminalGrowthPct", 100) < assumptions.get("costOfEquityPct", -100), "Ke 必须严格大于永续增长率")
fcff_fields = {"revenueCagr5YrBasePct", "grossMarginTargetPct", "ebitMarginTargetPct", "effectiveTaxRatePct", "capexPctOfRevenue", "daPctOfRevenue", "nwcChangePctOfRevenueDelta", "waccBasePct"}
check(not (fcff_fields & set(assumptions)), "银行 Residual Income 基准参数严禁混入 FCFF DCF 字段")
check_required_bilingual(assumptions.get("rationale"), "dcfAssumptionsBase.rationale")
ri_result = residual_income(assumptions, shares, meta.get("fxRateRmbToHkd"))
check(ri_result is not None and finite(ri_result["equityValue"]) and ri_result["equityValue"] > 0 and finite(ri_result["perShareHkd"]) and ri_result["perShareHkd"] > 0, "Residual Income 估值必须为有限正数")
if ri_result:
    check(0.05 < ri_result["perShareHkd"] / reference_price < 20, "估值与港元股价不得出现数量级或 7.8 倍币种错位")

promises = management.get("promises")
check(isinstance(promises, list), "managementCredibility.promises：必须是数组")
promises = promises if isinstance(promises, list) else []
check(len(promises) >= 8, f"管理层承诺至少 8 条，实际 {len(promises)}")
allowed_statuses = {"met", "exceeded", "partial", "missed", "delayed", "ongoing", "pending"}
scores = []
for index, promise in enumerate(promises):
    path = f"managementCredibility.promises[{index}]"
    if not isinstance(promise, dict):
        check(False, f"{path}：必须是对象")
        continue
    status = promise.get("status")
    check(status in allowed_statuses, f"{path}.status：不支持 {status!r}")
    if status in {"met", "exceeded"}:
        scores.append(100)
    elif status == "partial":
        scores.append(50)
    elif status in {"missed", "delayed"}:
        scores.append(0)
    for field in ("dateOrReportMade", "executive", "category", "promiseStatement", "targetPeriod", "targetMetric", "actualResult", "sourcePromise", "sourceActual", "verificationNote", "scoringMethod"):
        check_required_bilingual(promise.get(field), f"{path}.{field}")
    check(isinstance(promise.get("evidenceTier"), str) and promise.get("evidenceTier").startswith("T1"), f"{path}.evidenceTier：必须为 T1 官方证据")
    check(promise.get("achievementRatioPct") is None, f"{path}.achievementRatioPct：状态法评分必须保持 null，避免 ratio 覆盖状态分")
check_required_bilingual(management.get("verdict"), "managementCredibility.verdict")
expected_score = sum(scores) / len(scores) if scores else None
if scores:
    close(management.get("overallScorePct"), expected_score, "管理层已到期承诺平均分", 0.051)
    check_precision(management.get("overallScorePct"), 1, "managementCredibility.overallScorePct")
else:
    check(management.get("overallScorePct") is None, "无到期承诺时 overallScorePct 必须为 null")

behavioral = data.get("behavioralMoat")
check(isinstance(behavioral, list) and len(behavioral) == 3, "behavioralMoat：必须包含三大银行商业驱动")
for index, item in enumerate(behavioral if isinstance(behavioral, list) else []):
    for field in ("title", "psychologyLogic", "financialImpact", "source"):
        check_required_bilingual(as_dict(item).get(field), f"behavioralMoat[{index}].{field}")

sources = data.get("evidenceSources")
check(isinstance(sources, list) and len(sources) >= 4, "evidenceSources：至少列示四份官方材料/行情来源")
for index, item in enumerate(sources if isinstance(sources, list) else []):
    check_required_bilingual(as_dict(item).get("title"), f"evidenceSources[{index}].title")
    check_required_bilingual(as_dict(item).get("scope"), f"evidenceSources[{index}].scope")
    check(isinstance(as_dict(item).get("url"), str) and as_dict(item).get("url").startswith(("https://", "http://")), f"evidenceSources[{index}].url：必须是可访问 URL")

print("《HSBC 银行 CPA 数据、估值与双语完整性体检报告》")
print(f"公司：{as_dict(meta.get('name')).get('zh', meta.get('ticker', '0005.HK'))}（{meta.get('ticker', '0005.HK')}）")
print(f"期间：{', '.join(str(year) for year in years)}")
print(f"数值序列数：{numeric_arrays}")
print(f"双语对象数：{bilingual_objects}")
print(f"独立勾稽与复算断言数：{checks}")
print(f"管理层承诺：{len(promises)} 条")
print(f"会计排雷：{len(forensics)} 项")
if ri_result:
    print(f"基准剩余收益估值：股权价值 {ri_result['equityValue']:.1f} 百万美元；每股 {ri_result['perShareHkd']:.2f} 港元；P/TBV {ri_result['impliedPb']:.2f}x")
    print(f"市场参照：{reference_price:.2f} 港元；估值相对市价 {(ri_result['perShareHkd'] / reference_price - 1) * 100:+.1f}%")
if errors:
    print(f"结果：FAILED——发现 {len(errors)} 项问题")
    for number, error in enumerate(errors, 1):
        print(f"{number}. {error}")
    raise SystemExit(1)
print("结果：PASS——三表勾稽、兼容字段、六项排雷、Residual Income、管理层评分与双语完整性全部通过。")
