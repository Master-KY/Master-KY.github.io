"""Apple 数据包的独立 CPA 勾稽、排雷复算与双语完整性体检。

仅依赖 Python 标准库。所有指标均从最终 JSON 的报表原数重新计算，
不导入或信任 build_aapl 的任何中间结果；财年数量完全由 meta.fiscalYears 决定。
"""
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA_PATH = ROOT / "data" / "companies" / "AAPL.US.json"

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
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
    )


def close(actual, expected, label, tolerance=0.11):
    valid = (
        finite(actual)
        and finite(expected)
        and math.isclose(actual, expected, rel_tol=0.0, abs_tol=tolerance)
    )
    check(valid, f"{label}：独立复算应为 {expected}，实际为 {actual}，容差 {tolerance}")


def check_precision(value, digits, label):
    valid = finite(value) and math.isclose(
        value, round(value, digits), rel_tol=0.0, abs_tol=1e-9
    )
    check(valid, f"{label}：数值最多保留 {digits} 位小数，实际为 {value}")


def at(series, index):
    if isinstance(series, list) and 0 <= index < len(series):
        return series[index]
    return None


def add(*values):
    return sum(values) if all(finite(value) for value in values) else None


def subtract(first, second):
    return first - second if finite(first) and finite(second) else None


def multiply(first, second):
    return first * second if finite(first) and finite(second) else None


def divide(numerator, denominator):
    if finite(numerator) and finite(denominator) and denominator != 0:
        return numerator / denominator
    return None


def average(first, second):
    return divide(add(first, second), 2)


def percent(numerator, denominator):
    return multiply(divide(numerator, denominator), 100)


def as_dict(value):
    return value if isinstance(value, dict) else {}


def check_numeric_series(series, path, year_count):
    global numeric_arrays
    numeric_arrays += 1
    check(isinstance(series, list), f"{path}：必须是数值数组")
    if not isinstance(series, list):
        return
    check(
        len(series) == year_count,
        f"{path}：应有 {year_count} 个逐年观测值，实际为 {len(series)}",
    )
    for index, value in enumerate(series):
        check(
            value is None or finite(value),
            f"{path}[{index}]：只允许有限数字或 null，实际为 {value!r}",
        )


def walk_numeric_arrays(value, path, year_count):
    """只扫描明确的历史/排雷区域，避免误伤 targetPERange 等估值参数。"""
    if isinstance(value, dict):
        for key, child in value.items():
            walk_numeric_arrays(child, f"{path}.{key}", year_count)
    elif isinstance(value, list):
        if all(
            item is None
            or (isinstance(item, (int, float)) and not isinstance(item, bool))
            for item in value
        ):
            check_numeric_series(value, path, year_count)
        else:
            for index, child in enumerate(value):
                walk_numeric_arrays(child, f"{path}[{index}]", year_count)


def walk_field_sources(value, path, year_count):
    if isinstance(value, dict):
        for key, child in value.items():
            walk_field_sources(child, f"{path}.{key}", year_count)
    elif isinstance(value, list):
        check(
            len(value) == year_count,
            f"{path}：逐年来源列表应有 {year_count} 项，实际为 {len(value)}",
        )
        # 列表本身即逐年来源；不再把来源内部的资料清单误判为时间序列。


def walk_bilingual(value, path="$"):
    global bilingual_objects
    if isinstance(value, dict):
        keys = set(value)
        if keys & {"zh", "en"}:
            bilingual_objects += 1
            check(keys >= {"zh", "en"}, f"{path}：双语对象必须同时含 zh 和 en")
            for language in ("zh", "en"):
                text = value.get(language)
                check(
                    isinstance(text, str) and bool(text.strip()),
                    f"{path}.{language}：必须是非空字符串",
                )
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
        check(
            isinstance(text, str) and bool(text.strip()),
            f"{path}.{language}：必须是非空字符串",
        )


def status_for(value, direction, thresholds):
    if not finite(value) or not isinstance(thresholds, dict):
        return None
    green = thresholds.get("green")
    yellow = thresholds.get("yellow")
    if not finite(green) or not finite(yellow):
        return None
    if direction == "higher":
        if value >= green:
            return "green"
        if value >= yellow:
            return "yellow"
        return "red"
    if direction == "lower":
        if value <= green:
            return "green"
        if value <= yellow:
            return "yellow"
        return "red"
    return None


try:
    raw_text = DATA_PATH.read_text(encoding="utf-8")
    data = json.loads(raw_text)
