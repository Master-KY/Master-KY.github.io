#!/usr/bin/env python3
"""GS.US 独立 CPA、双语 Schema、六项排雷与 Residual Income 体检。

仅使用 Python 标准库。所有财务结果均由 GS.US.json 原始字段复算；
不把指令中的示例数字当作预期值，也不信任已存储的比率、灯号或评分。
"""

import json
import math
import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
DATA_PATH = ROOT / "data" / "companies" / "GS.US.json"
REPORT_PATH = ROOT / "research" / "raw-notes" / "goldman_ib_and_audit_report.md"
YEARS = ["FY2023", "FY2024", "FY2025"]

errors = []
checks = 0
bilingual_objects = 0
numeric_arrays = 0

TOP_LEVEL = {
    "meta", "historicalFinancials", "investmentBankingRiskDetails",
    "forensicChecks", "behavioralMoat", "dcfAssumptionsBase",
    "managementCredibility", "fieldSources", "calculationBaselines",
    "citations", "evidenceSources",
}
META_KEYS = {
    "schemaVersion", "ticker", "name", "sector", "tagline", "gallerySummary",
    "moatSection", "accountingStandard", "reportingCurrency", "tradingCurrency",
    "fxRateRmbToHkd", "unit", "unitLabel", "fiscalYears", "overviewKpis",
    "latestMarketSnapshot", "auditTrail",
}
INCOME_KEYS = {
    "revenueTotal", "investmentBankingFees", "ficcNetRevenues",
    "equitiesNetRevenues", "gbmOtherNetRevenues", "gbmSegmentNetRevenues",
    "awmManagementAndOtherFees", "awmIncentiveAndOtherRevenues",
    "awmSegmentNetRevenues", "platformSolutionsNetRevenues", "netInterestIncome",
    "nonInterestRevenues", "provisionForCreditLosses", "compensationAndBenefits",
    "nonCompensationExpenses", "operatingExpensesTotal", "profitBeforeTax",
    "operatingMarginPct", "incomeTaxExpense", "netProfitIFRS",
    "preferredStockDividends", "attributableOrdinaryProfit", "shareBasedCompensation",
}
BALANCE_KEYS = {
    "cashAndEquivalents", "termDepositsAndShortTermInvestments", "tradingAssets",
    "collateralizedAgreementsAssets", "loansNet", "goodwillAndIntangiblesNet",
    "totalAssets", "deposits", "bankBorrowingsTotal", "leaseLiabilitiesTotal_IFRS16",
    "totalLiabilities", "preferredStockEquity", "ordinaryShareholdersEquity",
    "tangibleCommonEquity", "totalEquity", "riskWeightedAssetsStandardized",
}
CASH_KEYS = {
    "operatingCashFlow_IFRS", "dividendsPaidCommon", "dividendsPaidPreferred",
    "shareBuybacks", "totalCommonCapitalReturn",
}
UNDISCLOSED_CASH_KEYS = {
    "dividendsPaidCommon", "dividendsPaidPreferred", "totalCommonCapitalReturn",
}
KPI_KEYS = {
    "roeCommonPct", "roteCommonPct", "compensationRatioPct", "efficiencyRatioPct",
    "awmRevenueSharePct", "cet1StandardizedPct", "cet1AdvancedPct", "slrRatioPct",
    "averageDailyVarUsdMillion", "level3AssetsUsdMillion", "level3ToCommonEquityPct",
    "assetsUnderSupervisionUsdBillion", "bvpsUsd", "tbvpsUsd",
    "periodEndBvpsSharesMillion", "dilutedSharesMillion", "epsDilutedUsd", "dpsCommonUsd",
}
RISK_NUMERIC_KEYS = {
    "ibAdvisoryFees", "ibEquityUnderwritingFees", "ibDebtUnderwritingFees",
    "ficcIntermediation", "ficcFinancing", "equitiesIntermediation", "equitiesFinancing",
    "cet1CapitalStandardized", "cet1RequirementMinPct", "slrLeverageExposureUsdBillion",
    "level1AssetsUsdMillion", "level2AssetsUsdMillion", "level3AssetsUsdMillion",
    "tier1CapitalUsdMillion", "unsecuredShortTermBorrowings",
    "unsecuredLongTermBorrowings", "awmIncentiveFees",
    "awmPrivateBankingAndLending", "awmInvestments",
}
RISK_KEYS = RISK_NUMERIC_KEYS | {"averageDailyVarByCategory"}
VAR_CATEGORY_KEYS = {
    "interestRate", "equityPrice", "currencyRates", "commodityPrices",
    "diversificationEffect",
}
SECTION_KEYS = {
    "incomeStatement": INCOME_KEYS,
    "balanceSheet": BALANCE_KEYS,
    "cashFlow": CASH_KEYS,
    "operationalKPIs": KPI_KEYS,
}
HISTORY_KEYS = {
    "incomeStatement", "balanceSheet", "cashFlow", "operationalKPIs", "revenueMix",
    "revenueMixTitle", "tabLabels", "customFieldLabels", "statementOrder",
}
FORENSIC_KEYS = {
    "id", "name", "formula", "direction", "unit", "valuesByYear", "latestValue",
    "thresholds", "status", "metrics", "calculation", "cpaCommentary", "source",
}
PROMISE_KEYS = {
    "id", "dateOrReportMade", "executive", "category", "promiseStatement",
    "targetPeriod", "targetMetric", "actualResult", "achievementRatioPct", "status",
    "sourcePromise", "sourceActual", "evidenceTier", "verificationNote", "scoringMethod",
}
DCF_KEYS = {
    "valuationModel", "projectionYears", "baseBookValue", "baseRoePct", "roeTargetPct",
    "costOfEquityPct", "payoutRatioPct", "terminalGrowthPct", "comparableMultiples",
    "rationale",
}
FCFF_FIELDS = {
    "revenueCagr5YrBasePct", "grossMarginTargetPct", "ebitMarginTargetPct",
    "effectiveTaxRatePct", "capexPctOfRevenue", "daPctOfRevenue",
    "nwcChangePctOfRevenueDelta", "waccBasePct",
}
FORENSIC_SPECS = {
    "ib_comp_to_revenue_ratio": {
        "direction": "lower", "green": 33.0, "yellow": 37.0, "digits": 1,
        "tolerance": 0.051, "metrics": ("compensationAndBenefits", "revenueTotal"),
    },
    "ib_efficiency_ratio": {
        "direction": "lower", "green": 62.0, "yellow": 68.0, "digits": 1,
        "tolerance": 0.051, "metrics": ("operatingExpensesTotal", "revenueTotal"),
    },
    "ib_awm_revenue_durability": {
        "direction": "higher", "green": 30.0, "yellow": 25.0, "digits": 1,
        "tolerance": 0.051, "metrics": ("awmSegmentNetRevenues", "revenueTotal"),
    },
    "ib_level3_fair_value_opacity": {
        "direction": "lower", "green": 20.0, "yellow": 30.0, "digits": 2,
        "tolerance": 0.0051, "metrics": ("level3AssetsUsdMillion", "ordinaryShareholdersEquity"),
    },
    "ib_cet1_capital_buffer": {
        "direction": "higher", "green": 14.0, "yellow": 13.0, "digits": 1,
        "tolerance": 0.051, "metrics": ("cet1CapitalStandardized", "riskWeightedAssetsStandardized"),
    },
    "ib_slr_leverage_headroom": {
        "direction": "higher", "green": 5.5, "yellow": 5.2, "digits": 1,
        "tolerance": 0.051, "metrics": ("tier1CapitalUsdMillion", "slrLeverageExposureUsdBillion"),
    },
}


def check(condition, message):
    global checks
    checks += 1
    if not condition:
        errors.append(message)


def finite(value):
    try:
        return (
            isinstance(value, (int, float))
            and not isinstance(value, bool)
            and math.isfinite(value)
        )
    except (TypeError, OverflowError):
        return False


def as_dict(value):
    return value if isinstance(value, dict) else {}


def at(series, index):
    if isinstance(series, list) and -len(series) <= index < len(series):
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


def percent(numerator, denominator):
    return multiply(divide(numerator, denominator), 100)


def average(first, second):
    return divide(add(first, second), 2)


def safe_sum(values):
    return sum(values) if isinstance(values, list) and all(finite(v) for v in values) else None


def close(actual, expected, label, tolerance=0.11):
    valid = (
        finite(actual) and finite(expected)
        and math.isclose(actual, expected, rel_tol=0.0, abs_tol=tolerance)
    )
    check(valid, f"{label}：独立复算应为 {expected}，实际为 {actual}，容差 {tolerance}")


def exact(actual, expected, label):
    check(actual == expected, f"{label}：应为 {expected!r}，实际为 {actual!r}")


def check_precision(value, digits, label):
    valid = finite(value) and math.isclose(
        value, round(value, digits), rel_tol=0.0, abs_tol=1e-9
    )
    check(valid, f"{label}：最多保留 {digits} 位小数，实际为 {value}")


def exact_keys(value, required, path, optional=()):
    check(isinstance(value, dict), f"{path}：必须是对象")
    if not isinstance(value, dict):
        return
    actual = set(value)
    missing = set(required) - actual
    extra = actual - set(required) - set(optional)
    check(not missing, f"{path}：缺少键 {sorted(missing)}")
    check(not extra, f"{path}：存在 Schema 外键 {sorted(extra)}")


def bilingual(value, path):
    check(isinstance(value, dict), f"{path}：必须是 zh/en 双语对象")
    if not isinstance(value, dict):
        return
    exact(set(value), {"zh", "en"}, f"{path} 语言键")
    for language in ("zh", "en"):
        text = value.get(language)
        check(isinstance(text, str) and bool(text.strip()), f"{path}.{language}：必须是非空字符串")
    english = value.get("en")
    if isinstance(english, str):
        check(not re.search(r"[\u3400-\u9fff]", english), f"{path}.en：含有未翻译中文")


