"""AIA 数据包的独立寿险 CPA 勾稽、排雷、估值与双语完整性体检。

仅依赖 Python 标准库；所有比率均从最终 1299.HK.json 的底层原数复算，
不导入 build_aia 或任何中间结果。财年数量严格锁定为 FY2023–FY2025。
"""
import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA_PATH = ROOT / "data" / "companies" / "1299.HK.json"

errors = []
checks = 0
bilingual_objects = 0
numeric_arrays = 0
counted_numeric_paths = set()


def check(condition, message):
    global checks
    checks += 1
    if not condition:
        errors.append(message)


def finite(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def close(actual, expected, label, tolerance=0.0):
    valid = finite(actual) and finite(expected) and math.isclose(
        actual, expected, rel_tol=0.0, abs_tol=tolerance
    )
    check(valid, f"{label}：独立复算应为 {expected}，实际为 {actual}，容差 {tolerance}")


def check_precision(value, digits, label):
    valid = finite(value) and math.isclose(value, round(value, digits), rel_tol=0.0, abs_tol=1e-9)
    check(valid, f"{label}：数值最多保留 {digits} 位小数，实际为 {value}")


def as_dict(value):
    return value if isinstance(value, dict) else {}


def at(series, index):
    return series[index] if isinstance(series, list) and -len(series) <= index < len(series) else None


def add(*values):
    return sum(values) if all(finite(value) for value in values) else None


def subtract(first, second):
    return first - second if finite(first) and finite(second) else None


def divide(numerator, denominator):
    return numerator / denominator if finite(numerator) and finite(denominator) and denominator != 0 else None


def multiply(first, second):
    return first * second if finite(first) and finite(second) else None


def average(first, second):
    return divide(add(first, second), 2)


def percent(numerator, denominator):
    return multiply(divide(numerator, denominator), 100)


def check_numeric_series(series, path, year_count=3):
    global numeric_arrays
    if path not in counted_numeric_paths:
        counted_numeric_paths.add(path)
        numeric_arrays += 1
    check(isinstance(series, list), f"{path}：必须是逐年数值数组")
    if not isinstance(series, list):
        return
    check(len(series) == year_count, f"{path}：应有 {year_count} 个逐年观测值，实际为 {len(series)}")
    for index, value in enumerate(series):
        check(finite(value), f"{path}[{index}]：必须为有限数字，实际为 {value!r}")


def walk_numeric_arrays(value, path, year_count=3):
    if isinstance(value, dict):
        for key, child in value.items():
            walk_numeric_arrays(child, f"{path}.{key}", year_count)
    elif isinstance(value, list):
        if not value or all(item is None or isinstance(item, (int, float, bool)) for item in value):
            check_numeric_series(value, path, year_count)
        else:
            for index, child in enumerate(value):
                walk_numeric_arrays(child, f"{path}[{index}]", year_count)


def walk_finite_scalars(value, path="$"):
    if isinstance(value, dict):
        for key, child in value.items():
            walk_finite_scalars(child, f"{path}.{key}")
    elif isinstance(value, list):
        for index, child in enumerate(value):
            walk_finite_scalars(child, f"{path}[{index}]")
    elif isinstance(value, (int, float)) and not isinstance(value, bool):
        check(math.isfinite(value), f"{path}：数值标量必须有限，实际为 {value!r}")


def walk_bilingual_and_keys(value, path="$"):
    global bilingual_objects
    if isinstance(value, dict):
        keys = set(value)
        check("tc" not in keys, f"{path}：不得含 tc 键")
        if keys & {"zh", "en"}:
            bilingual_objects += 1
            check(keys >= {"zh", "en"}, f"{path}：双语对象必须同时含 zh 和 en")
            for language in ("zh", "en"):
                text = value.get(language)
                check(isinstance(text, str) and bool(text.strip()), f"{path}.{language}：必须是非空字符串")
        for key, child in value.items():
            walk_bilingual_and_keys(child, f"{path}.{key}")
    elif isinstance(value, list):
        for index, child in enumerate(value):
            walk_bilingual_and_keys(child, f"{path}[{index}]")


def check_required_bilingual(value, path):
    check(isinstance(value, dict), f"{path}：必须是 zh/en 双语对象")
    if not isinstance(value, dict):
        return
    check(set(value) >= {"zh", "en"}, f"{path}：必须同时含 zh 和 en")
    for language in ("zh", "en"):
        text = value.get(language)
        check(isinstance(text, str) and bool(text.strip()), f"{path}.{language}：必须是非空字符串")


def nested_value(value, path):
    for part in path.split("."):
        value = as_dict(value).get(part)
    return value


def collect_series_paths(value, prefix=""):
    paths = set()
    if isinstance(value, dict):
        for key, child in value.items():
            child_prefix = f"{prefix}.{key}" if prefix else key
            paths |= collect_series_paths(child, child_prefix)
    elif isinstance(value, list):
        paths.add(prefix)
    return paths


def walk_field_sources(value, path, year_count=3):
    if isinstance(value, dict):
        for key, child in value.items():
            walk_field_sources(child, f"{path}.{key}", year_count)
    elif isinstance(value, list):
        check(len(value) == year_count, f"{path}：逐年来源列表应有 {year_count} 项，实际为 {len(value)}")
        for index, item in enumerate(value):
            check_required_bilingual(item, f"{path}[{index}]")
    else:
        check(False, f"{path}：来源节点必须是对象或三年来源数组")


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


def appraisal_value(assumptions, shares, fx, reference_price):
    required = (
        "projectionYears", "nbvHorizonYears", "baseEmbeddedValue", "baseVonb",
        "evMultiplierPct", "vonbGrowth5YrPct", "riskDiscountRatePct", "terminalGrowthPct",
    )
    if not all(finite(assumptions.get(key)) for key in required):
        return None
    projection_years = assumptions.get("projectionYears")
    horizon = assumptions.get("nbvHorizonYears")
    if not isinstance(projection_years, int) or isinstance(projection_years, bool) or projection_years < 1:
        return None
    if not isinstance(horizon, int) or isinstance(horizon, bool) or horizon < projection_years:
        return None
    if not finite(shares) or shares <= 0 or not finite(fx) or fx <= 0 or not finite(reference_price) or reference_price <= 0:
        return None
    base_ev = assumptions["baseEmbeddedValue"]
    base_vonb = assumptions["baseVonb"]
    discount_pct = assumptions["riskDiscountRatePct"]
    if base_ev <= 0 or base_vonb <= 0 or discount_pct <= -100:
        return None
    discount = discount_pct / 100
    current_vonb = base_vonb
    pv_new_business = 0.0
    annual_new_business = []
    for year in range(1, horizon + 1):
        growth_pct = assumptions["vonbGrowth5YrPct"] if year <= projection_years else assumptions["terminalGrowthPct"]
        current_vonb *= 1 + growth_pct / 100
        discounted = current_vonb / (1 + discount) ** year
        annual_new_business.append({"year": year, "vonb": current_vonb, "pv": discounted})
        pv_new_business += discounted
    adjusted_ev = base_ev * assumptions["evMultiplierPct"] / 100
    equity_value = adjusted_ev + pv_new_business
    per_share_hkd = equity_value / shares * fx
    return {
        "adjustedEmbeddedValue": adjusted_ev,
        "pvNewBusiness": pv_new_business,
        "equityValue": equity_value,
        "impliedPEV": divide(equity_value, base_ev),
        "nbvMultiple": divide(pv_new_business, base_vonb),
        "perShareHkd": per_share_hkd,
        "premiumPct": (per_share_hkd / reference_price - 1) * 100,
        "annualNewBusiness": annual_new_business,
    }


def rationale_has_number(text, expected):
    if not isinstance(text, str):
        return False
    tokens = re.findall(r"(?<![\d.])\d+(?:\.\d+)?", text.replace(",", ""))
    return str(expected) in tokens


try:
    raw_text = DATA_PATH.read_text(encoding="utf-8")
    data = json.loads(raw_text)
except (OSError, json.JSONDecodeError) as exc:
    print("《AIA 寿险 CPA 数据、精算、估值与双语完整性体检报告》")
    print(f"致命错误：{exc}")
    raise SystemExit(1)

if not isinstance(data, dict):
    print("《AIA 寿险 CPA 数据、精算、估值与双语完整性体检报告》")
    print("致命错误：JSON 顶层必须是对象。")
    raise SystemExit(1)

# 1) 顶层 Schema、三年时序、双语、禁用痕迹与全文件有限数字。
required_top = {
    "meta", "historicalFinancials", "insuranceActuarialDetails", "forensicChecks",
    "behavioralMoat", "dcfAssumptionsBase", "managementCredibility", "fieldSources",
    "calculationBaselines", "citations", "evidenceSources",
}
check(required_top <= set(data), f"顶层 Schema 缺少字段：{sorted(required_top - set(data))}")
meta = as_dict(data.get("meta"))
history = as_dict(data.get("historicalFinancials"))
income = as_dict(history.get("incomeStatement"))
balance = as_dict(history.get("balanceSheet"))
cash = as_dict(history.get("cashFlow"))
kpis = as_dict(history.get("operationalKPIs"))
actuarial = as_dict(data.get("insuranceActuarialDetails"))
management = as_dict(data.get("managementCredibility"))
assumptions = as_dict(data.get("dcfAssumptionsBase"))

years = meta.get("fiscalYears")
check(years == ["FY2023", "FY2024", "FY2025"], "研究区间必须严格为 FY2023、FY2024、FY2025")
years = years if isinstance(years, list) else []
year_count = 3
check(meta.get("schemaVersion") == "2.0", "meta.schemaVersion：必须为 2.0")
check(meta.get("ticker") == "1299.HK", "meta.ticker：必须为 1299.HK")
check(meta.get("accountingStandard") == "IFRS 17", "meta.accountingStandard：必须为 IFRS 17")
check(meta.get("reportingCurrency") == "USD", "meta.reportingCurrency：必须为 USD")
check(meta.get("tradingCurrency") == "HKD", "meta.tradingCurrency：必须为 HKD")
check(meta.get("unit") == "USD_Million", "meta.unit：必须为 USD_Million")
close(meta.get("fxRateRmbToHkd"), 7.78375, "meta.fxRateRmbToHkd（USD/HKD 兼容键）", 1e-9)

for path in (
    "meta.name", "meta.sector", "meta.tagline", "meta.unitLabel",
    "meta.moatSection.nav", "meta.moatSection.title", "meta.moatSection.note",
    "meta.gallerySummary.heroMetricLabel", "meta.gallerySummary.shortHook",
    "meta.gallerySummary.specimenMetric", "meta.gallerySummary.specimenSub",
):
    check_required_bilingual(nested_value(data, path), path)

snapshot = as_dict(meta.get("latestMarketSnapshot"))
shares = snapshot.get("dilutedSharesMillion")
reference_price = snapshot.get("referenceSharePriceHkd")
check(finite(shares) and shares > 0, "latestMarketSnapshot.dilutedSharesMillion：必须为正的期末股数")
check(finite(reference_price) and reference_price > 0, "latestMarketSnapshot.referenceSharePriceHkd：必须为正的港元股价")
check_required_bilingual(snapshot.get("source"), "latestMarketSnapshot.source")
trail = as_dict(meta.get("auditTrail"))
check(trail.get("reportPath") == "../research/raw-notes/aia_insurance_and_audit_report.md", "auditTrail.reportPath 不匹配")
check(trail.get("jsonPath") == "../data/companies/1299.HK.json", "auditTrail.jsonPath 不匹配")
check(trail.get("validatorPath") == "../research/scripts/validate_aia.py", "auditTrail.validatorPath 不匹配")

required_income = {
    "revenueTotal", "insuranceRevenue", "insuranceServiceExpenses", "netReinsuranceExpenses",
    "insuranceServiceResult", "netInvestmentResult", "profitBeforeTax", "netProfitIFRS",
    "operatingProfitAfterTax_OPAT", "csmReleaseToProfit", "operatingMarginPct",
}
required_balance = {
    "cashAndEquivalents", "financialInvestmentsTotal", "termDepositsAndShortTermInvestments",
    "totalAssets", "insuranceContractLiabilities", "contractualServiceMargin_CSM",
    "netCsmAfterTaxAndNci", "bankBorrowingsTotal", "leaseLiabilitiesTotal_IFRS16",
    "totalLiabilities", "shareholdersAllocatedEquity", "shareholdersEquity", "totalEquity",
    "comprehensiveEquity", "adjustedNetWorth_ANW", "valueOfInForce_VIF", "embeddedValue_EV",
}
required_cash = {
    "operatingCashFlow_IFRS", "underlyingFreeSurplusGeneration_UFSG",
    "netFreeSurplusGeneration_NFSG", "freeSurplus", "dividendsPaid", "shareBuybacks",
}
required_kpis = {
    "vonb", "vonbForMargin", "anp", "vonbMarginPct", "newBusinessCsm", "operatingRoevPct",
    "operatingRoePct", "evPerShare", "comprehensiveEquityPerShare", "opatPerShare", "dps",
    "lcsmCoverageRatioPct", "lcsmShareholderBasisCoverageRatioPct", "shareholderCapitalRatioPct",
    "dilutedSharesMillion", "periodEndSharesMillion",
}
sections = (
    ("incomeStatement", income, required_income),
    ("balanceSheet", balance, required_balance),
    ("cashFlow", cash, required_cash),
    ("operationalKPIs", kpis, required_kpis),
)
for section_name, section, required in sections:
    check(required <= set(section), f"{section_name}：缺少字段 {sorted(required - set(section))}")
    for key in section:
        check_numeric_series(section.get(key), f"historicalFinancials.{section_name}.{key}", year_count)

required_actuarial = {
    "csmOpening", "csmNewBusiness", "csmInterestAccretion", "csmVariancesAndAssumptions",
    "csmRelease", "csmFxAndOther", "csmClosing", "evOpening", "evVonb", "evExpectedReturn",
    "evOperatingVariance", "evEconomicAndOtherVariance", "evCapitalFlows", "evClosing",
    "evOperatingProfit", "operatingExperienceVariances", "operatingAssumptionChanges", "financeCosts",
    "lcsmAvailableCapital", "lcsmRequiredCapitalPCR", "shareholderCapitalResources", "evRequiredCapital",
    "shortTermInvestmentFluctuations", "otherNonOperatingItems", "evInterestRateDown50BpsImpact",
    "evEquityMarketDown10PctImpact", "lcsmInterestRateDown50BpsImpactPp", "segmentVonbByMarket",
}
check(required_actuarial <= set(actuarial), f"insuranceActuarialDetails：缺少字段 {sorted(required_actuarial - set(actuarial))}")
for key, value in actuarial.items():
    if key != "segmentVonbByMarket":
        check_numeric_series(value, f"insuranceActuarialDetails.{key}", year_count)
segments = as_dict(actuarial.get("segmentVonbByMarket"))
expected_segments = {"hongKong", "mainlandChina", "thailand", "singapore", "malaysia", "otherMarkets"}
check(set(segments) == expected_segments, f"分市场必须精确为六地；差异 {sorted(set(segments) ^ expected_segments)}")
for segment_id, segment in segments.items():
    check_required_bilingual(as_dict(segment).get("label"), f"segmentVonbByMarket.{segment_id}.label")
    for metric in ("vonb", "vonbForMargin", "vonbMarginPct"):
        check_numeric_series(as_dict(segment).get(metric), f"insuranceActuarialDetails.segmentVonbByMarket.{segment_id}.{metric}", year_count)

# 估值上下限不是时序数组，单独按两个有限边界校验；其余展示用数值序列均为三年。
for section_name, section, _ in sections:
    walk_numeric_arrays(section, f"historicalFinancials.{section_name}", year_count)
walk_numeric_arrays(actuarial, "insuranceActuarialDetails", year_count)
walk_finite_scalars(data)
walk_bilingual_and_keys(data)
for forbidden_pattern, description in (
    (r"\b(?:TBD|TODO|FIXME)\b", "TBD/TODO/FIXME"),
    (r"utm_", "utm_ 来源追踪参数"),
    (r"originReferrer", "originReferrer 来源追踪参数"),
    (r"ChatGPT|OpenAI|Claude|Kimi|Moonshot", "AI 产品或供应商痕迹"),
    (r"提示词|作战指令|项目任务书|作为\s*AI|AI\s*助手|语言模型", "AI 提示词痕迹"),
):
    check(re.search(forbidden_pattern, raw_text, flags=re.IGNORECASE) is None, f"全文件禁用痕迹扫描：不得出现 {description}")

# 2) market-pulse 六个兼容字段有限，且寿险映射口径精确。
for field in ("cashAndEquivalents", "termDepositsAndShortTermInvestments", "bankBorrowingsTotal", "leaseLiabilitiesTotal_IFRS16"):
    check_numeric_series(balance.get(field), f"historicalFinancials.balanceSheet.{field}", year_count)
for field in ("revenueTotal", "operatingMarginPct"):
    check_numeric_series(income.get(field), f"historicalFinancials.incomeStatement.{field}", year_count)
for index in range(year_count):
    close(at(income.get("revenueTotal"), index), at(income.get("insuranceRevenue"), index), f"FY{2023 + index} revenueTotal = insuranceRevenue")
    close(at(balance.get("termDepositsAndShortTermInvestments"), index), at(balance.get("financialInvestmentsTotal"), index), f"FY{2023 + index} termDeposits = financialInvestments")
close(shares, at(kpis.get("periodEndSharesMillion"), -1), "市场快照股数 = FY2025 期末股数")

# 3) 所有展示字段均有双语标签；fieldSources 与实际数值字段一一对应且逐年三项。
custom_labels = as_dict(history.get("customFieldLabels"))
check(bool(custom_labels), "historicalFinancials.customFieldLabels：不得为空")
for key, label in custom_labels.items():
    check_required_bilingual(label, f"customFieldLabels.{key}")
label_required_keys = set()
for _, section, _ in sections:
    label_required_keys |= set(section)
for key, value in actuarial.items():
    if key == "segmentVonbByMarket":
        for segment in as_dict(value).values():
            label_required_keys |= {metric for metric, series in as_dict(segment).items() if isinstance(series, list)}
    else:
        label_required_keys.add(key)
for key in sorted(label_required_keys):
    check(key in custom_labels, f"customFieldLabels：缺少三表/KPI/actuarial 字段 {key}")

statement_order = as_dict(history.get("statementOrder"))
tab_labels = as_dict(history.get("tabLabels"))
for section_name, section, _ in sections:
    order = statement_order.get(section_name)
    check(isinstance(order, list) and len(order) == len(section) and set(order) == set(section), f"statementOrder.{section_name}：必须完整且不重复地覆盖全部字段")
    check_required_bilingual(tab_labels.get(section_name), f"tabLabels.{section_name}")

field_sources = as_dict(data.get("fieldSources"))
check(bool(field_sources), "fieldSources：必须提供逐字段、逐年官方出处")
walk_field_sources(field_sources, "$.fieldSources", year_count)
expected_source_paths = set()
for section_name, section, _ in sections:
    expected_source_paths |= {f"{section_name}.{path}" for path in collect_series_paths(section)}
expected_source_paths |= {f"insuranceActuarialDetails.{path}" for path in collect_series_paths(actuarial)}
actual_source_paths = set()
for section_name, source_section in field_sources.items():
    actual_source_paths |= {f"{section_name}.{path}" for path in collect_series_paths(source_section)}
check(actual_source_paths == expected_source_paths, f"fieldSources 字段覆盖必须与实际数值序列一一对应；缺少 {sorted(expected_source_paths - actual_source_paths)}；多余 {sorted(actual_source_paths - expected_source_paths)}")

# 4–5) 三年寿险主表、CSM/EV 桥、OPAT 调节与核心精算比率。
baselines = as_dict(data.get("calculationBaselines"))
baseline = as_dict(baselines.get("FY2022"))
for key in ("csmClosing", "embeddedValue_EV", "shareholdersAllocatedEquity"):
    check(finite(baseline.get(key)), f"calculationBaselines.FY2022.{key}：必须为有限数字")
check_required_bilingual(baseline.get("source"), "calculationBaselines.FY2022.source")

recomputed_roev = []
for index in range(year_count):
    year = f"FY{2023 + index}"
    insurance_result = subtract(
        subtract(at(income.get("insuranceRevenue"), index), at(income.get("insuranceServiceExpenses"), index)),
        at(income.get("netReinsuranceExpenses"), index),
    )
    close(insurance_result, at(income.get("insuranceServiceResult"), index), f"{year} 保险服务结果")
    close(subtract(at(balance.get("totalAssets"), index), at(balance.get("totalLiabilities"), index)), at(balance.get("totalEquity"), index), f"{year} 资产 - 负债 = 总权益")
    close(add(at(balance.get("shareholdersEquity"), index), at(balance.get("netCsmAfterTaxAndNci"), index)), at(balance.get("comprehensiveEquity"), index), f"{year} 全面权益")
    close(add(at(balance.get("adjustedNetWorth_ANW"), index), at(balance.get("valueOfInForce_VIF"), index)), at(balance.get("embeddedValue_EV"), index), f"{year} EV = ANW + VIF", 2.0)

    csm_closing = add(
        at(actuarial.get("csmOpening"), index), at(actuarial.get("csmNewBusiness"), index),
        at(actuarial.get("csmInterestAccretion"), index), at(actuarial.get("csmVariancesAndAssumptions"), index),
        -at(actuarial.get("csmRelease"), index) if finite(at(actuarial.get("csmRelease"), index)) else None,
        at(actuarial.get("csmFxAndOther"), index),
    )
    close(csm_closing, at(actuarial.get("csmClosing"), index), f"{year} CSM 滚动恒等式", 2.0)
    previous_csm = baseline.get("csmClosing") if index == 0 else at(actuarial.get("csmClosing"), index - 1)
    close(at(actuarial.get("csmOpening"), index), previous_csm, f"{year} CSM 期初与上年期末链")
    close(at(actuarial.get("csmClosing"), index), at(balance.get("contractualServiceMargin_CSM"), index), f"{year} CSM 明细与资产负债表一致")
    close(at(actuarial.get("csmRelease"), index), at(income.get("csmReleaseToProfit"), index), f"{year} CSM 释放跨表一致")
    close(at(actuarial.get("csmNewBusiness"), index), at(kpis.get("newBusinessCsm"), index), f"{year} 新业务 CSM 跨表一致")

    ev_closing = add(
        at(actuarial.get("evOpening"), index), at(actuarial.get("evVonb"), index),
        at(actuarial.get("evExpectedReturn"), index), at(actuarial.get("evOperatingVariance"), index),
        at(actuarial.get("evEconomicAndOtherVariance"), index), at(actuarial.get("evCapitalFlows"), index),
    )
    close(ev_closing, at(actuarial.get("evClosing"), index), f"{year} EV 变动桥", 2.0)
    previous_ev = baseline.get("embeddedValue_EV") if index == 0 else at(actuarial.get("evClosing"), index - 1)
    close(at(actuarial.get("evOpening"), index), previous_ev, f"{year} EV 期初与上年期末链")
    close(at(actuarial.get("evClosing"), index), at(balance.get("embeddedValue_EV"), index), f"{year} EV 明细与资产负债表一致")
    close(at(actuarial.get("evVonb"), index), at(kpis.get("vonb"), index), f"{year} EV VONB 与 headline VONB 一致")
    close(add(at(actuarial.get("evVonb"), index), at(actuarial.get("evExpectedReturn"), index), at(actuarial.get("evOperatingVariance"), index)), at(actuarial.get("evOperatingProfit"), index), f"{year} EV 营运利润")
    close(add(at(actuarial.get("operatingExperienceVariances"), index), at(actuarial.get("operatingAssumptionChanges"), index), at(actuarial.get("financeCosts"), index)), at(actuarial.get("evOperatingVariance"), index), f"{year} EV 营运偏差构成")

    close(add(at(income.get("operatingProfitAfterTax_OPAT"), index), at(actuarial.get("shortTermInvestmentFluctuations"), index), at(actuarial.get("otherNonOperatingItems"), index)), at(income.get("netProfitIFRS"), index), f"{year} OPAT 至 IFRS 净利润调节", 2.0)
    close(percent(at(kpis.get("vonbForMargin"), index), at(kpis.get("anp"), index)), at(kpis.get("vonbMarginPct"), index), f"{year} VONB Margin（专用分子，非 headline）", 0.051)
    close(percent(at(actuarial.get("lcsmAvailableCapital"), index), at(actuarial.get("lcsmRequiredCapitalPCR"), index)), at(kpis.get("lcsmCoverageRatioPct"), index), f"{year} LCSM PCR 覆盖率", 0.51)
    close(divide(at(balance.get("embeddedValue_EV"), index), at(kpis.get("periodEndSharesMillion"), index)), at(kpis.get("evPerShare"), index), f"{year} EV / 期末股数", 0.011)
    previous_allocated_equity = baseline.get("shareholdersAllocatedEquity") if index == 0 else at(balance.get("shareholdersAllocatedEquity"), index - 1)
    close(percent(at(income.get("operatingProfitAfterTax_OPAT"), index), average(previous_allocated_equity, at(balance.get("shareholdersAllocatedEquity"), index))), at(kpis.get("operatingRoePct"), index), f"{year} Operating ROE（FY2022 起两点平均分配权益）", 0.051)
    close(percent(at(actuarial.get("evOperatingProfit"), index), at(actuarial.get("evOpening"), index)), at(kpis.get("operatingRoevPct"), index), f"{year} Operating ROEV", 0.051)
    recomputed_roev.append(percent(at(actuarial.get("evOperatingProfit"), index), at(actuarial.get("evOpening"), index)))
    close(percent(at(income.get("operatingProfitAfterTax_OPAT"), index), at(income.get("insuranceRevenue"), index)), at(income.get("operatingMarginPct"), index), f"{year} OPAT / 保险服务收入", 0.051)
    close(divide(at(balance.get("comprehensiveEquity"), index), at(kpis.get("periodEndSharesMillion"), index)), at(kpis.get("comprehensiveEquityPerShare"), index), f"{year} 每股全面权益", 0.011)
    close(divide(at(income.get("operatingProfitAfterTax_OPAT"), index), at(kpis.get("dilutedSharesMillion"), index)), at(kpis.get("opatPerShare"), index), f"{year} 每股摊薄 OPAT", 0.00011)
    close(percent(at(actuarial.get("shareholderCapitalResources"), index), at(actuarial.get("evRequiredCapital"), index)), at(kpis.get("shareholderCapitalRatioPct"), index), f"{year} 股东资本比率", 0.51)

revenue_mix = history.get("revenueMix")
check(isinstance(revenue_mix, list) and len(revenue_mix) == 6, "revenueMix：必须包含六个市场")
revenue_mix = revenue_mix if isinstance(revenue_mix, list) else []
mix_total = 0
for index, item in enumerate(revenue_mix):
    check_required_bilingual(as_dict(item).get("label"), f"revenueMix[{index}].label")
    value = as_dict(item).get("value")
    check(finite(value), f"revenueMix[{index}].value：必须为有限标量")
    if finite(value):
        mix_total += value
check(finite(history.get("revenueMixDenominator")), "revenueMixDenominator：必须为有限标量")
close(mix_total, history.get("revenueMixDenominator"), "revenueMix 合计 = revenueMixDenominator")
close(history.get("revenueMixDenominator"), 5877, "revenueMixDenominator 官方抵销前合计")
check_required_bilingual(history.get("revenueMixTitle"), "revenueMixTitle")
for index, segment_id in enumerate(("hongKong", "mainlandChina", "thailand", "singapore", "malaysia", "otherMarkets")):
    close(at(as_dict(segments.get(segment_id)).get("vonb"), -1), as_dict(at(revenue_mix, index)).get("value"), f"revenueMix 与 {segment_id} FY2025 headline VONB 一致")

# 6) 六项排雷全部直接由各自 metrics 重算，并核对 ID、方向、单位、阈值、精度与状态。
forensic_specs = {
    "ins_vonb_margin_quality": {"direction": "higher", "unit": "pct", "green": 50.0, "yellow": 40.0, "digits": 1, "tolerance": 0.051},
    "ins_csm_replenishment": {"direction": "higher", "unit": "x", "green": 1.25, "yellow": 1.0, "digits": 2, "tolerance": 0.011},
    "ins_opat_earnings_quality": {"direction": "lower", "unit": "pct", "green": 15.0, "yellow": 30.0, "digits": 1, "tolerance": 0.051},
    "ins_ufsg_capital_return_coverage": {"direction": "higher", "unit": "pct", "green": 90.0, "yellow": 75.0, "digits": 1, "tolerance": 0.051},
    "ins_ev_operating_variance": {"direction": "higher", "unit": "pct", "green": 13.0, "yellow": 10.0, "digits": 1, "tolerance": 0.051},
    "ins_lcsm_solvency_buffer": {"direction": "higher", "unit": "pct", "green": 220.0, "yellow": 180.0, "digits": 0, "tolerance": 0.51},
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
    metrics = as_dict(item.get("metrics"))
    check(bool(metrics), f"{check_id}.metrics：不得为空")
    for metric_name, series in metrics.items():
        check(metric_name in custom_labels, f"{check_id}.metrics.{metric_name}：缺少双语标签")
        check_numeric_series(series, f"forensicChecks.{check_id}.metrics.{metric_name}", year_count)
check(set(forensics) == set(forensic_specs), f"六项排雷 ID 必须精确匹配；差异 {sorted(set(forensics) ^ set(forensic_specs))}")

recomputed_forensics = {}
for check_id, spec in forensic_specs.items():
    item = forensics.get(check_id)
    if not item:
        continue
    check(item.get("direction") == spec["direction"], f"{check_id}.direction：必须精确为 {spec['direction']}")
    check(item.get("unit") == spec["unit"], f"{check_id}.unit：必须精确为 {spec['unit']}")
    thresholds = as_dict(item.get("thresholds"))
    check(set(thresholds) == {"green", "yellow"}, f"{check_id}.thresholds：必须仅含 green/yellow")
    close(thresholds.get("green"), spec["green"], f"{check_id}.thresholds.green", 1e-9)
    close(thresholds.get("yellow"), spec["yellow"], f"{check_id}.thresholds.yellow", 1e-9)
    metrics = as_dict(item.get("metrics"))
    recomputed = []
    for index in range(year_count):
        if check_id == "ins_vonb_margin_quality":
            value = percent(at(metrics.get("vonbForMargin"), index), at(metrics.get("anp"), index))
        elif check_id == "ins_csm_replenishment":
            value = divide(at(metrics.get("newBusinessCsm"), index), at(metrics.get("csmRelease"), index))
        elif check_id == "ins_opat_earnings_quality":
            opat = at(metrics.get("operatingProfitAfterTax_OPAT"), index)
            profit = at(metrics.get("netProfitIFRS"), index)
            value = percent(abs(opat - profit) if finite(opat) and finite(profit) else None, opat)
        elif check_id == "ins_ufsg_capital_return_coverage":
            value = percent(at(metrics.get("underlyingFreeSurplusGeneration_UFSG"), index), at(metrics.get("operatingProfitAfterTax_OPAT"), index))
        elif check_id == "ins_ev_operating_variance":
            value = percent(at(metrics.get("evOperatingProfit"), index), at(metrics.get("evOpening"), index))
        else:
            value = percent(at(metrics.get("lcsmAvailableCapital"), index), at(metrics.get("lcsmRequiredCapitalPCR"), index))
        recomputed.append(value)
    recomputed_forensics[check_id] = recomputed
    values = item.get("valuesByYear")
    check_numeric_series(values, f"forensicChecks.{check_id}.valuesByYear", year_count)
    for index in range(year_count):
        close(at(values, index), at(recomputed, index), f"FY{2023 + index} {check_id} 从 metrics 独立复算", spec["tolerance"])
        check_precision(at(values, index), spec["digits"], f"FY{2023 + index} {check_id}.valuesByYear")
    close(item.get("latestValue"), at(values, -1), f"{check_id}.latestValue = valuesByYear[-1]")
    close(item.get("latestValue"), at(recomputed, -1), f"{check_id}.latestValue 独立复算", spec["tolerance"])
    expected_status = status_for(at(recomputed, -1), item.get("direction"), thresholds)
    check(expected_status is not None, f"{check_id}：无法判色")
    check(item.get("status") == expected_status, f"{check_id}.status：应为 {expected_status}，实际 {item.get('status')}")

# 排雷底数必须回绑最终报表/精算明细，防止 metrics 自身形成孤立正确答案。
metric_sources = {
    "ins_vonb_margin_quality": {
        "vonbForMargin": kpis.get("vonbForMargin"), "anp": kpis.get("anp"), "headlineVonb": kpis.get("vonb"),
    },
    "ins_csm_replenishment": {"newBusinessCsm": actuarial.get("csmNewBusiness"), "csmRelease": actuarial.get("csmRelease")},
    "ins_opat_earnings_quality": {
        "operatingProfitAfterTax_OPAT": income.get("operatingProfitAfterTax_OPAT"),
        "netProfitIFRS": income.get("netProfitIFRS"),
        "shortTermInvestmentFluctuations": actuarial.get("shortTermInvestmentFluctuations"),
        "otherNonOperatingItems": actuarial.get("otherNonOperatingItems"),
    },
    "ins_ufsg_capital_return_coverage": {
        "underlyingFreeSurplusGeneration_UFSG": cash.get("underlyingFreeSurplusGeneration_UFSG"),
        "operatingProfitAfterTax_OPAT": income.get("operatingProfitAfterTax_OPAT"),
        "netFreeSurplusGeneration_NFSG": cash.get("netFreeSurplusGeneration_NFSG"),
        "dividendsPaid": cash.get("dividendsPaid"), "shareBuybacks": cash.get("shareBuybacks"),
    },
    "ins_ev_operating_variance": {
        "evOperatingProfit": actuarial.get("evOperatingProfit"), "evOpening": actuarial.get("evOpening"),
        "operatingExperienceVariances": actuarial.get("operatingExperienceVariances"),
        "operatingAssumptionChanges": actuarial.get("operatingAssumptionChanges"), "financeCosts": actuarial.get("financeCosts"),
    },
    "ins_lcsm_solvency_buffer": {
        "lcsmAvailableCapital": actuarial.get("lcsmAvailableCapital"),
        "lcsmRequiredCapitalPCR": actuarial.get("lcsmRequiredCapitalPCR"),
        "shareholderCapitalResources": actuarial.get("shareholderCapitalResources"),
        "evRequiredCapital": actuarial.get("evRequiredCapital"),
        "evInterestRateDown50BpsImpact": actuarial.get("evInterestRateDown50BpsImpact"),
        "evEquityMarketDown10PctImpact": actuarial.get("evEquityMarketDown10PctImpact"),
        "lcsmInterestRateDown50BpsImpactPp": actuarial.get("lcsmInterestRateDown50BpsImpactPp"),
    },
}
for check_id, sources in metric_sources.items():
    metrics = as_dict(as_dict(forensics.get(check_id)).get("metrics"))
    for metric_name, source_series in sources.items():
        check(metric_name in metrics, f"{check_id}.metrics：缺少底数 {metric_name}")
        for index in range(year_count):
            close(at(metrics.get(metric_name), index), at(source_series, index), f"FY{2023 + index} {check_id}.metrics.{metric_name} 回绑最终原数")
for index in range(year_count):
    margin_metrics = as_dict(as_dict(forensics.get("ins_vonb_margin_quality")).get("metrics"))
    close(add(at(margin_metrics.get("headlineVonb"), index), at(margin_metrics.get("nciAdjustment"), index), at(margin_metrics.get("pensionAdjustment"), index)), at(margin_metrics.get("vonbForMargin"), index), f"FY{2023 + index} headline VONB + NCI + pension = margin-basis VONB")
    opat_metrics = as_dict(as_dict(forensics.get("ins_opat_earnings_quality")).get("metrics"))
    opat = at(opat_metrics.get("operatingProfitAfterTax_OPAT"), index)
    profit = at(opat_metrics.get("netProfitIFRS"), index)
    close(at(opat_metrics.get("absoluteEarningsDeviation"), index), abs(opat - profit) if finite(opat) and finite(profit) else None, f"FY{2023 + index} OPAT 绝对偏离底数")

# 7) Appraisal Value：EV 倍数 + 十年新业务价值年末折现，无永续新业务项。
check(assumptions.get("valuationModel") == "appraisal_value", "估值模型必须为 appraisal_value")
check(assumptions.get("projectionYears") == 5, "projectionYears 必须为 5")
check(assumptions.get("nbvHorizonYears") == 10, "nbvHorizonYears 必须为 10")
for field in ("baseEmbeddedValue", "baseAdjustedNetWorth", "baseValueOfInForce", "baseVonb", "evMultiplierPct", "vonbGrowth5YrPct", "riskDiscountRatePct", "terminalGrowthPct"):
    check(finite(assumptions.get(field)), f"dcfAssumptionsBase.{field}：必须为有限数字")
close(assumptions.get("baseEmbeddedValue"), at(balance.get("embeddedValue_EV"), -1), "baseEV 与 FY2025 最终报表一致")
close(assumptions.get("baseAdjustedNetWorth"), at(balance.get("adjustedNetWorth_ANW"), -1), "baseANW 与 FY2025 最终报表一致")
close(assumptions.get("baseValueOfInForce"), at(balance.get("valueOfInForce_VIF"), -1), "baseVIF 与 FY2025 最终报表一致")
close(assumptions.get("baseVonb"), at(kpis.get("vonb"), -1), "baseVONB 与 FY2025 headline VONB 一致")
close(assumptions.get("evMultiplierPct"), 100.0, "基准 EV multiplier")
fcff_fields = {"revenueCagr5YrBasePct", "grossMarginTargetPct", "ebitMarginTargetPct", "effectiveTaxRatePct", "capexPctOfRevenue", "daPctOfRevenue", "nwcChangePctOfRevenueDelta", "waccBasePct", "baseBookValue", "costOfEquityPct"}
check(not (fcff_fields & set(assumptions)), "Appraisal Value 基准参数严禁混入 FCFF 或银行 Residual Income 字段")
check_required_bilingual(assumptions.get("rationale"), "dcfAssumptionsBase.rationale")
comparables = as_dict(assumptions.get("comparableMultiples"))
peers = comparables.get("peers")
check(isinstance(peers, list) and len(peers) >= 2 and all(isinstance(peer, str) and peer.strip() for peer in peers), "comparableMultiples.peers：必须至少列示两家同业")
for range_key in ("targetPEVRange", "targetPOPATRange"):
    bounds = comparables.get(range_key)
    check(isinstance(bounds, list) and len(bounds) == 2, f"comparableMultiples.{range_key}：必须为两个上下限")
    if isinstance(bounds, list) and len(bounds) == 2:
        check(all(finite(bound) for bound in bounds), f"comparableMultiples.{range_key}：上下限必须有限")
        if all(finite(bound) for bound in bounds):
            check(bounds[0] < bounds[1], f"comparableMultiples.{range_key}：下限必须小于上限")

av_result = appraisal_value(assumptions, shares, meta.get("fxRateRmbToHkd"), reference_price)
check(av_result is not None, "Appraisal Value 参数不足，无法独立复算")
if av_result:
    check(len(av_result["annualNewBusiness"]) == 10, "Appraisal Value 必须逐年复算十期新业务价值")
    for annual in av_result["annualNewBusiness"]:
        check(finite(annual["vonb"]) and finite(annual["pv"]), f"第 {annual['year']} 年 VONB 与折现值必须有限")
    expected_displays = (
        ("pvNewBusiness", 50321, 0.51, "十年新业务现值 50,321"),
        ("equityValue", 127132, 0.51, "总评估价值 127,132"),
        ("impliedPEV", 1.66, 0.011, "隐含 P/EV 1.66x"),
        ("nbvMultiple", 9.12, 0.011, "NBV 倍数 9.12x"),
        ("perShareHkd", 94.18, 0.011, "每股价值 94.18 港元"),
        ("premiumPct", 34.6, 0.051, "较参考价溢价 34.6%"),
    )
    for result_key, displayed, tolerance, label in expected_displays:
        close(av_result[result_key], displayed, label, tolerance)
    for language in ("zh", "en"):
        rationale_text = as_dict(assumptions.get("rationale")).get(language)
        for displayed in ("50321", "127132", "1.66", "9.12", "94.18", "34.6"):
            check(rationale_has_number(rationale_text, displayed), f"rationale.{language}：缺少或未交叉匹配数字 {displayed}")
    check(0.05 < av_result["perShareHkd"] / reference_price < 20, "估值与股价不得出现数量级或币种错位")

# 8) 管理层承诺：14 条、11 条到期全 met、3 条 ongoing；未到期剔除分母。
promises = management.get("promises")
check(isinstance(promises, list), "managementCredibility.promises：必须是数组")
promises = promises if isinstance(promises, list) else []
check(len(promises) == 14, f"管理层承诺必须恰好 14 条，实际 {len(promises)}")
allowed_statuses = {"met", "exceeded", "partial", "missed", "delayed", "ongoing", "pending"}
promise_ids = set()
scores = []
due_count = 0
ongoing_count = 0
pending_count = 0
for index, promise in enumerate(promises):
    path = f"managementCredibility.promises[{index}]"
    if not isinstance(promise, dict):
        check(False, f"{path}：必须是对象")
        continue
    promise_id = promise.get("id")
    check(isinstance(promise_id, str) and bool(promise_id), f"{path}.id：必须非空")
    check(promise_id not in promise_ids, f"{path}.id：不得重复")
    promise_ids.add(promise_id)
    status = promise.get("status")
    check(status in allowed_statuses, f"{path}.status：不支持 {status!r}")
    if status in {"ongoing", "pending"}:
        if status == "ongoing":
            ongoing_count += 1
        else:
            pending_count += 1
    else:
        due_count += 1
        check(status == "met", f"{path}：11 条已到期承诺必须全部为 met，实际 {status}")
        scores.append(100 if status in {"met", "exceeded"} else 50 if status == "partial" else 0)
    for field in ("dateOrReportMade", "executive", "category", "promiseStatement", "targetPeriod", "targetMetric", "actualResult", "sourcePromise", "sourceActual", "verificationNote", "scoringMethod"):
        check_required_bilingual(promise.get(field), f"{path}.{field}")
    check(isinstance(promise.get("evidenceTier"), str) and promise.get("evidenceTier").startswith("T1"), f"{path}.evidenceTier：必须为 T1 官方证据")
    check(promise.get("achievementRatioPct") is None, f"{path}.achievementRatioPct：状态法评分必须保持 null")
check(due_count == 11, f"已到期承诺必须为 11 条，实际 {due_count}")
check(ongoing_count == 3, f"ongoing 承诺必须为 3 条，实际 {ongoing_count}")
check(pending_count == 0, f"pending 承诺必须为 0 条，实际 {pending_count}")
check_required_bilingual(management.get("verdict"), "managementCredibility.verdict")
expected_score = sum(scores) / len(scores) if scores else None
close(management.get("overallScorePct"), expected_score, "管理层评分（ongoing/pending 剔除分母）", 0.0)
close(management.get("overallScorePct"), 100.0, "managementCredibility.overallScorePct = 100")

# 9) 三项行为护城河、证据 URL、citations 与审计路径。
behavioral = data.get("behavioralMoat")
check(isinstance(behavioral, list) and len(behavioral) == 3, "behavioralMoat：必须恰好包含三项")
for index, item in enumerate(behavioral if isinstance(behavioral, list) else []):
    for field in ("title", "psychologyLogic", "financialImpact", "source"):
        check_required_bilingual(as_dict(item).get(field), f"behavioralMoat[{index}].{field}")

citations = as_dict(data.get("citations"))
for key in ("statementConvention", "actuarialConvention", "marketPulseCompatibility"):
    check_required_bilingual(citations.get(key), f"citations.{key}")
sources = data.get("evidenceSources")
check(isinstance(sources, list) and len(sources) >= 3, "evidenceSources：至少列示三份官方材料/行情来源")
source_urls = set()
for index, item in enumerate(sources if isinstance(sources, list) else []):
    check_required_bilingual(as_dict(item).get("title"), f"evidenceSources[{index}].title")
    check_required_bilingual(as_dict(item).get("scope"), f"evidenceSources[{index}].scope")
    url = as_dict(item).get("url")
    check(isinstance(url, str) and re.match(r"^https://[^\s]+$", url) is not None, f"evidenceSources[{index}].url：必须是有效 HTTPS URL")
    if isinstance(url, str):
        check(url not in source_urls, f"evidenceSources[{index}].url：不得重复")
        source_urls.add(url)

print("《AIA 寿险 CPA 数据、精算、估值与双语完整性体检报告》")
print(f"公司：{as_dict(meta.get('name')).get('zh', meta.get('ticker', '1299.HK'))}（{meta.get('ticker', '1299.HK')}）")
print(f"期间：{', '.join(str(year) for year in years)}")
print(f"数值序列数：{numeric_arrays}")
print(f"双语对象数：{bilingual_objects}")
print(f"独立勾稽与复算断言数：{checks}")
print(f"管理层承诺：{len(promises)} 条（已到期 {due_count}；ongoing {ongoing_count}；pending {pending_count}）")
print(f"会计排雷：{len(forensics)} 项")
if av_result:
    print(f"基准 Appraisal Value：十年新业务现值 {av_result['pvNewBusiness']:.0f} 百万美元；总股权价值 {av_result['equityValue']:.0f} 百万美元")
    print(f"估值结果：P/EV {av_result['impliedPEV']:.2f}x；NBV 倍数 {av_result['nbvMultiple']:.2f}x；每股 {av_result['perShareHkd']:.2f} 港元；相对 {reference_price:.2f} 港元参考价 {av_result['premiumPct']:+.1f}%")
if errors:
    print(f"结果：FAILED——发现 {len(errors)} 项问题")
    for number, error in enumerate(errors, 1):
        print(f"{number}. {error}")
    raise SystemExit(1)
print("结果：PASS——顶层 Schema、三表与精算勾稽、兼容字段、逐年来源、六项排雷、Appraisal Value、管理层评分及双语完整性全部通过。")