except (OSError, json.JSONDecodeError) as exc:
    print("《Apple CPA 数据与双语完整性体检报告》")
    print(f"致命错误：{exc}")
    raise SystemExit(1)

if not isinstance(data, dict):
    print("《Apple CPA 数据与双语完整性体检报告》")
    print("致命错误：JSON 顶层必须是对象。")
    raise SystemExit(1)

meta = as_dict(data.get("meta"))
history = as_dict(data.get("historicalFinancials"))
income = as_dict(history.get("incomeStatement"))
balance = as_dict(history.get("balanceSheet"))
cash = as_dict(history.get("cashFlow"))
kpis = as_dict(history.get("operationalKPIs"))
management = as_dict(data.get("managementCredibility"))

years = meta.get("fiscalYears")
check(isinstance(years, list) and len(years) > 0, "meta.fiscalYears：必须是非空财年列表")
years = years if isinstance(years, list) else []
year_count = len(years)
for index, year in enumerate(years):
    check(isinstance(year, str) and bool(year.strip()), f"meta.fiscalYears[{index}]：必须是非空字符串")
check(len(set(years)) == year_count, "meta.fiscalYears：财年不得重复")

check(meta.get("ticker") == "AAPL.US", "meta.ticker：必须为 AAPL.US")
check(meta.get("accountingStandard") == "US GAAP", "meta.accountingStandard：必须为 US GAAP")
check(meta.get("reportingCurrency") == "USD", "meta.reportingCurrency：必须为 USD")
check(meta.get("tradingCurrency") == "USD", "meta.tradingCurrency：必须为 USD")
check(meta.get("unit") == "USD_Million", "meta.unit：必须为 USD_Million")
check(
    finite(meta.get("fxRateRmbToHkd")) and meta.get("fxRateRmbToHkd") == 1.0,
    "meta.fxRateRmbToHkd：美元记账且美元交易时必须严格为有限数字 1.0",
)

check(isinstance(data.get("historicalFinancials"), dict), "historicalFinancials：必须是对象")
walk_numeric_arrays(history, "$.historicalFinancials", year_count)
check(isinstance(data.get("fieldSources"), dict), "fieldSources：必须是逐年来源对象")
walk_field_sources(data.get("fieldSources"), "$.fieldSources", year_count)
walk_bilingual(data)

normalized_text = json.dumps(data, ensure_ascii=False)
for forbidden in ("originReferrer" + "=kimi", "项目" + "任务书", "根据" + "提示词"):
    check(
        forbidden not in raw_text and forbidden not in normalized_text,
        f"全文件禁用字样扫描：不得出现 {forbidden}",
    )

required_income = {
    "revenueTotal", "revenueProducts", "revenueServices", "revenueGreaterChina",
    "costOfSales", "productsCostOfSales", "servicesCostOfSales", "grossProfit",
    "productsGrossProfit", "servicesGrossProfit", "grossMarginPct",
    "grossMarginProductsPct", "grossMarginServicesPct", "researchAndDevelopmentExp",
    "sgaExp", "operatingProfitEBIT", "operatingMarginPct", "netProfitIFRS",
    "shareBasedCompensation", "depreciationAndAmortization",
}
required_balance = {
    "cashAndEquivalents", "termDepositsAndShortTermInvestments",
    "currentMarketableSecurities", "noncurrentMarketableSecurities",
    "commercialPaper", "currentTermDebt", "noncurrentTermDebt",
    "bankBorrowingsTotal", "operatingLeaseLiabilitiesCurrent",
    "operatingLeaseLiabilitiesNoncurrent", "leaseLiabilitiesTotal_IFRS16",
    "tradeReceivables", "vendorNonTradeReceivables", "inventoryNet",
    "tradePayables", "totalEquity",
}
required_cash = {
    "operatingCashFlow_IFRS", "capexPPE", "freeCashFlow", "dividendsPaid", "shareBuybacks",
}
required_kpis = {
    "servicesRevenueSharePct", "servicesGrossProfitSharePct",
    "greaterChinaRevenueSharePct", "dilutedSharesMillion",
    "cashConversionCycleDays", "roePct",
}
for section_name, section, required in (
    ("incomeStatement", income, required_income),
    ("balanceSheet", balance, required_balance),
    ("cashFlow", cash, required_cash),
    ("operationalKPIs", kpis, required_kpis),
):
    check(required <= set(section), f"{section_name}：缺少字段 {sorted(required - set(section))}")