def walk_bilingual(value, path="$"):
    global bilingual_objects
    if isinstance(value, dict):
        check("tc" not in value, f"{path}：禁止 tc 键")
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
    check(isinstance(series, list), f"{path}：必须是三年数值数组")
    if not isinstance(series, list):
        return
    exact(len(series), 3, f"{path} 长度")
    for index, value in enumerate(series):
        if allow_null and value is None:
            continue
        check(finite(value), f"{path}[{index}]：必须是有限数字，实际为 {value!r}")


def status_for(value, direction, thresholds):
    if not finite(value) or not isinstance(thresholds, dict):
        return None
    green, yellow = thresholds.get("green"), thresholds.get("yellow")
    if not finite(green) or not finite(yellow):
        return None
    if direction == "lower":
        return "green" if value <= green else "yellow" if value <= yellow else "red"
    if direction == "higher":
        return "green" if value >= green else "yellow" if value >= yellow else "red"
    return None


def has_number(text, value, digits=1, flexible=False):
    if not isinstance(text, str) or not finite(value):
        return False
    precision = (0, 1, 2) if flexible else (digits,)
    candidates = set()
    for places in precision:
        candidates.update({
            f"{value:,.{places}f}", f"{value:.{places}f}",
            f"{value:+,.{places}f}", f"{value:+.{places}f}",
        })
    if flexible:
        candidates.update({f"{abs(value):,.1f}", f"{abs(value):.1f}"})
    return any(candidate in text for candidate in candidates)


def first_sentence(text, language):
    if not isinstance(text, str):
        return ""
    stripped = text.strip()
    if language == "zh":
        return re.split(r"[。！？!?]", stripped, maxsplit=1)[0]
    return re.split(r"(?<=[.!?])\s+", stripped, maxsplit=1)[0]


def source_text(source):
    source = as_dict(source)
    return " ".join(
        source.get(language, "") for language in ("zh", "en")
        if isinstance(source.get(language), str)
    )


def field_source_text(field_sources, section, key):
    sources = as_dict(field_sources.get(section)).get(key)
    if isinstance(sources, dict):
        return source_text(sources)
    if isinstance(sources, list):
        return " ".join(source_text(source) for source in sources)
    return ""


def check_official_source(source, path, year=None):
    bilingual(source, path)
    text = source_text(source)
    check(bool(re.search(r"\b10-K\b", text, re.I)), f"{path}：必须标明官方 Form 10-K")
    check(bool(re.search(r"https://www\.sec\.gov/Archives/edgar/data/\d+/\d+/[^\s；;]+", text, re.I)),
          f"{path}：必须包含可核验的 SEC Archives 官方 HTTPS URL")
    if year:
        check(year[-4:] in text, f"{path}：必须标明对应财年 {year}")
    check(
        bool(re.search(r"\bpp?\.\s*\d+|printed\s+pages?\s*\d+|印刷页|印刷頁", text, re.I)),
        f"{path}：缺少官方印刷页码",
    )
    check(
        bool(re.search(r"\bitem\b|\bnote\b|consolidated|statement|附注|附註|报表|報表", text, re.I)),
        f"{path}：缺少 Item、Note 或报表定位",
    )
    check(
        bool(re.search(r"USD|US\$|美元|million|百万|百萬|percent|百分比", text, re.I)),
        f"{path}：缺少单位口径",
    )
    check(
        bool(re.search(
            r"sign|signed|positive|negative|absolute|as reported|正負|正负|正数|正數|"
            r"负数|負數|绝对值|絕對值|原符号|原符號|原表", text, re.I
        )),
        f"{path}：缺少正负号或原表列示口径",
    )
    check(
        bool(re.search(
            r"derived|calculated|recomputed|reported|disclosed|衍生|复算|復算|计算|計算|"
            r"官方披露|原表|原始", text, re.I
        )),
        f"{path}：未说明官方披露或衍生复算属性",
    )
    check(
        bool(re.search(
            r"recast|restated|reclassified|comparative|as reported|as presented|"
            r"重列|重述|重分类|重分類|比较|比較|原披露|未重列|未重述", text, re.I
        )),
        f"{path}：未说明重列或比较数口径",
    )


def reject_constant(value):
    raise ValueError(f"JSON 禁止非有限常量：{value}")


def run_residual_income(input_value):
    """逐行复刻 dcf.js runResidualIncome，包括覆盖顺序与所有边界。"""
    if not isinstance(input_value, dict):
        raise ValueError("Residual Income input must be an object")
    assumptions = input_value.get("assumptions")
    if not isinstance(assumptions, dict):
        raise ValueError("assumptions must be an object")

    required = (
        "projectionYears", "roeTargetPct", "costOfEquityPct",
        "payoutRatioPct", "terminalGrowthPct",
    )
    for field in required:
        if not finite(assumptions.get(field)):
            raise ValueError(f"assumptions.{field} must be finite")

    base_bv = (
        input_value.get("baseBookValue")
        if finite(input_value.get("baseBookValue"))
        else assumptions.get("baseBookValue")
    )
    if finite(input_value.get("baseRoePct")):
        base_roe = input_value.get("baseRoePct")
    elif finite(assumptions.get("baseRoePct")):
        base_roe = assumptions.get("baseRoePct")
    else:
        base_roe = assumptions.get("roeTargetPct")

    shares = input_value.get("dilutedSharesMillion")
    fx = input_value.get("fxRateRmbToHkd")
    years_value = assumptions.get("projectionYears")
    if not finite(base_bv) or not finite(base_roe) or not finite(shares) or not finite(fx):
        raise ValueError("base book value, base ROE, shares and fx must be finite")
    if not float(years_value).is_integer() or years_value < 1:
        raise ValueError("projectionYears must be an integer >= 1")
    years = int(years_value)
    if base_bv <= 0 or shares <= 0 or fx <= 0:
        raise ValueError("base book value, shares and fx must be positive")
    if not -50 <= base_roe <= 100 or not -50 <= assumptions["roeTargetPct"] <= 100:
        raise ValueError("ROE outside [-50, 100]")

    ke_pct = assumptions["costOfEquityPct"]
    payout_pct = assumptions["payoutRatioPct"]
    g_pct = assumptions["terminalGrowthPct"]
    target_roe = assumptions["roeTargetPct"]
    if ke_pct <= 0 or not 0 <= payout_pct <= 100 or g_pct <= -50:
        raise ValueError("invalid Ke, payout or terminal growth")
    ke, payout, g = ke_pct / 100, payout_pct / 100, g_pct / 100
    if ke <= g:
        raise ValueError("INVALID_TERMINAL_SPREAD")

    rows = []
    opening_bv = base_bv
    explicit_pv = 0.0
    try:
        for year in range(1, years + 1):
            roe_pct = base_roe + (target_roe - base_roe) * (year / years)
            net_income = opening_bv * (roe_pct / 100)
            dividends = max(0.0, net_income * payout)
            retained = net_income - dividends
            closing_bv = opening_bv + retained
            capital_charge = opening_bv * ke
            residual = net_income - capital_charge
            discount_factor = 1 / (1 + ke) ** year
            pv_residual = residual * discount_factor
            calculated = (
                opening_bv, roe_pct, net_income, dividends, retained, closing_bv,
                capital_charge, residual, discount_factor, pv_residual,
            )
            if not all(finite(value) for value in calculated):
                raise ValueError(f"year {year} produced a non-finite result")
            rows.append({
                "year": year,
                "openingBookValue": opening_bv,
                "roePct": roe_pct,
                "netIncome": net_income,
                "dividends": dividends,
                "retainedEarnings": retained,
                "closingBookValue": closing_bv,
                "capitalCharge": capital_charge,
                "residualIncome": residual,
                "fcff": residual,
                "discountFactor": discount_factor,
                "pvResidualIncome": pv_residual,
                "pvFcff": pv_residual,
            })
            explicit_pv += pv_residual
            opening_bv = closing_bv

        last = rows[-1]
        next_ri = (target_roe / 100 - ke) * last["closingBookValue"]
        terminal_value = next_ri / (ke - g)
        pv_terminal = terminal_value * last["discountFactor"]
        total_excess_pv = explicit_pv + pv_terminal
        raw_equity = base_bv + total_excess_pv
        equity = max(0.0, raw_equity)
        per_share = equity / shares * fx
        implied_pb = equity / base_bv
    except (OverflowError, ZeroDivisionError) as exc:
        raise ValueError(f"non-finite Residual Income calculation: {exc}") from exc

    terminal_pct = None if equity == 0 else pv_terminal / equity * 100
    if not all(finite(value) for value in (
        explicit_pv, terminal_value, pv_terminal, total_excess_pv,
        raw_equity, equity, per_share, implied_pb,
    )):
        raise ValueError("Residual Income produced a non-finite valuation result")
    return {
        "modelType": "residual_income",
        "discountConvention": "year_end",
        "baseBookValue": base_bv,
        "yearlyProjection": rows,
        "explicitPeriodPv": explicit_pv,
        "terminalValue": terminal_value,
        "pvTerminalValue": pv_terminal,
        "totalExcessPv": total_excess_pv,
        "enterpriseValue": equity,
        "equityValue": equity,
        "perShareHkd": per_share,
        "perShare": per_share,
        "impliedPb": implied_pb,
        "terminalValuePct": terminal_pct,
    }


class ResidualIncomeFormulaTests(unittest.TestCase):
    def assumptions(self, **changes):
        value = {
            "projectionYears": 5,
            "baseBookValue": 1000.0,
            "baseRoePct": 15.0,
            "roeTargetPct": 15.0,
            "costOfEquityPct": 10.0,
            "payoutRatioPct": 80.0,
            "terminalGrowthPct": 3.0,
        }
        value.update(changes)
        return value

    def payload(self, assumption_changes=None, **changes):
        value = {
            "assumptions": self.assumptions(**(assumption_changes or {})),
            "dilutedSharesMillion": 100.0,
            "fxRateRmbToHkd": 1.0,
        }
        value.update(changes)
        return value

    def test_gordon_pb_identity_above_and_below_book(self):
        for years in (1, 3, 5, 10):
            with self.subTest(case="premium", years=years):
                result = run_residual_income(self.payload({"projectionYears": years}))
                self.assertAlmostEqual(result["impliedPb"], 12.0 / 7.0, places=9)
                self.assertAlmostEqual(result["perShare"], 10.0 * 12.0 / 7.0, places=9)
        for years in (1, 5):
            with self.subTest(case="discount", years=years):
                result = run_residual_income(self.payload({
                    "projectionYears": years, "baseBookValue": 2000.0,
                    "baseRoePct": 8.0, "roeTargetPct": 8.0,
                    "costOfEquityPct": 11.0, "payoutRatioPct": 75.0,
                    "terminalGrowthPct": 2.0, "dilutedSharesMillion": 200.0,
                }))
                self.assertAlmostEqual(result["impliedPb"], 2.0 / 3.0, places=9)
                self.assertLess(result["impliedPb"], 1.0)

    def test_terminal_value_does_not_multiply_one_plus_g(self):
        result = run_residual_income(self.payload({
            "projectionYears": 1, "baseRoePct": 12.0, "roeTargetPct": 15.0,
        }))
        last = result["yearlyProjection"][-1]
        expected = (0.15 - 0.10) * last["closingBookValue"] / (0.10 - 0.03)
        self.assertAlmostEqual(result["terminalValue"], expected, places=9)
        self.assertNotAlmostEqual(result["terminalValue"], expected * 1.03, places=7)
        self.assertAlmostEqual(
            result["pvTerminalValue"], expected * last["discountFactor"], places=9
        )

    def test_invalid_containers_missing_and_nonfinite_fields(self):
        for invalid in (None, [], "object", 1):
            with self.subTest(input=invalid):
                with self.assertRaises(ValueError):
                    run_residual_income(invalid)
        for invalid in (None, [], "object", 1):
            with self.subTest(assumptions=invalid):
                with self.assertRaises(ValueError):
                    run_residual_income(self.payload(assumptions=invalid))
        for field in (
            "projectionYears", "baseBookValue", "roeTargetPct",
            "costOfEquityPct", "payoutRatioPct", "terminalGrowthPct",
        ):
            with self.subTest(missing=field):
                payload = self.payload()
                del payload["assumptions"][field]
                with self.assertRaises(ValueError):
                    run_residual_income(payload)
        for invalid in ("15", True, float("nan"), float("inf"), float("-inf")):
            with self.subTest(nonfinite=invalid):
                with self.assertRaises(ValueError):
                    run_residual_income(self.payload({"roeTargetPct": invalid}))

    def test_positive_inputs_and_projection_year_boundaries(self):
        for field in ("baseBookValue", "dilutedSharesMillion", "fxRateRmbToHkd"):
            for invalid in (0, -1):
                with self.subTest(field=field, value=invalid):
                    payload = self.payload()
                    if field == "baseBookValue":
                        payload["assumptions"][field] = invalid
                    else:
                        payload[field] = invalid
                    with self.assertRaises(ValueError):
                        run_residual_income(payload)
        for invalid in (0, -1, 1.5, True, False):
            with self.subTest(projectionYears=invalid):
                with self.assertRaises(ValueError):
                    run_residual_income(self.payload({"projectionYears": invalid}))
        self.assertEqual(len(run_residual_income(self.payload({"projectionYears": 1}))["yearlyProjection"]), 1)
        self.assertEqual(len(run_residual_income(self.payload({"projectionYears": 5.0}))["yearlyProjection"]), 5)

    def test_roe_ke_payout_and_growth_boundaries(self):
        for roe in (-50, 100):
            with self.subTest(roe=roe):
                result = run_residual_income(self.payload({
                    "projectionYears": 1, "baseRoePct": roe, "roeTargetPct": roe,
                    "payoutRatioPct": 50.0, "terminalGrowthPct": 0.0,
                }))
                self.assertTrue(finite(result["equityValue"]))
        for field in ("baseRoePct", "roeTargetPct"):
            for invalid in (-50.01, 100.01):
                with self.subTest(field=field, value=invalid):
                    with self.assertRaises(ValueError):
                        run_residual_income(self.payload({field: invalid}))
        for invalid in (0, -1):
            with self.subTest(ke=invalid):
                with self.assertRaises(ValueError):
                    run_residual_income(self.payload({"costOfEquityPct": invalid}))
        for payout in (0, 100):
            with self.subTest(payout=payout):
                self.assertTrue(finite(run_residual_income(self.payload({"payoutRatioPct": payout}))["equityValue"]))
        for invalid in (-0.01, 100.01):
            with self.subTest(payout=invalid):
                with self.assertRaises(ValueError):
                    run_residual_income(self.payload({"payoutRatioPct": invalid}))
        with self.assertRaises(ValueError):
            run_residual_income(self.payload({"terminalGrowthPct": -50}))
        self.assertTrue(finite(run_residual_income(self.payload({"terminalGrowthPct": -49.999}))["equityValue"]))

    def test_terminal_spread_rejects_equality_and_inversion(self):
        for ke, growth in ((10.0, 10.0), (10.0, 10.01)):
            with self.subTest(ke=ke, growth=growth):
                with self.assertRaisesRegex(ValueError, "INVALID_TERMINAL_SPREAD"):
                    run_residual_income(self.payload({
                        "costOfEquityPct": ke, "terminalGrowthPct": growth,
                    }))

    def test_negative_income_has_zero_dividend_and_reduces_book(self):
        result = run_residual_income(self.payload({
            "projectionYears": 1, "baseRoePct": -10.0, "roeTargetPct": -10.0,
            "payoutRatioPct": 80.0, "terminalGrowthPct": 0.0,
        }))
        row = result["yearlyProjection"][0]
        self.assertLess(row["netIncome"], 0)
        self.assertEqual(row["dividends"], 0.0)
        self.assertLess(row["closingBookValue"], row["openingBookValue"])

    def test_negative_raw_equity_is_floored_at_zero(self):
        result = run_residual_income(self.payload({
            "projectionYears": 5, "baseRoePct": -50.0, "roeTargetPct": -50.0,
            "payoutRatioPct": 0.0, "terminalGrowthPct": -49.0,
        }))
        self.assertEqual(result["equityValue"], 0.0)
        self.assertEqual(result["perShare"], 0.0)
        self.assertEqual(result["impliedPb"], 0.0)
        self.assertIsNone(result["terminalValuePct"])

    def test_override_priority_and_target_roe_fallback(self):
        result = run_residual_income(self.payload(
            {"projectionYears": 2, "baseRoePct": 10.0, "roeTargetPct": 12.0},
            baseBookValue=2000.0, baseRoePct=20.0,
        ))
        self.assertEqual(result["baseBookValue"], 2000.0)
        self.assertEqual(result["yearlyProjection"][0]["roePct"], 16.0)
        payload = self.payload({"projectionYears": 1, "roeTargetPct": 14.0})
        del payload["assumptions"]["baseRoePct"]
        fallback = run_residual_income(payload)
        self.assertEqual(fallback["yearlyProjection"][0]["roePct"], 14.0)

    def test_fx_and_shares_only_affect_per_share(self):
        base = run_residual_income(self.payload())
        converted = run_residual_income(self.payload(dilutedSharesMillion=200.0, fxRateRmbToHkd=2.0))
        self.assertEqual(base["equityValue"], converted["equityValue"])
        self.assertEqual(base["impliedPb"], converted["impliedPb"])
        self.assertEqual(base["perShare"], converted["perShare"])

    def test_nonfinite_extreme_results_are_rejected(self):
        with self.assertRaises(ValueError):
            run_residual_income(self.payload({
                "projectionYears": 1, "baseBookValue": 1e308,
                "baseRoePct": 100.0, "roeTargetPct": 100.0, "payoutRatioPct": 0.0,
            }))

    def test_status_thresholds_include_equality(self):
        self.assertEqual(status_for(33.0, "lower", {"green": 33.0, "yellow": 37.0}), "green")
        self.assertEqual(status_for(37.0, "lower", {"green": 33.0, "yellow": 37.0}), "yellow")
        self.assertEqual(status_for(14.0, "higher", {"green": 14.0, "yellow": 13.0}), "green")
        self.assertEqual(status_for(13.0, "higher", {"green": 14.0, "yellow": 13.0}), "yellow")


def run_formula_tests():
    suite = unittest.TestLoader().loadTestsFromTestCase(ResidualIncomeFormulaTests)
    result = unittest.TestResult()
    suite.run(result)
    for test, traceback_text in result.failures + result.errors:
        last_line = traceback_text.strip().splitlines()[-1]
        errors.append(f"unittest {test.id()}：{last_line}")
    return result