baselines = as_dict(data.get("calculationBaselines"))
baseline = as_dict(baselines.get("FY2022"))
check(bool(baseline), "calculationBaselines.FY2022：必须提供首年平均值计算基期")
for field in ("inventoryNet", "tradeReceivables", "tradePayables", "totalEquity"):
    check(finite(baseline.get(field)), f"calculationBaselines.FY2022.{field}：必须是有限数字")

recomputed = {
    "cashQuality": [],
    "dioDays": [],
    "dsoDays": [],
    "dpoDays": [],
    "cccDays": [],
    "debtToEquity": [],
    "sbcToNetIncomePct": [],
    "sbcToBuybacksPct": [],
    "greaterChinaPct": [],
    "servicesGrossProfitSharePct": [],
    "servicesRevenueSharePct": [],
    "roePct": [],
}

for index in range(year_count):
    year = years[index] if index < len(years) else f"第 {index + 1} 年"
    revenue = at(income.get("revenueTotal"), index)
    products_revenue = at(income.get("revenueProducts"), index)
    services_revenue = at(income.get("revenueServices"), index)
    china_revenue = at(income.get("revenueGreaterChina"), index)
    cost = at(income.get("costOfSales"), index)
    products_cost = at(income.get("productsCostOfSales"), index)
    services_cost = at(income.get("servicesCostOfSales"), index)
    gross_profit = at(income.get("grossProfit"), index)
    products_gp = at(income.get("productsGrossProfit"), index)
    services_gp = at(income.get("servicesGrossProfit"), index)
    products_margin = at(income.get("grossMarginProductsPct"), index)
    services_margin = at(income.get("grossMarginServicesPct"), index)
    rd_expense = at(income.get("researchAndDevelopmentExp"), index)
    sga_expense = at(income.get("sgaExp"), index)
    ebit = at(income.get("operatingProfitEBIT"), index)
    net_income = at(income.get("netProfitIFRS"), index)
    sbc = at(income.get("shareBasedCompensation"), index)
    ocf = at(cash.get("operatingCashFlow_IFRS"), index)
    capex = at(cash.get("capexPPE"), index)
    fcf = at(cash.get("freeCashFlow"), index)
    buybacks = at(cash.get("shareBuybacks"), index)

    # 三表核心勾稽。
    close(add(products_revenue, services_revenue), revenue, f"{year} Products + Services = Revenue")
    close(subtract(revenue, cost), gross_profit, f"{year} Revenue - Cost = Gross Profit")
    close(add(products_cost, services_cost), cost, f"{year} Products Cost + Services Cost = Cost")
    close(add(products_gp, services_gp), gross_profit, f"{year} Products GP + Services GP = GP")
    close(subtract(products_revenue, products_cost), products_gp, f"{year} Products Revenue - Products Cost = Products GP")
    close(subtract(services_revenue, services_cost), services_gp, f"{year} Services Revenue - Services Cost = Services GP")
    close(subtract(subtract(gross_profit, rd_expense), sga_expense), ebit, f"{year} GP - R&D - SG&A = EBIT")
    close(subtract(ocf, capex), fcf, f"{year} OCF - CapEx = FCF")

    # 分部毛利率披露至 0.1%，故允许多至 0.05 个百分点的毛利率舍入误差。
    expected_products_gp = multiply(products_revenue, divide(products_margin, 100))
    expected_services_gp = multiply(services_revenue, divide(services_margin, 100))
    products_tolerance = abs(products_revenue) * 0.0005 + 0.11 if finite(products_revenue) else 0.11
    services_tolerance = abs(services_revenue) * 0.0005 + 0.11 if finite(services_revenue) else 0.11
    close(products_gp, expected_products_gp, f"{year} Products 收入 × 披露毛利率 = Products GP", products_tolerance)
    close(services_gp, expected_services_gp, f"{year} Services 收入 × 披露毛利率 = Services GP", services_tolerance)

    # 净现金桥四项不得为 null，并由资产负债表附注明细独立加总。
    for field in (
        "cashAndEquivalents", "termDepositsAndShortTermInvestments",
        "bankBorrowingsTotal", "leaseLiabilitiesTotal_IFRS16",
    ):
        check(finite(at(balance.get(field), index)), f"{year} balanceSheet.{field}：必须是有限数字，禁止 null")
    close(
        add(
            at(balance.get("currentMarketableSecurities"), index),
            at(balance.get("noncurrentMarketableSecurities"), index),
        ),
        at(balance.get("termDepositsAndShortTermInvestments"), index),
        f"{year} 流动 + 非流动有价证券 = 广义短期投资",
    )
    close(
        add(
            at(balance.get("commercialPaper"), index),
            at(balance.get("currentTermDebt"), index),
            at(balance.get("noncurrentTermDebt"), index),
        ),
        at(balance.get("bankBorrowingsTotal"), index),
        f"{year} Commercial Paper + 流动债务 + 非流动债务 = 全部有息债务",
    )
    close(
        add(
            at(balance.get("operatingLeaseLiabilitiesCurrent"), index),
            at(balance.get("operatingLeaseLiabilitiesNoncurrent"), index),
        ),
        at(balance.get("leaseLiabilitiesTotal_IFRS16"), index),
        f"{year} 流动 + 非流动经营租赁负债 = 租赁负债总额",
    )

    inventory = at(balance.get("inventoryNet"), index)
    trade_ar = at(balance.get("tradeReceivables"), index)
    trade_ap = at(balance.get("tradePayables"), index)
    equity = at(balance.get("totalEquity"), index)
    total_debt = at(balance.get("bankBorrowingsTotal"), index)
    if index == 0:
        previous_inventory = baseline.get("inventoryNet")
        previous_ar = baseline.get("tradeReceivables")
        previous_ap = baseline.get("tradePayables")
        previous_equity = baseline.get("totalEquity")
    else:
        previous_inventory = at(balance.get("inventoryNet"), index - 1)
        previous_ar = at(balance.get("tradeReceivables"), index - 1)
        previous_ap = at(balance.get("tradePayables"), index - 1)
        previous_equity = at(balance.get("totalEquity"), index - 1)

    # CCC 只使用 tradeReceivables，绝不混入 vendorNonTradeReceivables。
    dio = divide(multiply(average(previous_inventory, inventory), 365), products_cost)
    dso = divide(multiply(average(previous_ar, trade_ar), 365), revenue)
    dpo = divide(multiply(average(previous_ap, trade_ap), 365), products_cost)
    ccc = subtract(add(dio, dso), dpo)

    recomputed["cashQuality"].append(divide(subtract(ocf, capex), net_income))
    recomputed["dioDays"].append(dio)
    recomputed["dsoDays"].append(dso)
    recomputed["dpoDays"].append(dpo)
    recomputed["cccDays"].append(ccc)
    recomputed["debtToEquity"].append(divide(total_debt, equity))
    recomputed["sbcToNetIncomePct"].append(percent(sbc, net_income))
    recomputed["sbcToBuybacksPct"].append(percent(sbc, buybacks))
    recomputed["greaterChinaPct"].append(percent(china_revenue, revenue))
    recomputed["servicesGrossProfitSharePct"].append(percent(services_gp, gross_profit))
    recomputed["servicesRevenueSharePct"].append(percent(services_revenue, revenue))
    recomputed["roePct"].append(percent(net_income, average(previous_equity, equity)))

# operationalKPIs 同样从报表原数复算，不信任 JSON 中已填结果。
kpi_expectations = {
    "servicesRevenueSharePct": "servicesRevenueSharePct",
    "servicesGrossProfitSharePct": "servicesGrossProfitSharePct",
    "greaterChinaRevenueSharePct": "greaterChinaPct",
    "cashConversionCycleDays": "cccDays",
    "roePct": "roePct",
}
for kpi_name, recomputed_name in kpi_expectations.items():
    series = kpis.get(kpi_name)
    expected_series = recomputed[recomputed_name]
    for index in range(year_count):
        year = years[index]
        close(at(series, index), at(expected_series, index), f"{year} operationalKPIs.{kpi_name}", 0.051)
        check_precision(at(series, index), 1, f"{year} operationalKPIs.{kpi_name}")

required_check_specs = {
    "fcf_cash_quality": {
        "direction": "higher", "green": 0.95, "yellow": 0.80, "unit": "x",
        "series": "cashQuality", "digits": 2, "tolerance": 0.0051,
    },
    "negative_working_capital_ccc": {
        "direction": "lower", "green": 0, "yellow": 15, "unit": "days",
        "series": "cccDays", "digits": 1, "tolerance": 0.051,
    },
    "capital_return_equity_leverage": {
        "direction": "lower", "green": 1.5, "yellow": 3.0, "unit": "x",
        "series": "debtToEquity", "digits": 2, "tolerance": 0.0051,
    },
    "sbc_buyback_dilution_offset": {
        "direction": "lower", "green": 12, "yellow": 25, "unit": "pct",
        "series": "sbcToNetIncomePct", "digits": 1, "tolerance": 0.051,
    },
    "greater_china_geo_risk": {
        "direction": "lower", "green": 15, "yellow": 25, "unit": "pct",
        "series": "greaterChinaPct", "digits": 1, "tolerance": 0.051,
    },
    "services_profit_concentration": {
        "direction": "lower", "green": 35, "yellow": 50, "unit": "pct",
        "series": "servicesGrossProfitSharePct", "digits": 1, "tolerance": 0.051,
    },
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
    check(isinstance(check_id, str) and bool(check_id), f"forensicChecks[{index}].id：必须是非空字符串")
    if not isinstance(check_id, str):
        continue
    check(check_id not in forensics, f"forensicChecks：ID {check_id} 不得重复")
    forensics[check_id] = item
    check_numeric_series(item.get("valuesByYear"), f"$.forensicChecks.{check_id}.valuesByYear", year_count)
    metrics = item.get("metrics")
    check(isinstance(metrics, dict), f"{check_id}.metrics：必须是对象")
    walk_numeric_arrays(metrics, f"$.forensicChecks.{check_id}.metrics", year_count)

check(
    set(forensics) == set(required_check_specs),
    f"六项排雷 ID 必须精确匹配；差异为 {sorted(set(forensics) ^ set(required_check_specs))}",
)

for check_id, spec in required_check_specs.items():
    if check_id not in forensics:
        continue
    item = forensics[check_id]
    check(item.get("direction") == spec["direction"], f"{check_id}.direction：必须为 {spec['direction']}")
    check(item.get("unit") == spec["unit"], f"{check_id}.unit：必须为 {spec['unit']}")
    thresholds = as_dict(item.get("thresholds"))
    close(thresholds.get("green"), spec["green"], f"{check_id}.thresholds.green", 1e-9)
    close(thresholds.get("yellow"), spec["yellow"], f"{check_id}.thresholds.yellow", 1e-9)

    values = item.get("valuesByYear")
    expected_series = recomputed[spec["series"]]
    for index in range(year_count):
        year = years[index]
        actual = at(values, index)
        close(actual, at(expected_series, index), f"{year} {check_id} 独立复算", spec["tolerance"])
        check_precision(actual, spec["digits"], f"{year} {check_id}.valuesByYear")

    if isinstance(values, list) and values:
        latest = values[-1]
        close(item.get("latestValue"), latest, f"{check_id}.latestValue = valuesByYear 最后值", 0.0)
        check_precision(item.get("latestValue"), spec["digits"], f"{check_id}.latestValue")
        expected_status = status_for(latest, item.get("direction"), thresholds)
        check(expected_status is not None, f"{check_id}：direction/thresholds/latestValue 无法判色")
        if expected_status is not None:
            check(item.get("status") == expected_status, f"{check_id}.status：应为 {expected_status}，实际为 {item.get('status')}")
    else:
        check(False, f"{check_id}.valuesByYear：不得为空，无法核对 latestValue/status")

# 若 metrics 提供报表底数，则逐项与报表原数核对；SBC/回购比为强制复算项。
direct_metric_sources = {
    "fcf_cash_quality": {
        "operatingCashFlow_IFRS": cash.get("operatingCashFlow_IFRS"),
        "capexPPE": cash.get("capexPPE"),
        "freeCashFlow": cash.get("freeCashFlow"),
        "netProfitIFRS": income.get("netProfitIFRS"),
    },
    "negative_working_capital_ccc": {
        "inventoryNet": balance.get("inventoryNet"),
        "tradeReceivables": balance.get("tradeReceivables"),
        "tradePayables": balance.get("tradePayables"),
        "productsCostOfSales": income.get("productsCostOfSales"),
        "revenueTotal": income.get("revenueTotal"),
    },
    "capital_return_equity_leverage": {
        "bankBorrowingsTotal": balance.get("bankBorrowingsTotal"),
        "totalEquity": balance.get("totalEquity"),
    },
    "sbc_buyback_dilution_offset": {
        "shareBasedCompensation": income.get("shareBasedCompensation"),
        "netProfitIFRS": income.get("netProfitIFRS"),
        "shareBuybacks": cash.get("shareBuybacks"),
    },
    "greater_china_geo_risk": {
        "revenueGreaterChina": income.get("revenueGreaterChina"),
        "revenueTotal": income.get("revenueTotal"),
    },
    "services_profit_concentration": {
        "servicesGrossProfit": income.get("servicesGrossProfit"),
        "grossProfit": income.get("grossProfit"),
    },
}
for check_id, metric_sources in direct_metric_sources.items():
    if check_id not in forensics:
        continue
    metrics = as_dict(forensics[check_id].get("metrics"))
    for metric_name, source_series in metric_sources.items():
        if metric_name not in metrics:
            continue
        for index in range(year_count):
            close(
                at(metrics.get(metric_name), index),
                at(source_series, index),
                f"{years[index]} {check_id}.metrics.{metric_name} 与报表原数一致",
                0.0,
            )

if "negative_working_capital_ccc" in forensics:
    metrics = as_dict(forensics["negative_working_capital_ccc"].get("metrics"))
    for metric_name, recomputed_name in (
        ("dioDays", "dioDays"), ("dsoDays", "dsoDays"), ("dpoDays", "dpoDays"),
    ):
        if metric_name not in metrics:
            continue
        for index in range(year_count):
            close(
                at(metrics.get(metric_name), index),
                at(recomputed[recomputed_name], index),
                f"{years[index]} CCC.metrics.{metric_name} 独立复算",
                0.051,
            )

if "sbc_buyback_dilution_offset" in forensics:
    metrics = as_dict(forensics["sbc_buyback_dilution_offset"].get("metrics"))
    check("sbcToBuybacksPct" in metrics, "sbc_buyback_dilution_offset.metrics：必须含 sbcToBuybacksPct")
    for index in range(year_count):
        actual = at(metrics.get("sbcToBuybacksPct"), index)
        close(actual, at(recomputed["sbcToBuybacksPct"], index), f"{years[index]} SBC / Share Buybacks", 0.051)
        check_precision(actual, 1, f"{years[index]} metrics.sbcToBuybacksPct")

promises = management.get("promises")
check(isinstance(promises, list), "managementCredibility.promises：必须是数组")
promises = promises if isinstance(promises, list) else []
check(len(promises) >= 6, f"管理层承诺至少 6 条，实际为 {len(promises)}")
allowed_statuses = {"met", "exceeded", "missed", "delayed", "ongoing", "pending"}
scored_statuses = []
for index, promise in enumerate(promises):
    path = f"managementCredibility.promises[{index}]"
    if not isinstance(promise, dict):
        check(False, f"{path}：必须是对象")
        continue
    status = promise.get("status")
    check(status in allowed_statuses, f"{path}.status：不支持的状态 {status!r}")
    if status in {"met", "exceeded"}:
        scored_statuses.append(100)
    elif status in {"missed", "delayed"}:
        scored_statuses.append(0)
    evidence_tier = promise.get("evidenceTier")
    check(
        isinstance(evidence_tier, str) and evidence_tier.startswith(("T1", "T2")),
        f"{path}.evidenceTier：必须以 T1 或 T2 开头",
    )
    for field in ("scoringMethod", "verificationNote", "sourcePromise", "sourceActual"):
        check_required_bilingual(promise.get(field), f"{path}.{field}")

overall_score = management.get("overallScorePct")
if scored_statuses:
    expected_score = sum(scored_statuses) / len(scored_statuses)
    close(overall_score, expected_score, "管理层已到期承诺平均分", 0.051)
    check_precision(overall_score, 1, "managementCredibility.overallScorePct")
else:
    check(overall_score is None, "没有 met/exceeded/missed/delayed 项目时，overallScorePct 必须为 null")

print("《Apple CPA 数据与双语完整性体检报告》")
name = as_dict(meta.get("name")).get("zh", meta.get("ticker", "AAPL.US"))
print(f"公司：{name}（{meta.get('ticker', 'AAPL.US')}）")
print(f"期间：{', '.join(str(year) for year in years)}")
print(f"数值序列数：{numeric_arrays}")
print(f"双语对象数：{bilingual_objects}")
print(f"独立勾稽与复算断言数：{checks}")
print(f"管理层承诺：{len(promises)} 条")
print(f"会计排雷：{len(forensics)} 项")
if errors:
    print(f"结果：FAILED——发现 {len(errors)} 项问题")
    for number, error in enumerate(errors, 1):
        print(f"{number}. {error}")
    raise SystemExit(1)
print("结果：PASS——三表勾稽、净现金桥、六项排雷、KPI、管理层评分与双语完整性全部通过。")