def validate_company(data, raw):
    meta = as_dict(data.get("meta"))
    history = as_dict(data.get("historicalFinancials"))
    income = as_dict(history.get("incomeStatement"))
    balance = as_dict(history.get("balanceSheet"))
    cash = as_dict(history.get("cashFlow"))
    kpis = as_dict(history.get("operationalKPIs"))
    risk = as_dict(data.get("investmentBankingRiskDetails"))
    field_sources = as_dict(data.get("fieldSources"))
    labels = as_dict(history.get("customFieldLabels"))
    citations = as_dict(data.get("citations"))

    # 1. 严格 Schema、固定口径与全文文本卫生。
    exact_keys(data, TOP_LEVEL, "root")
    exact_keys(meta, META_KEYS, "meta")
    exact(meta.get("schemaVersion"), "2.0", "meta.schemaVersion")
    exact(meta.get("ticker"), "GS.US", "meta.ticker")
    exact(meta.get("name"), {"zh": "高盛集团", "en": "Goldman Sachs"}, "meta.name")
    exact(meta.get("sector"), {
        "zh": "投资银行 · 全球市场与资产财富管理",
        "en": "Investment Banking · Global Markets & AWM",
    }, "meta.sector")
    exact(meta.get("accountingStandard"), "US GAAP", "meta.accountingStandard")
    exact(meta.get("reportingCurrency"), "USD", "meta.reportingCurrency")
    exact(meta.get("tradingCurrency"), "USD", "meta.tradingCurrency")
    exact(meta.get("unit"), "USD_Million", "meta.unit")
    exact(meta.get("unitLabel"), {"zh": "百万美元", "en": "USD Million"}, "meta.unitLabel")
    exact(meta.get("fiscalYears"), YEARS, "meta.fiscalYears")
    check(finite(meta.get("fxRateRmbToHkd")) and meta.get("fxRateRmbToHkd") == 1.0,
          "meta.fxRateRmbToHkd：GS 的 USD/USD 兼容乘数必须为 1.0")
    for path in ("tagline", "moatSection"):
        value = meta.get(path)
        if path == "tagline":
            bilingual(value, "meta.tagline")
        else:
            exact_keys(value, {"nav", "title", "note"}, "meta.moatSection")
            for key in ("nav", "title", "note"):
                bilingual(as_dict(value).get(key), f"meta.moatSection.{key}")

    lowered = raw.lower()
    for forbidden in ("TBD", "TODO", "FIXME", "...", "……"):
        check(forbidden not in raw, f"全文禁止占位文本 {forbidden}")
    for forbidden in (
        "utm_", "fbclid", "gclid", "originreferrer=kimi", "大白话", "人话", "兜里",
        "脑洞", "cool stuff", "项目任务书", "根据提示词", "作战指令",
    ):
        check(forbidden not in lowered, f"全文禁用字样：{forbidden}")
    walk_bilingual(data)

    summary = as_dict(meta.get("gallerySummary"))
    exact_keys(summary, {"heroMetric", "heroMetricLabel", "shortHook", "specimenMetric", "specimenSub"},
               "meta.gallerySummary")
    hero = summary.get("heroMetric")
    check(isinstance(hero, str) and 0 < len(hero) <= 8, "gallerySummary.heroMetric：须为 1–8 字符纯字符串")
    gallery_limits = {
        "heroMetricLabel": (10, 24), "shortHook": (28, 68),
        "specimenMetric": (12, 24), "specimenSub": (22, 52),
    }
    for key, (zh_limit, en_limit) in gallery_limits.items():
        value = as_dict(summary.get(key))
        bilingual(value, f"gallerySummary.{key}")
        for language, limit in (("zh", zh_limit), ("en", en_limit)):
            text = value.get(language)
            check(isinstance(text, str) and len(text) <= limit,
                  f"gallerySummary.{key}.{language}：长度须 <= {limit}")

    tagline = as_dict(meta.get("tagline"))
    zh_first = first_sentence(tagline.get("zh"), "zh")
    en_first = first_sentence(tagline.get("en"), "en")
    zh_length = len(re.sub(r"\s+", "", zh_first))
    en_words = re.findall(r"[A-Za-z0-9]+(?:[’'-][A-Za-z0-9]+)*", en_first)
    check(22 <= zh_length <= 45, f"tagline 中文首句须为 22–45 字，实际 {zh_length}")
    check(15 <= len(en_words) <= 28, f"tagline 英文首句须为 15–28 词，实际 {len(en_words)}")
    check(not re.search(r"\b(?:U\.S\.|e\.g\.|vs\.)", en_first, re.I),
          "tagline 英文首句禁止使用易误切缩写")

    cards = meta.get("overviewKpis")
    check(isinstance(cards, list) and len(cards) == 4, "meta.overviewKpis：必须恰好四张卡片")
    for index, card in enumerate(cards if isinstance(cards, list) else []):
        path = f"meta.overviewKpis[{index}]"
        exact_keys(card, {"label", "displayValue", "note", "source"}, path)
        card = as_dict(card)
        display = card.get("displayValue")
        check(isinstance(display, str) and len(display) <= 12, f"{path}.displayValue：须为 <=12 字符纯字符串")
        for key in ("label", "note", "source"):
            bilingual(card.get(key), f"{path}.{key}")

    snapshot = as_dict(meta.get("latestMarketSnapshot"))
    exact_keys(snapshot, {"dilutedSharesMillion", "referenceSharePriceHkd", "source"},
               "meta.latestMarketSnapshot")
    shares = snapshot.get("dilutedSharesMillion")
    reference_price = snapshot.get("referenceSharePriceHkd")
    check(finite(shares) and shares > 0, "snapshot.dilutedSharesMillion：必须为正的期末 BVPS 股数")
    check(finite(reference_price) and reference_price > 0, "snapshot.referenceSharePriceHkd：必须为正的美元收盘价")
    bilingual(snapshot.get("source"), "meta.latestMarketSnapshot.source")
    snapshot_text = source_text(snapshot.get("source"))
    check("BVPS" in snapshot_text and bool(re.search(r"period.end|期末", snapshot_text, re.I)),
          "snapshot.source：须说明期末 BVPS 股数口径")
    check(bool(re.search(r"weighted.average|加权平均|加權平均", snapshot_text, re.I))
          and bool(re.search(r"not|并非|並非|不是|不得|不同于|不同於", snapshot_text, re.I)),
          "snapshot.source：须说明期末股数不是 EPS 加权平均摊薄股数")
    check(bool(re.search(r"\b20\d{2}-\d{2}-\d{2}\b", snapshot_text)),
          "snapshot.source：缺少 YYYY-MM-DD 股价日期")
    check("referenceSharePriceHkd" in snapshot_text and "fxRateRmbToHkd" in snapshot_text
          and "USD" in snapshot_text and "1.0" in snapshot_text,
          "snapshot.source：须说明两个 legacy 键在 GS 均为 USD 且 FX=1.0")

    trail = as_dict(meta.get("auditTrail"))
    exact_keys(trail, {"reportPath", "jsonPath", "validatorPath"}, "meta.auditTrail")
    exact(trail.get("reportPath"), "../research/raw-notes/goldman_ib_and_audit_report.md", "auditTrail.reportPath")
    exact(trail.get("jsonPath"), "../data/companies/GS.US.json", "auditTrail.jsonPath")
    exact(trail.get("validatorPath"), "../research/scripts/validate_gs.py", "auditTrail.validatorPath")
    check(REPORT_PATH.is_file(), f"审计底稿不存在：{REPORT_PATH}")

    # 2. 三年字段、来源、标签、顺序及 market-pulse 六键。
    exact_keys(history, HISTORY_KEYS, "historicalFinancials")
    sections = {
        "incomeStatement": income, "balanceSheet": balance,
        "cashFlow": cash, "operationalKPIs": kpis,
    }
    statement_order = as_dict(history.get("statementOrder"))
    exact_keys(statement_order, set(SECTION_KEYS), "historicalFinancials.statementOrder")
    tab_labels = as_dict(history.get("tabLabels"))
    exact_keys(tab_labels, set(SECTION_KEYS), "historicalFinancials.tabLabels")
    for section_name in SECTION_KEYS:
        bilingual(tab_labels.get(section_name), f"tabLabels.{section_name}")
    bilingual(history.get("revenueMixTitle"), "historicalFinancials.revenueMixTitle")

    exact_keys(field_sources, set(SECTION_KEYS) | {"investmentBankingRiskDetails"}, "fieldSources")
    for section_name, required in SECTION_KEYS.items():
        section = sections[section_name]
        exact_keys(section, required, f"historicalFinancials.{section_name}")
        exact_keys(as_dict(field_sources.get(section_name)), required, f"fieldSources.{section_name}")
        order = statement_order.get(section_name)
        check(isinstance(order, list), f"statementOrder.{section_name}：必须是数组")
        if isinstance(order, list):
            exact(set(order), required, f"statementOrder.{section_name} 字段集合")
            exact(len(order), len(required), f"statementOrder.{section_name} 不得重复")
        for key in required:
            allow_null = section_name == "cashFlow" and key in UNDISCLOSED_CASH_KEYS
            numeric_series(section.get(key), f"{section_name}.{key}", allow_null=allow_null)
            check(key in labels, f"customFieldLabels 缺少 {section_name}.{key}")
            sources = as_dict(field_sources.get(section_name)).get(key)
            check(isinstance(sources, list) and len(sources) == 3,
                  f"fieldSources.{section_name}.{key}：必须有三个逐年来源")
            for index, source in enumerate(sources if isinstance(sources, list) else []):
                check_official_source(source, f"fieldSources.{section_name}.{key}[{index}]", YEARS[index])

    exact_keys(risk, RISK_KEYS, "investmentBankingRiskDetails")
    exact_keys(as_dict(field_sources.get("investmentBankingRiskDetails")), RISK_KEYS,
               "fieldSources.investmentBankingRiskDetails")
    for key in RISK_NUMERIC_KEYS:
        numeric_series(risk.get(key), f"investmentBankingRiskDetails.{key}")
        check(key in labels, f"customFieldLabels 缺少风险原数 {key}")
        sources = as_dict(field_sources.get("investmentBankingRiskDetails")).get(key)
        check(isinstance(sources, list) and len(sources) == 3,
              f"fieldSources.investmentBankingRiskDetails.{key}：必须有三个来源")
        for index, source in enumerate(sources if isinstance(sources, list) else []):
            check_official_source(source, f"fieldSources.investmentBankingRiskDetails.{key}[{index}]", YEARS[index])
    var_categories = risk.get("averageDailyVarByCategory")
    check(isinstance(var_categories, list) and len(var_categories) == 3,
          "averageDailyVarByCategory：必须是三个年度对象")
    for index, category in enumerate(var_categories if isinstance(var_categories, list) else []):
        path = f"averageDailyVarByCategory[{index}]"
        exact_keys(category, VAR_CATEGORY_KEYS, path)
        for key in VAR_CATEGORY_KEYS:
            check(finite(as_dict(category).get(key)), f"{path}.{key}：必须为有限数字")
            check(key in labels, f"customFieldLabels 缺少 VaR 类别 {key}")
    var_sources = as_dict(field_sources.get("investmentBankingRiskDetails")).get("averageDailyVarByCategory")
    check(isinstance(var_sources, list) and len(var_sources) == 3,
          "fieldSources.investmentBankingRiskDetails.averageDailyVarByCategory：必须有三个来源")
    for index, source in enumerate(var_sources if isinstance(var_sources, list) else []):
        check_official_source(source, f"fieldSources.averageDailyVarByCategory[{index}]", YEARS[index])

    for key, value in labels.items():
        bilingual(value, f"customFieldLabels.{key}")
    for key, value in citations.items():
        check(isinstance(key, str) and bool(key), "citations：key 必须非空")
        bilingual(value, f"citations.{key}")
        check(key in labels, f"citation {key} 缺少 customFieldLabels")
    check({"statementConvention", "riskDetails", "marketPulseCompatibility", "residualIncomeConvention"} <= set(citations),
          "citations：缺少 statementConvention、riskDetails、marketPulseCompatibility 或 residualIncomeConvention")

    for key in ("cashAndEquivalents", "termDepositsAndShortTermInvestments",
                "bankBorrowingsTotal", "leaseLiabilitiesTotal_IFRS16"):
        series = balance.get(key)
        check(isinstance(series, list) and len(series) == 3 and all(finite(v) for v in series),
              f"market-pulse balanceSheet.{key}：三年均须为有限数字")
    for key in ("revenueTotal", "operatingMarginPct"):
        series = income.get(key)
        check(isinstance(series, list) and len(series) == 3 and all(finite(v) for v in series),
              f"market-pulse incomeStatement.{key}：三年均须为有限数字")

    compatibility_text = field_source_text(field_sources, "balanceSheet", "termDepositsAndShortTermInvestments")
    check(bool(re.search(r"compatib|interface|mapping|兼容|相容|接口|映射", compatibility_text, re.I)),
          "termDeposits 来源须说明仅为接口兼容映射")
    check(bool(re.search(r"not.{0,30}net cash|不代表.{0,20}(?:净现金|淨現金)|非.{0,10}(?:净现金|淨現金)",
                         compatibility_text, re.I)),
          "termDeposits 来源须明确不代表投行净现金")
    lease_text = field_source_text(field_sources, "balanceSheet", "leaseLiabilitiesTotal_IFRS16")
    check("ASC 842" in lease_text and bool(re.search(r"compatib|legacy|兼容|相容|接口", lease_text, re.I)),
          "leaseLiabilitiesTotal_IFRS16 来源须说明 ASC 842 与 legacy 兼容口径")
    ri_citation = source_text(citations.get("residualIncomeConvention"))
    check("USD" in ri_citation and bool(re.search(r"year.end|年末|年末折现|年末折現", ri_citation, re.I))
          and bool(re.search(r"period.end|期末", ri_citation, re.I)),
          "residualIncomeConvention：须说明 USD、期末股数及年末折现")

    mix = history.get("revenueMix")
    check(isinstance(mix, list) and len(mix) >= 2, "revenueMix：至少两项且仅表示 FY2025")
    mix_values = []
    for index, item in enumerate(mix if isinstance(mix, list) else []):
        exact_keys(item, {"label", "value"}, f"revenueMix[{index}]")
        bilingual(as_dict(item).get("label"), f"revenueMix[{index}].label")
        value = as_dict(item).get("value")
        check(finite(value), f"revenueMix[{index}].value：必须为有限数字")
        mix_values.append(value)
    close(safe_sum(mix_values), at(income.get("revenueTotal"), -1), "FY2025 revenueMix 合计 = revenueTotal", 0.11)

    baselines = as_dict(data.get("calculationBaselines"))
    exact_keys(baselines, {"FY2022"}, "calculationBaselines", optional={"officialAverageEquity"})
    baseline = as_dict(baselines.get("FY2022"))
    exact_keys(baseline, {"ordinaryShareholdersEquity", "source"}, "calculationBaselines.FY2022",
               optional={"tangibleCommonEquity", "preferredStockEquity", "totalEquity"})
    check(finite(baseline.get("ordinaryShareholdersEquity")) and baseline.get("ordinaryShareholdersEquity") > 0,
          "FY2022 ordinaryShareholdersEquity：必须为正有限数")
    for key in ("tangibleCommonEquity", "preferredStockEquity", "totalEquity"):
        if key in baseline:
            check(finite(baseline.get(key)) and baseline.get(key) > 0,
                  f"FY2022 {key}：提供时必须为正有限数")
    if finite(baseline.get("preferredStockEquity")) and finite(baseline.get("totalEquity")):
        close(add(baseline.get("ordinaryShareholdersEquity"), baseline.get("preferredStockEquity")),
              baseline.get("totalEquity"), "FY2022 普通股权益 + 优先股 = 总权益")
    check_official_source(baseline.get("source"), "calculationBaselines.FY2022.source", "FY2022")

    official_average = as_dict(baselines.get("officialAverageEquity"))
    exact_keys(official_average, {"ordinaryShareholdersEquity", "tangibleCommonEquity", "source"},
               "calculationBaselines.officialAverageEquity")
    for key in ("ordinaryShareholdersEquity", "tangibleCommonEquity"):
        series = official_average.get(key)
        numeric_series(series, f"officialAverageEquity.{key}")
        check(isinstance(series, list) and len(series) == 3
              and all(finite(value) and value > 0 for value in series),
              f"officialAverageEquity.{key}：三年官方月均权益必须为正")
    check_official_source(official_average.get("source"), "calculationBaselines.officialAverageEquity.source")

    # 3. 每年 US GAAP、业务拆解、股数、监管资本与风险原数勾稽。
    # 信用损失拨备保留原表符号：净回拨可以为负，不得强迫改成非负费用。
    nonnegative_fields = (
        (income, "compensationAndBenefits"), (income, "nonCompensationExpenses"),
        (income, "operatingExpensesTotal"), (income, "incomeTaxExpense"),
        (income, "preferredStockDividends"), (income, "shareBasedCompensation"),
        (cash, "shareBuybacks"),
    )
    for section, key in nonnegative_fields:
        for index in range(3):
            value = at(section.get(key), index)
            check(finite(value) and value >= 0, f"{YEARS[index]} {key}：费用／分配以非负绝对值存储")

    # 10-K 现金流量表只披露普通股、优先股及股份奖励的合并股利现金支付；
    # 普通股、优先股与普通股总资本返还均不可倒算拆分，必须以 null 表示未披露。
    for key in sorted(UNDISCLOSED_CASH_KEYS):
        series = cash.get(key)
        check(isinstance(series, list) and len(series) == 3 and all(value is None for value in series),
              f"cashFlow.{key}：官方未单独披露，三年必须为 null")
        text = field_source_text(field_sources, "cashFlow", key)
        check(bool(re.search(r"combined|aggregate|合併|合并|匯總|汇总", text, re.I)),
              f"cashFlow.{key} 来源：须说明股利现金支付为合并披露")
        check(bool(re.search(r"ordinary|common|普通股", text, re.I))
              and bool(re.search(r"preferred|優先股|优先股", text, re.I)),
              f"cashFlow.{key} 来源：须同时说明普通股与优先股口径")
        check(bool(re.search(
            r"not.{0,40}(?:separat|split|allocat|deriv)|cannot|unable|"
            r"未.{0,20}(?:拆|分)|無法.{0,20}(?:拆|分)|无法.{0,20}(?:拆|分)|"
            r"不.{0,20}(?:拆|倒算|倒算拆分)|不可.{0,20}(?:拆|倒算)",
            text, re.I
        )), f"cashFlow.{key} 来源：须明确不可从合并股利倒算拆分")

    for index, year in enumerate(YEARS):
        def iv(key):
            return at(income.get(key), index)

        def bv(key):
            return at(balance.get(key), index)

        def cv(key):
            return at(cash.get(key), index)

        def kv(key):
            return at(kpis.get(key), index)

        def rv(key):
            return at(risk.get(key), index)

        close(add(iv("netInterestIncome"), iv("nonInterestRevenues")), iv("revenueTotal"),
              f"{year} NII + non-interest revenues = revenue")
        close(add(rv("ibAdvisoryFees"), rv("ibEquityUnderwritingFees"), rv("ibDebtUnderwritingFees")),
              iv("investmentBankingFees"), f"{year} IB 三路费用合计")
        close(add(rv("ficcIntermediation"), rv("ficcFinancing")), iv("ficcNetRevenues"),
              f"{year} FICC intermediation + financing")
        close(add(rv("equitiesIntermediation"), rv("equitiesFinancing")), iv("equitiesNetRevenues"),
              f"{year} Equities intermediation + financing")
        close(add(iv("investmentBankingFees"), iv("ficcNetRevenues"), iv("equitiesNetRevenues"),
                  iv("gbmOtherNetRevenues")), iv("gbmSegmentNetRevenues"), f"{year} GBM 分部收入")
        close(add(iv("awmManagementAndOtherFees"), rv("awmIncentiveFees"),
                  rv("awmPrivateBankingAndLending"), rv("awmInvestments")),
              iv("awmSegmentNetRevenues"), f"{year} AWM 四路收入")
        # legacy 字段 awmIncentiveAndOtherRevenues 在本 Schema 仅映射 AWM Incentive fees；
        # 私人银行及投资收入只在上方四路合计中计入，不能重复并入此兼容字段。
        close(rv("awmIncentiveFees"), iv("awmIncentiveAndOtherRevenues"),
              f"{year} AWM Incentive fees = incentive and other 兼容字段", 0.0)
        close(add(iv("gbmSegmentNetRevenues"), iv("awmSegmentNetRevenues"),
                  iv("platformSolutionsNetRevenues")), iv("revenueTotal"), f"{year} 全部分部 = 净收入")
        close(add(iv("compensationAndBenefits"), iv("nonCompensationExpenses")),
              iv("operatingExpensesTotal"), f"{year} 薪酬 + 非薪酬 = 营业开支")
        close(subtract(subtract(iv("revenueTotal"), iv("provisionForCreditLosses")),
                       iv("operatingExpensesTotal")), iv("profitBeforeTax"), f"{year} 税前利润")
        close(subtract(iv("profitBeforeTax"), iv("incomeTaxExpense")), iv("netProfitIFRS"),
              f"{year} 税后净利润")
        close(subtract(iv("netProfitIFRS"), iv("preferredStockDividends")),
              iv("attributableOrdinaryProfit"), f"{year} 归属普通股净利润")

        close(percent(iv("profitBeforeTax"), iv("revenueTotal")), iv("operatingMarginPct"),
              f"{year} operatingMarginPct", 0.051)
        close(percent(iv("compensationAndBenefits"), iv("revenueTotal")), kv("compensationRatioPct"),
              f"{year} compensationRatioPct", 0.051)
        close(percent(iv("operatingExpensesTotal"), iv("revenueTotal")), kv("efficiencyRatioPct"),
              f"{year} efficiencyRatioPct", 0.051)
        close(percent(iv("awmSegmentNetRevenues"), iv("revenueTotal")), kv("awmRevenueSharePct"),
              f"{year} awmRevenueSharePct", 0.051)
        for value, label in (
            (iv("operatingMarginPct"), "operatingMarginPct"),
            (kv("compensationRatioPct"), "compensationRatioPct"),
            (kv("efficiencyRatioPct"), "efficiencyRatioPct"),
            (kv("awmRevenueSharePct"), "awmRevenueSharePct"),
        ):
            check_precision(value, 1, f"{year} {label}")

        close(add(bv("ordinaryShareholdersEquity"), bv("preferredStockEquity")), bv("totalEquity"),
              f"{year} 普通股权益 + 优先股 = 总权益")
        close(subtract(bv("ordinaryShareholdersEquity"), bv("goodwillAndIntangiblesNet")),
              bv("tangibleCommonEquity"), f"{year} 普通股权益 - 商誉无形 = TCE")
        close(add(bv("totalLiabilities"), bv("totalEquity")), bv("totalAssets"),
              f"{year} 负债 + 权益 = 资产")
        close(add(rv("unsecuredShortTermBorrowings"), rv("unsecuredLongTermBorrowings")),
              bv("bankBorrowingsTotal"), f"{year} 无担保短期 + 长期借款")
        close(divide(bv("ordinaryShareholdersEquity"), kv("periodEndBvpsSharesMillion")), kv("bvpsUsd"),
              f"{year} 普通股权益 / 期末 BVPS 股数 = BVPS", 0.011)
        close(divide(bv("tangibleCommonEquity"), kv("periodEndBvpsSharesMillion")), kv("tbvpsUsd"),
              f"{year} TCE / 期末 BVPS 股数 = TBVPS", 0.011)
        close(divide(iv("attributableOrdinaryProfit"), kv("dilutedSharesMillion")), kv("epsDilutedUsd"),
              f"{year} 普通股净利润 / 加权平均摊薄股数 = EPS", 0.051)
        if cv("dividendsPaidCommon") is None:
            check(cv("totalCommonCapitalReturn") is None,
                  f"{year} 普通股股息未单独披露时，总资本返还不得用宣派股息或回购倒算")
        else:
            close(add(cv("dividendsPaidCommon"), cv("shareBuybacks")), cv("totalCommonCapitalReturn"),
                  f"{year} 普通股股息 + 回购 = 总资本返还")
        for key in ("bvpsUsd", "tbvpsUsd", "epsDilutedUsd", "dpsCommonUsd"):
            check_precision(kv(key), 2, f"{year} {key}")

        previous_common = baseline.get("ordinaryShareholdersEquity") if index == 0 else at(
            balance.get("ordinaryShareholdersEquity"), index - 1
        )
        two_point_roe = percent(iv("attributableOrdinaryProfit"), average(previous_common, bv("ordinaryShareholdersEquity")))
        close(two_point_roe, kv("roeCommonPct"), f"{year} FY2022 基数起两年平均普通股 ROE 交叉核验", 0.21)
        official_roe = percent(iv("attributableOrdinaryProfit"),
                               at(official_average.get("ordinaryShareholdersEquity"), index))
        close(official_roe, kv("roeCommonPct"), f"{year} 官方月均普通股权益 ROE 精确交叉核验", 0.051)
        check_precision(kv("roeCommonPct"), 1, f"{year} roeCommonPct")
        if finite(baseline.get("tangibleCommonEquity")):
            previous_tce = baseline.get("tangibleCommonEquity") if index == 0 else at(
                balance.get("tangibleCommonEquity"), index - 1
            )
            two_point_rote = percent(iv("attributableOrdinaryProfit"), average(previous_tce, bv("tangibleCommonEquity")))
            close(two_point_rote, kv("roteCommonPct"), f"{year} 两点平均 ROTE 交叉核验", 0.21)
        official_rote = percent(iv("attributableOrdinaryProfit"),
                                at(official_average.get("tangibleCommonEquity"), index))
        close(official_rote, kv("roteCommonPct"), f"{year} 官方月均 TCE 的 ROTE 精确交叉核验", 0.051)

        close(percent(rv("cet1CapitalStandardized"), bv("riskWeightedAssetsStandardized")),
              kv("cet1StandardizedPct"), f"{year} CET1 capital / standardized RWA", 0.051)
        check_precision(kv("cet1StandardizedPct"), 1, f"{year} cet1StandardizedPct")
        close(rv("level3AssetsUsdMillion"), kv("level3AssetsUsdMillion"),
              f"{year} Level 3 风险原数与 KPI 一致", 0.0)
        close(percent(rv("level3AssetsUsdMillion"), bv("ordinaryShareholdersEquity")),
              kv("level3ToCommonEquityPct"), f"{year} Level 3 / 普通股权益", 0.0051)
        check_precision(kv("level3ToCommonEquityPct"), 2, f"{year} level3ToCommonEquityPct")
        close(percent(rv("tier1CapitalUsdMillion"), multiply(rv("slrLeverageExposureUsdBillion"), 1000)),
              kv("slrRatioPct"), f"{year} Tier 1 / (SLR exposure × 1000)", 0.051)
        check_precision(kv("slrRatioPct"), 1, f"{year} slrRatioPct")
        category = at(var_categories, index)
        var_sum = safe_sum([as_dict(category).get(key) for key in sorted(VAR_CATEGORY_KEYS)])
        close(var_sum, kv("averageDailyVarUsdMillion"), f"{year} 五类 VaR 含分散效应合计")

    close(shares, at(kpis.get("periodEndBvpsSharesMillion"), -1),
          "snapshot shares = 最新 periodEndBvpsSharesMillion", 0.0)
    collateral_mapping = bool(re.search(
        "collateralized", field_source_text(field_sources, "balanceSheet", "termDepositsAndShortTermInvestments"), re.I
    ))
    if collateral_mapping:
        for index, year in enumerate(YEARS):
            close(at(balance.get("termDepositsAndShortTermInvestments"), index),
                  at(balance.get("collateralizedAgreementsAssets"), index),
                  f"{year} collateralized agreements 兼容映射", 0.0)

    # 4. 六项排雷从主表／风险原数独立复算，并绑定所有必要底数。
    forensic_items = data.get("forensicChecks")
    check(isinstance(forensic_items, list) and len(forensic_items) == 6,
          "forensicChecks：必须恰好六项")
    forensic_items = forensic_items if isinstance(forensic_items, list) else []
    forensics = {}
    for index, item in enumerate(forensic_items):
        path = f"forensicChecks[{index}]"
        exact_keys(item, FORENSIC_KEYS, path)
        if not isinstance(item, dict):
            continue
        check_id = item.get("id")
        check(isinstance(check_id, str) and bool(check_id), f"{path}.id：必须非空")
        if isinstance(check_id, str):
            check(check_id not in forensics, f"forensicChecks：ID {check_id} 不得重复")
            forensics[check_id] = item
        check(isinstance(item.get("formula"), str) and bool(item.get("formula", "").strip()),
              f"{path}.formula：必须是非空公式字符串")
        for key in ("name", "calculation", "cpaCommentary", "source"):
            bilingual(item.get(key), f"{path}.{key}")
        for metric, series in as_dict(item.get("metrics")).items():
            numeric_series(series, f"{path}.metrics.{metric}")
            check(metric in labels, f"{path}.metrics.{metric}：缺少双语标签")
    exact(set(forensics), set(FORENSIC_SPECS), "六项 forensic ID 集合")

    for index in range(3):
        computed = {
            "ib_comp_to_revenue_ratio": percent(at(income.get("compensationAndBenefits"), index),
                                                 at(income.get("revenueTotal"), index)),
            "ib_efficiency_ratio": percent(at(income.get("operatingExpensesTotal"), index),
                                            at(income.get("revenueTotal"), index)),
            "ib_awm_revenue_durability": percent(at(income.get("awmSegmentNetRevenues"), index),
                                                  at(income.get("revenueTotal"), index)),
            "ib_level3_fair_value_opacity": percent(at(risk.get("level3AssetsUsdMillion"), index),
                                                     at(balance.get("ordinaryShareholdersEquity"), index)),
            "ib_cet1_capital_buffer": percent(at(risk.get("cet1CapitalStandardized"), index),
                                               at(balance.get("riskWeightedAssetsStandardized"), index)),
            "ib_slr_leverage_headroom": percent(at(risk.get("tier1CapitalUsdMillion"), index),
                                                 multiply(at(risk.get("slrLeverageExposureUsdBillion"), index), 1000)),
        }
        for check_id, spec in FORENSIC_SPECS.items():
            item = forensics.get(check_id)
            if item is None:
                continue
            close(at(item.get("valuesByYear"), index), computed[check_id],
                  f"{YEARS[index]} {check_id} 独立复算", spec["tolerance"])

    primary_metric_sources = {
        "compensationAndBenefits": income.get("compensationAndBenefits"),
        "revenueTotal": income.get("revenueTotal"),
        "operatingExpensesTotal": income.get("operatingExpensesTotal"),
        "awmSegmentNetRevenues": income.get("awmSegmentNetRevenues"),
        "level3AssetsUsdMillion": risk.get("level3AssetsUsdMillion"),
        "ordinaryShareholdersEquity": balance.get("ordinaryShareholdersEquity"),
        "cet1CapitalStandardized": risk.get("cet1CapitalStandardized"),
        "riskWeightedAssetsStandardized": balance.get("riskWeightedAssetsStandardized"),
        "tier1CapitalUsdMillion": risk.get("tier1CapitalUsdMillion"),
        "slrLeverageExposureUsdBillion": risk.get("slrLeverageExposureUsdBillion"),
    }
    for check_id, spec in FORENSIC_SPECS.items():
        item = forensics.get(check_id)
        if item is None:
            continue
        exact(item.get("direction"), spec["direction"], f"{check_id}.direction")
        exact(item.get("unit"), "pct", f"{check_id}.unit")
        thresholds = as_dict(item.get("thresholds"))
        exact_keys(thresholds, {"green", "yellow"}, f"{check_id}.thresholds")
        close(thresholds.get("green"), spec["green"], f"{check_id}.thresholds.green", 1e-12)
        close(thresholds.get("yellow"), spec["yellow"], f"{check_id}.thresholds.yellow", 1e-12)
        values = item.get("valuesByYear")
        numeric_series(values, f"{check_id}.valuesByYear")
        for index in range(3):
            check_precision(at(values, index), spec["digits"], f"{YEARS[index]} {check_id}.valuesByYear")
        close(item.get("latestValue"), at(values, -1), f"{check_id}.latestValue", 0.0)
        expected_status = status_for(item.get("latestValue"), item.get("direction"), thresholds)
        check(expected_status is not None, f"{check_id}：无法判灯")
        exact(item.get("status"), expected_status, f"{check_id}.status")
        metrics = as_dict(item.get("metrics"))
        for metric in spec["metrics"]:
            check(metric in metrics, f"{check_id}.metrics：缺少必要底数 {metric}")
            for index in range(3):
                close(at(metrics.get(metric), index), at(primary_metric_sources[metric], index),
                      f"{YEARS[index]} {check_id}.metrics.{metric} 绑定原数", 0.0)

    # 5. RI 参数绑定、独立逐年复算及中英文 rationale 数字一致性。
    assumptions = as_dict(data.get("dcfAssumptionsBase"))
    exact_keys(assumptions, DCF_KEYS, "dcfAssumptionsBase")
    exact(assumptions.get("valuationModel"), "residual_income", "dcfAssumptionsBase.valuationModel")
    exact(assumptions.get("projectionYears"), 5, "dcfAssumptionsBase.projectionYears")
    check(isinstance(assumptions.get("projectionYears"), int)
          and not isinstance(assumptions.get("projectionYears"), bool),
          "GS projectionYears 必须写整数 5，不接受 5.0")
    numeric_assumptions = (
        "baseBookValue", "baseRoePct", "roeTargetPct", "costOfEquityPct",
        "payoutRatioPct", "terminalGrowthPct",
    )
    for key in numeric_assumptions:
        check(finite(assumptions.get(key)), f"dcfAssumptionsBase.{key}：必须为有限数字")
    close(assumptions.get("baseBookValue"), at(balance.get("ordinaryShareholdersEquity"), -1),
          "RI baseBookValue = FY2025 普通股权益（非总权益、非 TCE）", 0.0)
    close(assumptions.get("baseRoePct"), at(kpis.get("roeCommonPct"), -1),
          "RI baseRoePct = FY2025 普通股 ROE（非 ROTE）", 0.0)
    check(finite(assumptions.get("costOfEquityPct")) and finite(assumptions.get("terminalGrowthPct"))
          and assumptions.get("costOfEquityPct") > assumptions.get("terminalGrowthPct"),
          "RI Ke 必须严格大于 terminal g")
    check(not (FCFF_FIELDS & set(assumptions)), "Residual Income 严禁混入 FCFF 参数")
    comparables = as_dict(assumptions.get("comparableMultiples"))
    exact_keys(comparables, {"peers", "targetPBRange", "targetPERange"}, "comparableMultiples")
    peers = comparables.get("peers")
    check(isinstance(peers, list) and bool(peers)
          and all(isinstance(peer, str) and bool(peer.strip()) for peer in peers),
          "comparableMultiples.peers：必须为非空字符串数组")
    for key in ("targetPBRange", "targetPERange"):
        bounds = comparables.get(key)
        check(isinstance(bounds, list) and len(bounds) == 2 and all(finite(v) for v in bounds),
              f"comparableMultiples.{key}：必须为两个有限数字")
        if isinstance(bounds, list) and len(bounds) == 2 and all(finite(v) for v in bounds):
            check(bounds[0] <= bounds[1], f"comparableMultiples.{key}：下限不得高于上限")
    bilingual(assumptions.get("rationale"), "dcfAssumptionsBase.rationale")

    ri_result = None
    try:
        ri_result = run_residual_income({
            "assumptions": assumptions,
            "dilutedSharesMillion": shares,
            "fxRateRmbToHkd": meta.get("fxRateRmbToHkd"),
        })
    except (ValueError, OverflowError) as exc:
        check(False, f"Residual Income 公司数据复算失败：{exc}")

    if ri_result is not None:
        # 不复用引擎内部中间量，逐年从 JSON 参数另算一次并逐字段对拍。
        opening = assumptions.get("baseBookValue")
        base_roe = assumptions.get("baseRoePct")
        target_roe = assumptions.get("roeTargetPct")
        years = assumptions.get("projectionYears")
        ke = assumptions.get("costOfEquityPct") / 100
        payout = assumptions.get("payoutRatioPct") / 100
        g = assumptions.get("terminalGrowthPct") / 100
        independent_explicit = 0.0
        for index, row in enumerate(ri_result["yearlyProjection"], 1):
            roe_pct = base_roe + (target_roe - base_roe) * (index / years)
            net_income = opening * roe_pct / 100
            dividends = max(0.0, net_income * payout)
            retained = net_income - dividends
            closing = opening + retained
            capital_charge = opening * ke
            residual = net_income - capital_charge
            discount = 1 / (1 + ke) ** index
            pv_residual = residual * discount
            expected_row = {
                "openingBookValue": opening, "roePct": roe_pct, "netIncome": net_income,
                "dividends": dividends, "retainedEarnings": retained,
                "closingBookValue": closing, "capitalCharge": capital_charge,
                "residualIncome": residual, "fcff": residual, "discountFactor": discount,
                "pvResidualIncome": pv_residual, "pvFcff": pv_residual,
            }
            for key, expected in expected_row.items():
                close(row.get(key), expected, f"RI 第 {index} 年 {key}", 1e-8)
            independent_explicit += pv_residual
            opening = closing
        independent_terminal = ((target_roe / 100 - ke) * opening) / (ke - g)
        independent_pv_terminal = independent_terminal / (1 + ke) ** years
        independent_equity = max(0.0, assumptions["baseBookValue"] + independent_explicit + independent_pv_terminal)
        close(ri_result["explicitPeriodPv"], independent_explicit, "RI explicitPeriodPv", 1e-8)
        close(ri_result["terminalValue"], independent_terminal, "RI 终值不乘 (1+g)", 1e-8)
        close(ri_result["pvTerminalValue"], independent_pv_terminal, "RI 终值使用第 N 年折现因子", 1e-8)
        close(ri_result["totalExcessPv"], independent_explicit + independent_pv_terminal, "RI totalExcessPv", 1e-8)
        close(ri_result["equityValue"], independent_equity, "RI equityValue", 1e-8)
        close(ri_result["enterpriseValue"], independent_equity, "RI enterpriseValue 兼容别名", 1e-8)
        close(ri_result["perShareHkd"], independent_equity / shares * meta.get("fxRateRmbToHkd"),
              "RI perShareHkd（GS 实为 USD）", 1e-10)
        close(ri_result["impliedPb"], independent_equity / assumptions["baseBookValue"], "RI implied P/B", 1e-10)
        expected_terminal_pct = None if independent_equity == 0 else independent_pv_terminal / independent_equity * 100
        if expected_terminal_pct is None:
            check(ri_result["terminalValuePct"] is None, "RI 零股权价值时 terminalValuePct 必须为 null")
        else:
            close(ri_result["terminalValuePct"], expected_terminal_pct, "RI terminalValuePct", 1e-8)
        check(ri_result["equityValue"] > 0 and ri_result["perShareHkd"] > 0 and ri_result["impliedPb"] > 0,
              "RI 基准情景股权价值、每股价值及 P/B 必须为正")
        if finite(reference_price) and reference_price > 0:
            check(0.05 < ri_result["perShareHkd"] / reference_price < 20,
                  "RI 每股美元值与参考股价不得出现数量级或币种错位")

        implied_g = assumptions["roeTargetPct"] * (1 - assumptions["payoutRatioPct"] / 100)
        coordinated = math.isclose(assumptions["terminalGrowthPct"], implied_g, rel_tol=0.0, abs_tol=0.051)
        rationale = as_dict(assumptions.get("rationale"))
        explanation = all(bool(re.search(
            r"diverg|different|not.{0,30}clean.surplus|偏离|偏離|差异|差異|不采用|不採用",
            rationale.get(language, ""), re.I
        )) for language in ("zh", "en"))
        check(coordinated or explanation,
              "terminal g 须接近 target ROE×(1-payout)，或中英文 rationale 明确解释偏离 clean-surplus 稳态")
        for language in ("zh", "en"):
            text = rationale.get(language, "")
            check(has_number(text, ri_result["equityValue"], 1), f"rationale.{language} 缺少 equityValue")
            check(has_number(text, ri_result["perShareHkd"], 2), f"rationale.{language} 缺少每股价值")
            check(has_number(text, ri_result["impliedPb"], 2), f"rationale.{language} 缺少 implied P/B")
            check(has_number(text, reference_price, 2), f"rationale.{language} 缺少参考股价")
            if finite(reference_price) and reference_price > 0:
                difference = (ri_result["perShareHkd"] / reference_price - 1) * 100
                check(has_number(text, difference, 1, flexible=True),
                      f"rationale.{language} 缺少相对股价差")
            for key in numeric_assumptions:
                check(has_number(text, assumptions.get(key), 1, flexible=True),
                      f"rationale.{language} 缺少或误写参数 {key}")
            check(has_number(text, shares, 1, flexible=True),
                  f"rationale.{language} 缺少期末 BVPS 股数")
            check("FCFF" in text and bool(re.search(r"residual income|剩余收益|剩餘收益", text, re.I)),
                  f"rationale.{language} 须说明不采用 FCFF 而采用 Residual Income")
            check(bool(re.search(r"preferred|优先股|優先股", text, re.I)),
                  f"rationale.{language} 须说明普通股底数已剔除优先股")
        check("研究" in rationale.get("zh", "") and bool(re.search(r"情景|情境", rationale.get("zh", "")))
              and bool(re.search(r"非投资建议|不構成投資建議|不构成投资建议", rationale.get("zh", ""))),
              "rationale.zh 缺少研究情景及非投资建议声明")
        check(bool(re.search(r"research", rationale.get("en", ""), re.I))
              and bool(re.search(r"scenario", rationale.get("en", ""), re.I))
              and bool(re.search(r"not investment advice", rationale.get("en", ""), re.I)),
              "rationale.en 缺少 research scenario 及 not investment advice 声明")

    # 6. 管理层状态法评分、商业驱动卡片与证据清单。
    management = as_dict(data.get("managementCredibility"))
    exact_keys(management, {"overallScorePct", "verdict", "promises"}, "managementCredibility")
    bilingual(management.get("verdict"), "managementCredibility.verdict")
    promises = management.get("promises")
    check(isinstance(promises, list) and 10 <= len(promises) <= 14,
          "managementCredibility.promises：必须为 10–14 条")
    promises = promises if isinstance(promises, list) else []
    promise_ids = []
    scores = []
    score_map = {"met": 100, "exceeded": 100, "partial": 50, "missed": 0, "delayed": 0}
    allowed_statuses = set(score_map) | {"ongoing", "pending"}
    for index, promise in enumerate(promises):
        path = f"managementCredibility.promises[{index}]"
        exact_keys(promise, PROMISE_KEYS, path)
        promise = as_dict(promise)
        promise_id = promise.get("id")
        check(isinstance(promise_id, str) and bool(promise_id.strip()), f"{path}.id：必须非空")
        if isinstance(promise_id, str):
            promise_ids.append(promise_id)
        status = promise.get("status")
        check(status in allowed_statuses, f"{path}.status：不支持 {status!r}")
        if status in score_map:
            scores.append(score_map[status])
        for key in (
            "dateOrReportMade", "executive", "category", "promiseStatement", "targetPeriod",
            "targetMetric", "actualResult", "sourcePromise", "sourceActual",
            "verificationNote", "scoringMethod",
        ):
            bilingual(promise.get(key), f"{path}.{key}")
        exact(promise.get("evidenceTier"), "T1", f"{path}.evidenceTier")
        check(promise.get("achievementRatioPct") is None,
              f"{path}.achievementRatioPct：状态法下必须为 null")
    exact(len(promise_ids), len(set(promise_ids)), "管理层承诺 ID 唯一性")
    expected_score = round(sum(scores) / len(scores), 1) if scores else None
    if scores:
        close(management.get("overallScorePct"), expected_score, "管理层已到期承诺状态法平均分", 1e-9)
        check_precision(management.get("overallScorePct"), 1, "managementCredibility.overallScorePct")
    else:
        check(management.get("overallScorePct") is None, "无已到期承诺时 overallScorePct 必须为 null")

    behavioral = data.get("behavioralMoat")
    check(isinstance(behavioral, list) and len(behavioral) == 3, "behavioralMoat：必须恰好三项")
    for index, card in enumerate(behavioral if isinstance(behavioral, list) else []):
        exact_keys(card, {"title", "psychologyLogic", "financialImpact", "source"},
                   f"behavioralMoat[{index}]", optional={"id"})
        for key in ("title", "psychologyLogic", "financialImpact", "source"):
            bilingual(as_dict(card).get(key), f"behavioralMoat[{index}].{key}")

    evidence = data.get("evidenceSources")
    check(isinstance(evidence, list) and len(evidence) >= 6,
          "evidenceSources：至少覆盖三份 10-K、Q4 公告、2026 承诺材料与市场快照")
    evidence = evidence if isinstance(evidence, list) else []
    urls = []
    evidence_texts = []
    for index, source in enumerate(evidence):
        path = f"evidenceSources[{index}]"
        exact_keys(source, {"title", "scope", "url"}, path)
        source = as_dict(source)
        bilingual(source.get("title"), f"{path}.title")
        bilingual(source.get("scope"), f"{path}.scope")
        url = source.get("url")
        check(isinstance(url, str) and url.startswith("https://"), f"{path}.url：必须使用 HTTPS")
        if isinstance(url, str):
            check(not re.search(r"(?:utm_|fbclid|gclid|originReferrer|referrer)", url, re.I),
                  f"{path}.url：禁止追踪参数")
            urls.append(url)
        evidence_texts.append(source_text(source.get("title")) + " " + source_text(source.get("scope")) + " " + str(url))
    exact(len(urls), len(set(urls)), "evidenceSources URL 唯一性")
    for year in ("2023", "2024", "2025"):
        check(any(year in text and re.search(r"10-K", text, re.I) for text in evidence_texts),
              f"evidenceSources：缺少 FY{year} Form 10-K")
    for year in ("2024", "2025"):
        check(any(year in text and re.search(r"Q4|fourth.quarter|第四季度|第四季", text, re.I)
                  and re.search(r"earnings|业绩|業績", text, re.I) for text in evidence_texts),
              f"evidenceSources：缺少 Q4 FY{year} 业绩公告")
    ongoing_2026 = any(
        "2026" in text and bool(re.search(r"ongoing|commitment|promise|承诺|承諾", text, re.I))
        and bool(re.search(r"only|仅|僅|只", text, re.I))
        and "FY2023" in text and "FY2025" in text
        for text in evidence_texts
    )
    check(ongoing_2026, "evidenceSources：2026 材料须明示仅核验 ongoing 承诺，不混入 FY2023–FY2025 年度数组")
    check(any(re.search(r"market|share price|stock price|quote|close|市场|市場|股价|股價|报价|報價|收市|收盤", text, re.I)
              for text in evidence_texts), "evidenceSources：缺少市场快照来源")

    status_counts = {
        status: sum(as_dict(item).get("status") == status for item in forensic_items)
        for status in ("green", "yellow", "red")
    }
    return {
        "statusCounts": status_counts,
        "managementScore": management.get("overallScorePct"),
        "maturedPromises": len(scores),
        "promiseCount": len(promises),
        "ri": ri_result,
        "referencePrice": reference_price,
    }


def print_errors():
    print(f"结果：FAILED——发现 {len(errors)} 项问题")
    for index, error in enumerate(errors, 1):
        print(f"{index:03d}. {error}")


def main():
    print("《GS.US 投行 CPA、双语 Schema、六项排雷与 Residual Income 体检报告》")
    formula_result = run_formula_tests()
    print(f"公式 unittest：{formula_result.testsRun} 项，{len(formula_result.failures) + len(formula_result.errors)} 项失败")

    try:
        raw = DATA_PATH.read_text(encoding="utf-8")
        data = json.loads(raw, parse_constant=reject_constant)
    except (OSError, ValueError) as exc:
        errors.append(f"无法读取或解析数据文件 {DATA_PATH}：{exc}")
        print(f"数据文件：{DATA_PATH}")
        print_errors()
        raise SystemExit(1)
    if not isinstance(data, dict):
        errors.append("JSON 顶层必须是对象")
        print_errors()
        raise SystemExit(1)

    result = validate_company(data, raw)
    meta = as_dict(data.get("meta"))
    name = as_dict(meta.get("name")).get("zh", "GS.US")
    print(f"公司：{name}（{meta.get('ticker', 'GS.US')}）")
    print("期间：FY2023、FY2024、FY2025")
    print(f"独立勾稽与 Schema 断言数：{checks}")
    print(f"双语对象数：{bilingual_objects}")
    print(f"年度数值数组数：{numeric_arrays}")
    print(f"六项排雷灯号：{result['statusCounts']}")
    print(f"管理层承诺：{result['promiseCount']} 条；已到期计分 {result['maturedPromises']} 条；得分 {result['managementScore']}")
    ri_result = result["ri"]
    if ri_result is not None:
        print(
            f"RI：股权价值 {ri_result['equityValue']:,.1f} 百万美元；"
            f"每股 US${ri_result['perShareHkd']:.2f}；P/B {ri_result['impliedPb']:.2f}x"
        )
        reference_price = result["referencePrice"]
        if finite(reference_price) and reference_price > 0:
            difference = (ri_result["perShareHkd"] / reference_price - 1) * 100
            print(f"参考股价：US${reference_price:.2f}；相对股价差 {difference:+.1f}%")

    if errors:
        print_errors()
        raise SystemExit(1)
    print(f"结果：PASS——全部 {checks} 项公司数据断言及 {formula_result.testsRun} 项公式测试通过。")


if __name__ == "__main__":
    main()
