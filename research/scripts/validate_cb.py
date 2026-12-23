#!/usr/bin/env python3
"""CB.US 嚴格 Schema、雙語、保險勾稽、六項排雷與 Residual Income 驗證。

僅依 research/work/technical_contract.md。合成 RI unittest 與公司 RI 復算
分開實作；公司資料不把已存比率、燈號或評分當作計算依據。
"""

import json
import math
import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
DATA_PATH = ROOT / "data" / "companies" / "CB.US.json"
REPORT_PATH = ROOT / "research" / "raw-notes" / "chubb_pc_insurance_and_audit_report.md"
YEARS = ("FY2023", "FY2024", "FY2025")

errors = []
checks = 0
bilingual_objects = 0
numeric_arrays = 0

TOP_LEVEL = {
    "meta", "historicalFinancials", "pcUnderwritingAndReserves", "forensicChecks",
    "behavioralMoat", "dcfAssumptionsBase", "managementCredibility", "fieldSources",
    "calculationBaselines", "citations", "evidenceSources",
}
META_KEYS = {
    "schemaVersion", "ticker", "name", "sector", "tagline", "gallerySummary",
    "moatSection", "accountingStandard", "reportingCurrency", "tradingCurrency",
    "fxRateRmbToHkd", "unit", "unitLabel", "fiscalYears", "overviewKpis",
    "latestMarketSnapshot", "auditTrail",
}
INCOME_FIELDS = (
    "netPremiumsWrittenTotal", "netPremiumsWrittenPc", "netPremiumsWrittenLife",
    "netPremiumsEarned", "netInvestmentIncome", "netRealizedGainsLosses",
    "otherRevenueOrIncome", "revenueTotal", "lossesAndLossExpenses",
    "policyBenefitsLife", "policyAcquisitionCosts", "administrativeExpenses",
    "interestExpense", "otherExpensesAndAmortization", "totalBenefitsAndExpenses",
    "profitBeforeTax", "operatingMarginPct", "incomeTaxExpense",
    "netProfitConsolidated", "nonControllingInterestsProfit", "netProfitIFRS",
    "coreOperatingIncome", "pcUnderwritingIncome",
)
BALANCE_FIELDS = (
    "cashAndEquivalents", "termDepositsAndShortTermInvestments",
    "fixedMaturitiesAndOtherInvestments", "totalInvestments", "reinsuranceRecoverables",
    "deferredPolicyAcquisitionCosts", "goodwill", "otherIntangiblesNet", "totalAssets",
    "unpaidLossesAndLossExpenses", "futurePolicyBenefitsLife", "unearnedPremiums",
    "bankBorrowingsTotal", "leaseLiabilitiesTotal_IFRS16", "totalLiabilities",
    "aociBalance", "shareholdersEquity", "ordinaryShareholdersEquity",
    "tangibleCommonEquity", "nonControllingInterestsEquity", "totalEquity",
)
CASH_FIELDS = (
    "operatingCashFlow_IFRS", "netInvestmentPurchasesOutflow", "dividendsPaid",
    "shareBuybacks", "totalCapitalReturn",
)
KPI_FIELDS = (
    "pcCombinedRatioPct", "pcLossAndLaeRatioPct", "pcExpenseRatioPct",
    "pcCayExCatCombinedRatioPct", "pcCatastropheLossPointsPct",
    "pcPriorPeriodDevelopmentPointsPct", "roeGaapPct", "coreOperatingRoePct",
    "coreOperatingRotePct", "goodwillAndIntangiblesToEquityPct",
    "debtToTotalCapitalPct", "investmentsToEquityX", "bvpsUsd", "bvpsExAociUsd",
    "tbvpsUsd", "tbvpsExAociUsd", "periodEndCommonSharesMillion",
    "dilutedSharesMillion", "epsDilutedGaapUsd", "coreOperatingEpsUsd", "dpsUsd",
)
SECTION_FIELDS = {
    "incomeStatement": INCOME_FIELDS,
    "balanceSheet": BALANCE_FIELDS,
    "cashFlow": CASH_FIELDS,
    "operationalKPIs": KPI_FIELDS,
}
HISTORY_KEYS = {
    "incomeStatement", "balanceSheet", "cashFlow", "operationalKPIs", "revenueMix",
    "revenueMixTitle", "tabLabels", "customFieldLabels", "statementOrder",
}
RISK_NUMERIC_FIELDS = (
    "preTaxCatastropheLossesUsdMillion", "preTaxPriorPeriodDevelopmentUsdMillion",
    "netUnpaidLossesExReinsuranceUsdMillion", "reinsuranceRecoverablesToEquityPct",
    "fixedIncomeDurationYears", "adjustedNetInvestmentIncomeUsdMillion",
)
RISK_KEYS = {
    "segmentNpwSixLines", "segmentUnderwritingIncome", *RISK_NUMERIC_FIELDS,
    "fixedIncomeAvgCreditRating", "tangibleEquityReconciliation",
}
SEGMENT_KEYS = {
    "northAmericaCommercialPc", "northAmericaPersonalPc", "northAmericaAgricultural",
    "overseasGeneral", "globalReinsurance", "lifeInsurance",
}
RECONCILIATION_KEYS = {
    "shareholdersEquity", "goodwill", "otherIntangiblesNet", "tangibleCommonEquity",
    "aociBalance", "shareholdersEquityExAoci", "tangibleCommonEquityExAoci",
    "periodEndCommonSharesMillion", "bvpsUsd", "bvpsExAociUsd", "tbvpsUsd",
    "tbvpsExAociUsd",
}
FORENSIC_KEYS = {
    "id", "name", "formula", "direction", "unit", "valuesByYear", "latestValue",
    "thresholds", "status", "metrics", "calculation", "cpaCommentary", "source",
}
FORENSIC_SPECS = {
    "pc_combined_ratio_discipline": {
        "green": 90.0, "yellow": 96.0, "digits": 1, "tolerance": 0.051,
        "metrics": ("pcNetPremiumsEarned", "pcLossesAndLossExpenses",
                    "pcPolicyAcquisitionCosts", "pcAdministrativeExpenses"),
    },
    "pc_cay_ex_cat_underwriting": {
        "green": 86.0, "yellow": 91.0, "digits": 1, "tolerance": 0.051,
        "metrics": ("pcCombinedRatioPct", "pcCatastropheLossPointsPct",
                    "pcPriorPeriodDevelopmentPointsPct"),
    },
    "pc_catastrophe_loss_load": {
        "green": 5.0, "yellow": 8.0, "digits": 1, "tolerance": 0.051,
        "metrics": ("pcNetPremiumsEarned", "preTaxCatastropheLossesUsdMillion"),
    },
    "pc_reserve_development_integrity": {
        "green": 0.0, "yellow": 2.0, "digits": 1, "tolerance": 0.051,
        "metrics": ("pcNetPremiumsEarned", "preTaxPriorPeriodDevelopmentUsdMillion"),
    },
    "pc_goodwill_intangible_overhang": {
        "green": 20.0, "yellow": 35.0, "digits": 2, "tolerance": 0.0051,
        "metrics": ("goodwill", "otherIntangiblesNet", "shareholdersEquity"),
    },
    "pc_financial_leverage_and_aoci": {
        "green": 22.0, "yellow": 28.0, "digits": 2, "tolerance": 0.0051,
        "metrics": ("bankBorrowingsTotal", "shareholdersEquity", "aociBalance",
                    "investmentsToEquityX", "reinsuranceRecoverables"),
    },
}
DCF_KEYS = {
    "valuationModel", "projectionYears", "baseBookValue", "baseRoePct", "roeTargetPct",
    "costOfEquityPct", "payoutRatioPct", "terminalGrowthPct", "comparableMultiples",
    "rationale",
}
NUMERIC_ASSUMPTIONS = (
    "baseBookValue", "baseRoePct", "roeTargetPct", "costOfEquityPct",
    "payoutRatioPct", "terminalGrowthPct",
)
FCFF_FIELDS = {
    "revenueCagr5YrBasePct", "grossMarginTargetPct", "ebitMarginTargetPct",
    "effectiveTaxRatePct", "capexPctOfRevenue", "daPctOfRevenue",
    "nwcChangePctOfRevenueDelta", "waccBasePct",
}
PROMISE_KEYS = {
    "id", "dateOrReportMade", "executive", "category", "promiseStatement",
    "targetPeriod", "targetMetric", "actualResult", "achievementRatioPct", "status",
    "sourcePromise", "sourceActual", "evidenceTier", "verificationNote", "scoringMethod",
}
SCORE_MAP = {"met": 100, "exceeded": 100, "partial": 50, "missed": 0, "delayed": 0}
RI_OUTPUT_KEYS = {
    "modelType", "discountConvention", "baseBookValue", "yearlyProjection",
    "explicitPeriodPv", "terminalValue", "pvTerminalValue", "totalExcessPv",
    "enterpriseValue", "equityValue", "perShareHkd", "impliedPb", "terminalValuePct",
}
RI_ROW_KEYS = {
    "year", "openingBookValue", "roePct", "netIncome", "dividends", "closingBookValue",
    "capitalCharge", "residualIncome", "fcff", "discountFactor", "pvResidualIncome", "pvFcff",
}


def check(condition, message):
    global checks
    checks += 1
    if not condition:
        errors.append(message)


def finite(value):
    try:
        return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)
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
    return sum(values) if isinstance(values, list) and all(finite(value) for value in values) else None


def close(actual, expected, label, tolerance=0.11):
    valid = finite(actual) and finite(expected) and math.isclose(
        actual, expected, rel_tol=0.0, abs_tol=tolerance
    )
    check(valid, f"{label}：獨立復算應為 {expected}，實際為 {actual}，容差 {tolerance}")


def exact(actual, expected, label):
    check(actual == expected, f"{label}：應為 {expected!r}，實際為 {actual!r}")


def exact_keys(value, required, path, optional=()):
    check(isinstance(value, dict), f"{path}：必須是對象")
    if not isinstance(value, dict):
        return
    actual = set(value)
    missing = set(required) - actual
    extra = actual - set(required) - set(optional)
    check(not missing, f"{path}：缺少鍵 {sorted(missing)}")
    check(not extra, f"{path}：存在 Schema 外鍵 {sorted(extra)}")


def bilingual(value, path):
    check(isinstance(value, dict), f"{path}：必須是 zh/en 雙語對象")
    if not isinstance(value, dict):
        return
    exact(set(value), {"zh", "en"}, f"{path} 語言鍵")
    for language in ("zh", "en"):
        text = value.get(language)
        check(isinstance(text, str) and bool(text.strip()), f"{path}.{language}：必須是非空字符串")
    english = value.get("en")
    if isinstance(english, str):
        check(not re.search(r"[\u3400-\u9fff]", english), f"{path}.en：含有未翻譯中文")


def walk_bilingual_and_numbers(value, path="$"):
    global bilingual_objects
    if isinstance(value, dict):
        check("tc" not in value, f"{path}：禁止 tc 鍵")
        if "zh" in value or "en" in value:
            bilingual_objects += 1
            bilingual(value, path)
        for key, child in value.items():
            walk_bilingual_and_numbers(child, f"{path}.{key}")
    elif isinstance(value, list):
        for index, child in enumerate(value):
            walk_bilingual_and_numbers(child, f"{path}[{index}]")
    elif isinstance(value, (int, float)) and not isinstance(value, bool):
        check(finite(value), f"{path}：數字必須有限")


def numeric_series(series, path):
    global numeric_arrays
    numeric_arrays += 1
    check(isinstance(series, list), f"{path}：必須是三年數值數組")
    if not isinstance(series, list):
        return
    exact(len(series), 3, f"{path} 長度")
    for index, value in enumerate(series):
        check(finite(value), f"{path}[{index}]：必須是有限數字且不得為 bool，實際為 {value!r}")


def check_precision(value, digits, label):
    valid = finite(value) and math.isclose(value, round(value, digits), rel_tol=0.0, abs_tol=1e-9)
    check(valid, f"{label}：最多保留 {digits} 位小數，實際為 {value}")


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


def source_text(source):
    source = as_dict(source)
    return " ".join(source.get(language, "") for language in ("zh", "en")
                    if isinstance(source.get(language), str))


def field_source_text(field_sources, section, key):
    sources = as_dict(field_sources.get(section)).get(key)
    if isinstance(sources, list):
        return " ".join(source_text(source) for source in sources)
    return source_text(sources)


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


def check_first_sentence(value, path):
    value = as_dict(value)
    zh = first_sentence(value.get("zh"), "zh")
    en = first_sentence(value.get("en"), "en")
    zh_length = len(re.sub(r"\s+", "", zh))
    en_words = re.findall(r"[A-Za-z0-9]+(?:[’'-][A-Za-z0-9]+)*", en)
    check(22 <= zh_length <= 45, f"{path} 中文首句須為 22–45 字，實際 {zh_length}")
    check(15 <= len(en_words) <= 28, f"{path} 英文首句須為 15–28 詞，實際 {len(en_words)}")
    check(not re.search(r"\b(?:U\.S\.|e\.g\.|vs\.)", en, re.I),
          f"{path} 英文首句禁止使用易誤切縮寫")


def check_official_source(source, path, year=None):
    bilingual(source, path)
    text = source_text(source)
    if year:
        check(year[-4:] in text, f"{path}：必須標明對應財年 {year}")
    check(bool(re.search(r"https://[^\s；;]+", text, re.I)), f"{path}：缺少官方 HTTPS URL")
    is_10k = bool(re.search(r"\b10-K\b", text, re.I))
    if is_10k:
        check(bool(re.search(r"https://www\.sec\.gov/Archives/edgar/data/\d+/\d+/[^\s；;]+", text, re.I)),
              f"{path}：10-K 來源必須包含 SEC Archives URL")
        check(bool(re.search(r"\bitem\b|\bnote\b|consolidated|statement|附注|附註|報表|报表", text, re.I)),
              f"{path}：10-K 來源缺少 Item、Note 或報表定位")
    else:
        check(bool(re.search(r"financial supplement|earnings release|results|supplement|業績|业绩|補充|补充", text, re.I)),
              f"{path}：非 10-K 來源須標明正式業績公告或 Financial Supplement")
        check(bool(re.search(r"table|schedule|exhibit|表\s*\w*|附表|表格", text, re.I)),
              f"{path}：非 10-K 來源缺少表名或附表定位")
        check(bool(re.search(r"https://[^\s]*(?:sec\.gov|chubb\.com|q4cdn\.com)[^\s]*", text, re.I)),
              f"{path}：非 10-K 來源須使用公司或 SEC 官方 URL")
    check(bool(re.search(r"\bpp?\.\s*\d+|printed\s+pages?\s*\d+|印刷页|印刷頁|公告頁|公告页", text, re.I)),
          f"{path}：缺少官方印刷頁或公告頁")
    check(bool(re.search(
        r"USD|US\$|美元|million|百萬|百万|percent|百分比|ratio|比率|points|點|点|"
        r"shares|股數|股数|rating|評級|评级|years|年|duration|存續|存续", text, re.I
    )), f"{path}：缺少金額、百分比或其他適用單位")
    check(bool(re.search(
        r"sign|signed|positive|negative|absolute|as reported|正負|正负|正數|正数|負數|负数|"
        r"絕對值|绝对值|原符號|原符号|原表|favorable|unfavorable|有利|不利", text, re.I
    )), f"{path}：缺少正負號或原表列示口径")
    check(bool(re.search(
        r"derived|calculated|recomputed|reported|disclosed|official.{0,40}(?:reconciliation|adjustment|denominator)|"
        r"衍生|復算|复算|計算|计算|官方披露|官方.{0,20}(?:調節|调节|調整|调整|分母)|原表|原始", text, re.I
    )), f"{path}：未說明官方披露或衍生復算屬性")
    check(bool(re.search(
        r"recast|restated|reclassified|comparative|as reported|as presented|重列|重述|重分類|重分类|"
        r"比較|比较|原披露|未重列|未重述", text, re.I
    )), f"{path}：未說明重列或比較數口径")


def reject_constant(value):
    raise ValueError(f"JSON 禁止非有限常量：{value}")


def run_residual_income(input_value):
    """只供合成 unittest：逐行復刻實際 dcf.js，不增加便利輸出鍵。"""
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

    base_bv = input_value.get("baseBookValue") if finite(input_value.get("baseBookValue")) else assumptions.get("baseBookValue")
    if finite(input_value.get("baseRoePct")):
        base_roe = input_value.get("baseRoePct")
    elif finite(assumptions.get("baseRoePct")):
        base_roe = assumptions.get("baseRoePct")
    else:
        base_roe = assumptions.get("roeTargetPct")
    shares = input_value.get("dilutedSharesMillion")
    fx = input_value.get("fxRateRmbToHkd")
    years_value = assumptions.get("projectionYears")
    if not all(finite(value) for value in (base_bv, base_roe, shares, fx)):
        raise ValueError("base book value, base ROE, shares and fx must be finite")
    if not float(years_value).is_integer() or years_value < 1:
        raise ValueError("projectionYears must be an integer >= 1")
    years = int(years_value)
    if base_bv <= 0 or shares <= 0 or fx <= 0:
        raise ValueError("base book value, shares and fx must be positive")
    target_roe = assumptions.get("roeTargetPct")
    if not -50 <= base_roe <= 100 or not -50 <= target_roe <= 100:
        raise ValueError("ROE outside [-50, 100]")
    ke_pct = assumptions.get("costOfEquityPct")
    payout_pct = assumptions.get("payoutRatioPct")
    g_pct = assumptions.get("terminalGrowthPct")
    if ke_pct <= 0 or not 0 <= payout_pct <= 100 or g_pct <= -50:
        raise ValueError("invalid Ke, payout or terminal growth")
    ke, payout, growth = ke_pct / 100, payout_pct / 100, g_pct / 100
    if ke <= growth:
        raise ValueError("INVALID_TERMINAL_SPREAD")

    rows = []
    opening = base_bv
    explicit_pv = 0.0
    try:
        for year in range(1, years + 1):
            roe_pct = base_roe + (target_roe - base_roe) * (year / years)
            net_income = opening * roe_pct / 100
            dividends = max(0.0, net_income * payout)
            closing = opening + net_income - dividends
            capital_charge = opening * ke
            residual = net_income - capital_charge
            discount = 1 / (1 + ke) ** year
            pv_residual = residual * discount
            calculated = (opening, roe_pct, net_income, dividends, closing,
                          capital_charge, residual, discount, pv_residual)
            if not all(finite(value) for value in calculated):
                raise ValueError(f"year {year} produced a non-finite result")
            rows.append({
                "year": year, "openingBookValue": opening, "roePct": roe_pct,
                "netIncome": net_income, "dividends": dividends, "closingBookValue": closing,
                "capitalCharge": capital_charge, "residualIncome": residual, "fcff": residual,
                "discountFactor": discount, "pvResidualIncome": pv_residual, "pvFcff": pv_residual,
            })
            explicit_pv += pv_residual
            opening = closing
        last = rows[-1]
        next_ri = (target_roe / 100 - ke) * last["closingBookValue"]
        terminal_value = next_ri / (ke - growth)
        pv_terminal = terminal_value * last["discountFactor"]
        total_excess = explicit_pv + pv_terminal
        raw_equity = base_bv + total_excess
        equity = max(0.0, raw_equity)
        per_share_hkd = equity / shares * fx
        implied_pb = equity / base_bv
        terminal_pct = None if equity == 0 else pv_terminal / equity * 100
    except (OverflowError, ZeroDivisionError) as exc:
        raise ValueError(f"non-finite Residual Income calculation: {exc}") from exc
    if not all(finite(value) for value in (
        explicit_pv, terminal_value, pv_terminal, total_excess, raw_equity,
        equity, per_share_hkd, implied_pb,
    )):
        raise ValueError("Residual Income produced a non-finite valuation result")
    return {
        "modelType": "residual_income", "discountConvention": "year_end",
        "baseBookValue": base_bv, "yearlyProjection": rows, "explicitPeriodPv": explicit_pv,
        "terminalValue": terminal_value, "pvTerminalValue": pv_terminal,
        "totalExcessPv": total_excess, "enterpriseValue": equity, "equityValue": equity,
        "perShareHkd": per_share_hkd, "impliedPb": implied_pb, "terminalValuePct": terminal_pct,
    }


class ResidualIncomeFormulaTests(unittest.TestCase):
    def assumptions(self, **changes):
        value = {
            "projectionYears": 5, "baseBookValue": 1000.0, "baseRoePct": 15.0,
            "roeTargetPct": 15.0, "costOfEquityPct": 10.0,
            "payoutRatioPct": 80.0, "terminalGrowthPct": 3.0,
        }
        value.update(changes)
        return value

    def payload(self, assumption_changes=None, **changes):
        value = {
            "assumptions": self.assumptions(**(assumption_changes or {})),
            "dilutedSharesMillion": 100.0, "fxRateRmbToHkd": 1.0,
        }
        value.update(changes)
        return value

    def test_gordon_identity_above_and_below_book(self):
        for years in (1, 3, 5, 10):
            with self.subTest(case="premium", years=years):
                result = run_residual_income(self.payload({"projectionYears": years}))
                self.assertAlmostEqual(result["impliedPb"], 12 / 7, places=9)
                self.assertAlmostEqual(result["perShareHkd"], 10 * 12 / 7, places=9)
        for years in (1, 3, 5, 10):
            with self.subTest(case="discount", years=years):
                result = run_residual_income(self.payload({
                    "projectionYears": years, "baseBookValue": 2000.0,
                    "baseRoePct": 8.0, "roeTargetPct": 8.0, "costOfEquityPct": 11.0,
                    "payoutRatioPct": 75.0, "terminalGrowthPct": 2.0,
                }, dilutedSharesMillion=200.0))
                self.assertAlmostEqual(result["impliedPb"], 2 / 3, places=9)
                self.assertAlmostEqual(result["perShareHkd"], 10 * 2 / 3, places=9)

    def test_terminal_value_excludes_one_plus_g_and_uses_year_n_discount(self):
        result = run_residual_income(self.payload({
            "projectionYears": 3, "baseRoePct": 12.0, "roeTargetPct": 15.0,
        }))
        last = result["yearlyProjection"][-1]
        expected = (0.15 - 0.10) * last["closingBookValue"] / (0.10 - 0.03)
        self.assertAlmostEqual(result["terminalValue"], expected, places=9)
        self.assertNotAlmostEqual(result["terminalValue"], expected * 1.03, places=7)
        self.assertAlmostEqual(result["pvTerminalValue"], expected / 1.10 ** 3, places=9)
        self.assertAlmostEqual(result["pvTerminalValue"], expected * last["discountFactor"], places=9)

    def test_invalid_containers_missing_fields_and_nonfinite_values(self):
        for invalid in (None, [], "object", 1):
            with self.subTest(input=invalid):
                with self.assertRaises(ValueError):
                    run_residual_income(invalid)
            with self.subTest(assumptions=invalid):
                with self.assertRaises(ValueError):
                    run_residual_income(self.payload(assumptions=invalid))
        for field in (
            "projectionYears", "baseBookValue", "roeTargetPct", "costOfEquityPct",
            "payoutRatioPct", "terminalGrowthPct",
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
                    run_residual_income(self.payload({"costOfEquityPct": ke, "terminalGrowthPct": growth}))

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
        self.assertEqual(result["perShareHkd"], 0.0)
        self.assertEqual(result["impliedPb"], 0.0)
        self.assertIsNone(result["terminalValuePct"])

    def test_override_priority_and_target_roe_fallback(self):
        result = run_residual_income(self.payload(
            {"projectionYears": 2, "baseRoePct": 10.0, "roeTargetPct": 12.0},
            baseBookValue=2000.0, baseRoePct=20.0,
        ))
        self.assertEqual(result["baseBookValue"], 2000.0)
        self.assertEqual(result["yearlyProjection"][0]["roePct"], 16.0)
        fallback_input = self.payload(
            {"projectionYears": 2, "baseBookValue": 3000.0, "baseRoePct": 10.0, "roeTargetPct": 12.0},
            baseBookValue=None, baseRoePct=None,
        )
        fallback = run_residual_income(fallback_input)
        self.assertEqual(fallback["baseBookValue"], 3000.0)
        self.assertEqual(fallback["yearlyProjection"][0]["roePct"], 11.0)
        target_only = self.payload({"projectionYears": 1, "roeTargetPct": 14.0})
        del target_only["assumptions"]["baseRoePct"]
        self.assertEqual(run_residual_income(target_only)["yearlyProjection"][0]["roePct"], 14.0)

    def test_fx_and_shares_only_affect_per_share(self):
        base = run_residual_income(self.payload())
        converted = run_residual_income(self.payload(dilutedSharesMillion=200.0, fxRateRmbToHkd=2.0))
        self.assertEqual(base["equityValue"], converted["equityValue"])
        self.assertEqual(base["impliedPb"], converted["impliedPb"])
        self.assertEqual(base["perShareHkd"], converted["perShareHkd"])
        self.assertEqual(base["yearlyProjection"], converted["yearlyProjection"])

    def test_nonfinite_extreme_results_are_rejected(self):
        with self.assertRaises(ValueError):
            run_residual_income(self.payload({
                "projectionYears": 1, "baseBookValue": 1e308,
                "baseRoePct": 100.0, "roeTargetPct": 100.0, "payoutRatioPct": 0.0,
            }))

    def test_actual_output_shape_has_no_validator_aliases(self):
        result = run_residual_income(self.payload())
        self.assertEqual(set(result), RI_OUTPUT_KEYS)
        self.assertNotIn("perShare", result)
        self.assertEqual(result["modelType"], "residual_income")
        self.assertEqual(result["discountConvention"], "year_end")
        self.assertEqual(result["enterpriseValue"], result["equityValue"])
        for row in result["yearlyProjection"]:
            self.assertEqual(set(row), RI_ROW_KEYS)
            self.assertNotIn("retainedEarnings", row)

    def test_status_thresholds_include_equality(self):
        self.assertEqual(status_for(90.0, "lower", {"green": 90.0, "yellow": 96.0}), "green")
        self.assertEqual(status_for(96.0, "lower", {"green": 90.0, "yellow": 96.0}), "yellow")
        self.assertEqual(status_for(96.01, "lower", {"green": 90.0, "yellow": 96.0}), "red")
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


def recompute_company_residual_income(assumptions, shares, fx):
    """公司資料專用獨立復算；不得調用合成測試的 run_residual_income。"""
    if not isinstance(assumptions, dict):
        raise ValueError("公司 RI assumptions 必須是對象")
    required = NUMERIC_ASSUMPTIONS + ("projectionYears",)
    if not all(finite(assumptions.get(key)) for key in required):
        raise ValueError("公司 RI 數值假設缺失或非有限")
    if not finite(shares) or not finite(fx) or shares <= 0 or fx <= 0:
        raise ValueError("公司 RI 股數與 FX 必須為正有限數")
    years_value = assumptions["projectionYears"]
    if not float(years_value).is_integer() or years_value < 1:
        raise ValueError("公司 RI projectionYears 必須為至少 1 的整數")
    years = int(years_value)
    bv0 = assumptions["baseBookValue"]
    base_roe = assumptions["baseRoePct"]
    target_roe = assumptions["roeTargetPct"]
    ke_pct = assumptions["costOfEquityPct"]
    payout_pct = assumptions["payoutRatioPct"]
    g_pct = assumptions["terminalGrowthPct"]
    if bv0 <= 0 or not -50 <= base_roe <= 100 or not -50 <= target_roe <= 100:
        raise ValueError("公司 RI BV 或 ROE 超出邊界")
    if ke_pct <= 0 or not 0 <= payout_pct <= 100 or g_pct <= -50:
        raise ValueError("公司 RI Ke、payout 或 g 超出邊界")
    ke, payout, growth = ke_pct / 100, payout_pct / 100, g_pct / 100
    if ke <= growth:
        raise ValueError("INVALID_TERMINAL_SPREAD")

    opening = bv0
    explicit = 0.0
    rows = []
    try:
        for year in range(1, years + 1):
            roe_pct = ((years - year) * base_roe + year * target_roe) / years
            income = opening * roe_pct / 100
            dividend = max(0.0, income * payout)
            closing = opening + income - dividend
            charge = opening * ke
            residual = income - charge
            df = (1 + ke) ** (-year)
            pv_residual = residual * df
            if not all(finite(value) for value in (
                opening, roe_pct, income, dividend, closing, charge, residual, df, pv_residual
            )):
                raise ValueError("公司 RI 出現非有限中間值")
            rows.append({
                "year": year, "openingBookValue": opening, "roePct": roe_pct,
                "netIncome": income, "dividends": dividend, "closingBookValue": closing,
                "capitalCharge": charge, "residualIncome": residual, "fcff": residual,
                "discountFactor": df, "pvResidualIncome": pv_residual, "pvFcff": pv_residual,
            })
            explicit += pv_residual
            opening = closing
        terminal = (target_roe / 100 - ke) * opening / (ke - growth)
        pv_terminal = terminal * rows[-1]["discountFactor"]
        total_excess = explicit + pv_terminal
        raw_equity = bv0 + total_excess
        equity = max(0.0, raw_equity)
        per_share = equity / shares * fx
        implied = equity / bv0
        terminal_pct = None if equity == 0 else pv_terminal / equity * 100
    except (OverflowError, ZeroDivisionError) as exc:
        raise ValueError(f"公司 RI 非有限計算：{exc}") from exc
    if not all(finite(value) for value in (
        explicit, terminal, pv_terminal, total_excess, raw_equity, equity, per_share, implied
    )):
        raise ValueError("公司 RI 出現非有限估值輸出")
    return {
        "modelType": "residual_income", "discountConvention": "year_end", "baseBookValue": bv0,
        "yearlyProjection": rows, "explicitPeriodPv": explicit, "terminalValue": terminal,
        "pvTerminalValue": pv_terminal, "totalExcessPv": total_excess,
        "enterpriseValue": equity, "equityValue": equity, "perShareHkd": per_share,
        "impliedPb": implied, "terminalValuePct": terminal_pct,
    }


def ppd_points_sign(text):
    favorable_positive = bool(re.search(
        r"(?:favorable|favourable|beneficial|release).{0,100}(?:positive|plus sign)|"
        r"(?:positive|plus sign).{0,100}(?:favorable|favourable|beneficial|release)|"
        r"有利.{0,40}(?:正數|正数|正號|正号)|(?:正數|正数|正號|正号).{0,40}有利", text, re.I
    ))
    favorable_negative = bool(re.search(
        r"(?:favorable|favourable|beneficial|release).{0,100}negative|"
        r"negative.{0,100}(?:favorable|favourable|beneficial|release)|"
        r"有利.{0,40}(?:負數|负数|負號|负号)|(?:負數|负数|負號|负号).{0,40}有利", text, re.I
    ))
    if favorable_positive == favorable_negative:
        return None
    return -1 if favorable_positive else 1


def validate_company(data, raw):
    meta = as_dict(data.get("meta"))
    history = as_dict(data.get("historicalFinancials"))
    income = as_dict(history.get("incomeStatement"))
    balance = as_dict(history.get("balanceSheet"))
    cash = as_dict(history.get("cashFlow"))
    kpis = as_dict(history.get("operationalKPIs"))
    risk = as_dict(data.get("pcUnderwritingAndReserves"))
    field_sources = as_dict(data.get("fieldSources"))
    labels = as_dict(history.get("customFieldLabels"))
    citations = as_dict(data.get("citations"))

    # 1. 嚴格 Schema、固定口径、雙語與全文文本衛生。
    exact_keys(data, TOP_LEVEL, "root")
    exact_keys(meta, META_KEYS, "meta")
    exact(meta.get("schemaVersion"), "2.0", "meta.schemaVersion")
    exact(meta.get("ticker"), "CB.US", "meta.ticker")
    exact(meta.get("name"), {"zh": "安达保险 Chubb", "en": "Chubb Limited"}, "meta.name")
    exact(meta.get("accountingStandard"), "US GAAP", "meta.accountingStandard")
    exact(meta.get("reportingCurrency"), "USD", "meta.reportingCurrency")
    exact(meta.get("tradingCurrency"), "USD", "meta.tradingCurrency")
    exact(meta.get("unit"), "USD_Million", "meta.unit")
    exact(meta.get("unitLabel"), {"zh": "百万美元", "en": "USD Million"}, "meta.unitLabel")
    exact(meta.get("fiscalYears"), list(YEARS), "meta.fiscalYears")
    check(finite(meta.get("fxRateRmbToHkd")) and meta.get("fxRateRmbToHkd") == 1.0,
          "meta.fxRateRmbToHkd：CB 的 USD/USD 兼容乘數必須為 1.0")
    bilingual(meta.get("sector"), "meta.sector")
    bilingual(meta.get("tagline"), "meta.tagline")
    check_first_sentence(meta.get("tagline"), "meta.tagline")
    moat_section = as_dict(meta.get("moatSection"))
    exact_keys(moat_section, {"nav", "title", "note"}, "meta.moatSection")
    for key in ("nav", "title", "note"):
        bilingual(moat_section.get(key), f"meta.moatSection.{key}")

    lowered = raw.lower()
    for forbidden in ("TBD", "TODO", "FIXME", "...", "……"):
        check(forbidden not in raw, f"全文禁止占位文本 {forbidden}")
    for forbidden in (
        "utm_", "fbclid", "gclid", "originreferrer", "大白话", "人话", "兜里", "脑洞",
        "cool stuff", "项目任务书", "根据提示词", "作战指令", "placeholder", "lorem ipsum", "待补", "待補",
    ):
        check(forbidden not in lowered, f"全文禁用字樣：{forbidden}")
    walk_bilingual_and_numbers(data)

    summary = as_dict(meta.get("gallerySummary"))
    exact_keys(summary, {"heroMetric", "heroMetricLabel", "shortHook", "specimenMetric", "specimenSub"},
               "meta.gallerySummary")
    hero = summary.get("heroMetric")
    check(isinstance(hero, str) and 0 < len(hero) <= 8,
          "gallerySummary.heroMetric：須為 1–8 字符純字符串")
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
                  f"gallerySummary.{key}.{language}：長度須 <= {limit}")

    cards = meta.get("overviewKpis")
    check(isinstance(cards, list) and len(cards) == 4, "meta.overviewKpis：必須恰好四張卡片")
    card_texts = []
    for index, card in enumerate(cards if isinstance(cards, list) else []):
        path = f"meta.overviewKpis[{index}]"
        exact_keys(card, {"label", "displayValue", "note", "source"}, path)
        card = as_dict(card)
        display = card.get("displayValue")
        check(isinstance(display, str) and 0 < len(display) <= 12,
              f"{path}.displayValue：須為 <=12 字符純字符串")
        for key in ("label", "note", "source"):
            bilingual(card.get(key), f"{path}.{key}")
        card_texts.append(" ".join(source_text(card.get(key)) for key in ("label", "note")))
    overview_text = " ".join(card_texts)
    for pattern, label in (
        (r"\bNPW\b|net premiums written|淨保費|净保费", "NPW"),
        (r"combined ratio|綜合成本率|综合成本率", "P&C combined ratio"),
        (r"core operating rote|核心經營", "Core Operating ROTE"),
        (r"\bTBVPS\b|tangible book value per share|每股有形", "TBVPS"),
    ):
        check(bool(re.search(pattern, overview_text, re.I)), f"overviewKpis：缺少 {label} 卡片")
    for index, card in enumerate(cards if isinstance(cards, list) else []):
        card = as_dict(card)
        label_text = source_text(card.get("label"))
        display = card.get("displayValue")
        card_source = source_text(card.get("source"))
        check(bool(re.search(r"https://[^\s；;]+", card_source, re.I)),
              f"meta.overviewKpis[{index}].source：必須含官方 HTTPS URL")
        if re.search(r"net premiums written|\bNPW\b|淨簽單保費|净签单保费", label_text, re.I):
            check(has_number(display, divide(at(income.get("netPremiumsWrittenTotal"), -1), 1000), 1),
                  f"meta.overviewKpis[{index}] NPW 展示值未綁定 FY2025 十億美元口径")
        elif re.search(r"combined ratio|綜合成本率|综合成本率", label_text, re.I):
            check(has_number(display, at(kpis.get("pcCombinedRatioPct"), -1), 1),
                  f"meta.overviewKpis[{index}] combined ratio 展示值未綁定 FY2025 KPI")
        elif re.search(r"core operating rote|核心經營|核心经营", label_text, re.I):
            check(has_number(display, at(kpis.get("coreOperatingRotePct"), -1), 1),
                  f"meta.overviewKpis[{index}] Core ROTE 展示值未綁定 FY2025 KPI")
        elif re.search(r"\bTBVPS\b|tangible book value per share|每股有形", label_text, re.I):
            check(has_number(display, at(kpis.get("tbvpsUsd"), -1), 2),
                  f"meta.overviewKpis[{index}] TBVPS 展示值未綁定 FY2025 KPI")

    snapshot = as_dict(meta.get("latestMarketSnapshot"))
    exact_keys(snapshot, {"dilutedSharesMillion", "referenceSharePriceHkd", "source"},
               "meta.latestMarketSnapshot")
    shares = snapshot.get("dilutedSharesMillion")
    reference_price = snapshot.get("referenceSharePriceHkd")
    check(finite(shares) and shares > 0, "snapshot.dilutedSharesMillion：必須為正的期末股數")
    check(finite(reference_price) and reference_price > 0,
          "snapshot.referenceSharePriceHkd：必須為正的美元常規收市價")
    bilingual(snapshot.get("source"), "meta.latestMarketSnapshot.source")
    snapshot_text = source_text(snapshot.get("source"))
    check(bool(re.search(r"period.end|期末", snapshot_text, re.I)),
          "snapshot.source：須說明期末股數口径")
    check(bool(re.search(r"weighted.average|加權平均|加权平均", snapshot_text, re.I))
          and bool(re.search(r"not|並非|并非|不是|不得|不同於|不同于", snapshot_text, re.I)),
          "snapshot.source：須說明期末股數不是 EPS 加權平均攤薄股數")
    check(bool(re.search(r"\b20\d{2}-\d{2}-\d{2}\b", snapshot_text)),
          "snapshot.source：缺少 YYYY-MM-DD 股價日期")
    check("referenceSharePriceHkd" in snapshot_text and "dilutedSharesMillion" in snapshot_text
          and "fxRateRmbToHkd" in snapshot_text and "USD" in snapshot_text and "1.0" in snapshot_text,
          "snapshot.source：須說明兩個 legacy 鍵均為 USD 且 FX=1.0")
    check(bool(re.search(r"regular.session|unadjusted|常規時段|常规时段|未調整|未调整", snapshot_text, re.I)),
          "snapshot.source：須說明常規時段未調整收市價")

    trail = as_dict(meta.get("auditTrail"))
    exact_keys(trail, {"reportPath", "jsonPath", "validatorPath"}, "meta.auditTrail")
    exact(trail.get("reportPath"), "../research/raw-notes/chubb_pc_insurance_and_audit_report.md",
          "auditTrail.reportPath")
    exact(trail.get("jsonPath"), "../data/companies/CB.US.json", "auditTrail.jsonPath")
    exact(trail.get("validatorPath"), "../research/scripts/validate_cb.py", "auditTrail.validatorPath")
    check(REPORT_PATH.is_file(), f"研究底稿不存在：{REPORT_PATH}")

    # 2. 三年主表、風險明細、標籤、順序與逐字段來源。
    exact_keys(history, HISTORY_KEYS, "historicalFinancials")
    sections = {
        "incomeStatement": income, "balanceSheet": balance,
        "cashFlow": cash, "operationalKPIs": kpis,
    }
    statement_order = as_dict(history.get("statementOrder"))
    exact_keys(statement_order, set(SECTION_FIELDS), "historicalFinancials.statementOrder")
    tab_labels = as_dict(history.get("tabLabels"))
    exact_keys(tab_labels, set(SECTION_FIELDS), "historicalFinancials.tabLabels")
    for section_name in SECTION_FIELDS:
        bilingual(tab_labels.get(section_name), f"tabLabels.{section_name}")
    bilingual(history.get("revenueMixTitle"), "historicalFinancials.revenueMixTitle")
    exact_keys(field_sources, set(SECTION_FIELDS) | {"pcUnderwritingAndReserves"}, "fieldSources")

    for section_name, required_tuple in SECTION_FIELDS.items():
        required = set(required_tuple)
        section = sections[section_name]
        exact_keys(section, required, f"historicalFinancials.{section_name}")
        exact_keys(as_dict(field_sources.get(section_name)), required, f"fieldSources.{section_name}")
        order = statement_order.get(section_name)
        check(isinstance(order, list), f"statementOrder.{section_name}：必須是數組")
        if isinstance(order, list):
            exact(set(order), required, f"statementOrder.{section_name} 字段集合")
            exact(len(order), len(required), f"statementOrder.{section_name} 不得重複")
        for key in required_tuple:
            numeric_series(section.get(key), f"{section_name}.{key}")
            check(key in labels, f"customFieldLabels 缺少 {section_name}.{key}")
            sources = as_dict(field_sources.get(section_name)).get(key)
            check(isinstance(sources, list) and len(sources) == 3,
                  f"fieldSources.{section_name}.{key}：必須有三個逐年來源")
            for index, source in enumerate(sources if isinstance(sources, list) else []):
                check_official_source(source, f"fieldSources.{section_name}.{key}[{index}]", YEARS[index])

    exact_keys(risk, RISK_KEYS, "pcUnderwritingAndReserves")
    exact_keys(as_dict(field_sources.get("pcUnderwritingAndReserves")), RISK_KEYS,
               "fieldSources.pcUnderwritingAndReserves")
    segment_npw = as_dict(risk.get("segmentNpwSixLines"))
    segment_income = as_dict(risk.get("segmentUnderwritingIncome"))
    exact_keys(segment_npw, SEGMENT_KEYS, "pcUnderwritingAndReserves.segmentNpwSixLines")
    exact_keys(segment_income, SEGMENT_KEYS, "pcUnderwritingAndReserves.segmentUnderwritingIncome")
    for segment in SEGMENT_KEYS:
        numeric_series(segment_npw.get(segment), f"segmentNpwSixLines.{segment}")
        numeric_series(segment_income.get(segment), f"segmentUnderwritingIncome.{segment}")
        check(segment in labels, f"customFieldLabels 缺少分部 {segment}")
    for key in RISK_NUMERIC_FIELDS:
        numeric_series(risk.get(key), f"pcUnderwritingAndReserves.{key}")
        check(key in labels, f"customFieldLabels 缺少風險原數 {key}")
    ratings = risk.get("fixedIncomeAvgCreditRating")
    check(isinstance(ratings, list) and len(ratings) == 3
          and all(isinstance(value, str) and bool(value.strip()) for value in ratings),
          "fixedIncomeAvgCreditRating：必須是三個非空信用評級字符串")
    check("fixedIncomeAvgCreditRating" in labels, "customFieldLabels 缺少 fixedIncomeAvgCreditRating")
    check("tangibleEquityReconciliation" in labels, "customFieldLabels 缺少 tangibleEquityReconciliation")
    for key in RISK_KEYS:
        sources = as_dict(field_sources.get("pcUnderwritingAndReserves")).get(key)
        check(isinstance(sources, list) and len(sources) == 3,
              f"fieldSources.pcUnderwritingAndReserves.{key}：必須有三個來源")
        for index, source in enumerate(sources if isinstance(sources, list) else []):
            check_official_source(source, f"fieldSources.pcUnderwritingAndReserves.{key}[{index}]", YEARS[index])

    reconciliation = risk.get("tangibleEquityReconciliation")
    check(isinstance(reconciliation, list) and len(reconciliation) == 3,
          "tangibleEquityReconciliation：必須是三個年度對象")
    for index, item in enumerate(reconciliation if isinstance(reconciliation, list) else []):
        path = f"tangibleEquityReconciliation[{index}]"
        exact_keys(item, RECONCILIATION_KEYS, path, optional={"otherTangibleEquityAdjustments"})
        item = as_dict(item)
        for key in set(item):
            check(finite(item.get(key)), f"{path}.{key}：必須是有限數字")
            check(key in labels, f"customFieldLabels 缺少調節橋字段 {key}")

    for key, value in labels.items():
        check(isinstance(key, str) and bool(key), "customFieldLabels：字段 key 必須非空")
        bilingual(value, f"customFieldLabels.{key}")
    for key, value in citations.items():
        check(isinstance(key, str) and bool(key), "citations：key 必須非空")
        bilingual(value, f"citations.{key}")
        check(key in labels, f"citation {key} 缺少 customFieldLabels")
    required_citations = {
        "statementConvention", "riskDetails", "marketPulseCompatibility",
        "residualIncomeConvention", "managementScoringConvention",
    }
    check(required_citations <= set(citations), f"citations：缺少 {sorted(required_citations - set(citations))}")

    for key in ("cashAndEquivalents", "termDepositsAndShortTermInvestments", "bankBorrowingsTotal",
                "leaseLiabilitiesTotal_IFRS16", "shareholdersEquity", "tangibleCommonEquity"):
        series = balance.get(key)
        check(isinstance(series, list) and len(series) == 3 and all(finite(value) for value in series),
              f"market-pulse balanceSheet.{key}：三年均須為有限數字")
    for key in ("revenueTotal", "operatingMarginPct"):
        series = income.get(key)
        check(isinstance(series, list) and len(series) == 3 and all(finite(value) for value in series),
              f"market-pulse incomeStatement.{key}：三年均須為有限數字")
    for key in ("netProfitIFRS", "operatingCashFlow_IFRS", "leaseLiabilitiesTotal_IFRS16"):
        label_text = source_text(labels.get(key))
        expected = "ASC 842" if key == "leaseLiabilitiesTotal_IFRS16" else "US GAAP"
        check(expected in label_text and bool(re.search(r"legacy|兼容|相容", label_text, re.I)),
              f"customFieldLabels.{key}：須明示 {expected} legacy 兼容語義")
    compatibility_text = field_source_text(field_sources, "balanceSheet", "termDepositsAndShortTermInvestments")
    check(bool(re.search(r"compatib|interface|mapping|兼容|相容|接口|映射", compatibility_text, re.I)),
          "termDeposits 來源須說明僅為接口兼容映射")
    check(bool(re.search(r"not.{0,40}net[- ]cash|不(?:代表|用於|用于|作).{0,20}(?:淨現金|净现金)|非.{0,10}(?:淨現金|净现金)",
                         compatibility_text, re.I)),
          "termDeposits 來源須明確不代表實體企業淨現金")
    lease_text = field_source_text(field_sources, "balanceSheet", "leaseLiabilitiesTotal_IFRS16")
    check("ASC 842" in lease_text and bool(re.search(r"compatib|legacy|兼容|相容|接口", lease_text, re.I)),
          "leaseLiabilitiesTotal_IFRS16 來源須說明 ASC 842 與 legacy 兼容口径")

    statement_citation = source_text(citations.get("statementConvention"))
    check("USD" in statement_citation and "US GAAP" in statement_citation
          and bool(re.search(r"million|百萬|百万", statement_citation, re.I))
          and bool(re.search(r"legacy|兼容|相容", statement_citation, re.I)),
          "statementConvention：須說明 USD million、US GAAP 與 legacy 鍵")
    risk_citation = source_text(citations.get("riskDetails"))
    check(all(bool(re.search(pattern, risk_citation, re.I)) for pattern in
              (r"P&C|property.{0,10}casualty|財產", r"Cat|catastrophe|巨災", r"PPD|prior.period|前期",
               r"reserve|unpaid losses|準備金|准备金|未決賠款|未决赔款", r"reinsur|再保")),
          "riskDetails：須覆蓋 P&C、Cat、PPD、準備金與再保")
    pulse_citation = source_text(citations.get("marketPulseCompatibility"))
    check("USD" in pulse_citation and "1.0" in pulse_citation
          and bool(re.search(r"net cash|淨現金|净现金", pulse_citation, re.I))
          and bool(re.search(r"not|不得|不代表|不作|不是", pulse_citation, re.I)),
          "marketPulseCompatibility：須說明 USD/USD=1.0 且短期投資不作淨現金")
    ri_citation = source_text(citations.get("residualIncomeConvention"))
    check("USD" in ri_citation and "TCE" in ri_citation
          and bool(re.search(r"P/TBV|P-TBV", ri_citation, re.I))
          and bool(re.search(r"year.end|年末|年末折現|年末折现", ri_citation, re.I))
          and bool(re.search(r"period.end|期末", ri_citation, re.I)),
          "residualIncomeConvention：須說明 USD、TCE/P-TBV、期末股數及年末折現")
    scoring_citation = source_text(citations.get("managementScoringConvention"))
    check(all(status in scoring_citation for status in (*SCORE_MAP, "ongoing", "pending"))
          and all(token in scoring_citation for token in ("100", "50"))
          and bool(re.search(r"exclud|not.{0,20}(?:numerator|denominator)|排除|不進|不进", scoring_citation, re.I)),
          "managementScoringConvention：須列完整狀態分與 ongoing/pending 排除規則")

    mix = history.get("revenueMix")
    check(isinstance(mix, list) and len(mix) == 6, "revenueMix：必須恰好六項且僅表示 FY2025")
    mix_values = []
    for index, item in enumerate(mix if isinstance(mix, list) else []):
        exact_keys(item, {"label", "value"}, f"revenueMix[{index}]")
        bilingual(as_dict(item).get("label"), f"revenueMix[{index}].label")
        value = as_dict(item).get("value")
        check(finite(value), f"revenueMix[{index}].value：必須為有限數字")
        mix_values.append(value)
    mix_title = source_text(history.get("revenueMixTitle"))
    uses_npw = bool(re.search(r"\bNPW\b|net premiums written", mix_title, re.I))
    uses_npe = bool(re.search(r"\bNPE\b|net premiums earned", mix_title, re.I))
    check(uses_npw != uses_npe, "revenueMixTitle：必須明確且唯一選定 NPW 或 NPE 口径")
    mix_total_key = "netPremiumsWrittenTotal" if uses_npw else "netPremiumsEarned"
    close(safe_sum(mix_values), at(income.get(mix_total_key), -1),
          f"FY2025 revenueMix 六項合計 = {mix_total_key}")

    # 3. FY2022 基線與可選官方平均分母。
    baselines = as_dict(data.get("calculationBaselines"))
    exact_keys(baselines, {"FY2022"}, "calculationBaselines", optional={"officialAverageEquity"})
    baseline = as_dict(baselines.get("FY2022"))
    baseline_required = {
        "ordinaryShareholdersEquity", "tangibleCommonEquity", "nonControllingInterestsEquity",
        "totalEquity", "source",
    }
    exact_keys(baseline, baseline_required, "calculationBaselines.FY2022",
               optional={"goodwill", "otherIntangiblesNet"})
    for key in baseline_required - {"source"}:
        check(finite(baseline.get(key)), f"FY2022 {key}：必須為有限數字")
    for key in ("goodwill", "otherIntangiblesNet"):
        if key in baseline:
            check(finite(baseline.get(key)) and baseline.get(key) >= 0,
                  f"FY2022 {key}：提供時必須為非負有限數")
    close(add(baseline.get("ordinaryShareholdersEquity"), baseline.get("nonControllingInterestsEquity")),
          baseline.get("totalEquity"), "FY2022 普通股權益 + NCI = 總權益")
    check_official_source(baseline.get("source"), "calculationBaselines.FY2022.source", "FY2022")

    official_average = as_dict(baselines.get("officialAverageEquity"))
    average_fields = {
        "ordinaryShareholdersEquity", "tangibleCommonEquity",
        "ordinaryShareholdersEquityExAoci", "tangibleCommonEquityExAoci",
    }
    if "officialAverageEquity" in baselines:
        exact_keys(official_average, {"source"}, "calculationBaselines.officialAverageEquity",
                   optional=average_fields)
        present_average_fields = average_fields & set(official_average)
        check(bool(present_average_fields), "officialAverageEquity：至少須提供一個官方平均分母")
        for key in present_average_fields:
            numeric_series(official_average.get(key), f"officialAverageEquity.{key}")
            series = official_average.get(key)
            check(isinstance(series, list) and len(series) == 3
                  and all(finite(value) and value > 0 for value in series),
                  f"officialAverageEquity.{key}：三年官方平均分母必須為正")
        check_official_source(official_average.get("source"), "calculationBaselines.officialAverageEquity.source")

    # 4. 每年 US GAAP、分部、資本返還與衍生 KPI 勾稽。
    for section, key in (
        (income, "lossesAndLossExpenses"), (income, "policyBenefitsLife"),
        (income, "policyAcquisitionCosts"), (income, "administrativeExpenses"),
        (income, "interestExpense"), (income, "totalBenefitsAndExpenses"),
        (cash, "netInvestmentPurchasesOutflow"), (cash, "dividendsPaid"),
        (cash, "shareBuybacks"),
    ):
        for index in range(3):
            value = at(section.get(key), index)
            check(finite(value) and value >= 0, f"{YEARS[index]} {key}：費用／現金流出須以非負絕對額保存")
    # Other (income) expense 可為抵減項；保留原表負號，不得以非負規則改寫官方勾稽。
    other_expense_source = field_source_text(field_sources, "incomeStatement", "otherExpensesAndAmortization")
    check(bool(re.search(r"Other \(income\) expense", other_expense_source, re.I)),
          "otherExpensesAndAmortization 來源須明示 Other (income) expense 組成")
    check(bool(re.search(r"contra|抵減|抵减", other_expense_source, re.I)),
          "otherExpensesAndAmortization 來源須明示負數抵減項口径")
    check(bool(re.search(r"original table|原表", other_expense_source, re.I)),
          "otherExpensesAndAmortization 來源須明示保留原表符號")
    for index in range(3):
        value = at(income.get("otherExpensesAndAmortization"), index)
        check(finite(value), f"{YEARS[index]} otherExpensesAndAmortization：抵減項須為有限數並保留原表符號")
    for index in range(3):
        value = at(balance.get("leaseLiabilitiesTotal_IFRS16"), index)
        check(finite(value) and value > 0, f"{YEARS[index]} ASC 842 租賃負債不得漏填為 0")
    debt_source_text = field_source_text(field_sources, "balanceSheet", "bankBorrowingsTotal")
    check(all(bool(re.search(pattern, debt_source_text, re.I)) for pattern in
              (r"short.term|短期", r"long.term|長期|长期", r"trust preferred|信託優先|信托优先")),
          "bankBorrowingsTotal 來源須列明短期債、長期債及 trust preferred securities 加總")
    check(bool(re.search(r"not.{0,40}lease|excluding.{0,20}lease|不含.{0,20}租賃|不重复|不重複",
                         debt_source_text, re.I)),
          "bankBorrowingsTotal 來源須明示不重複加入租賃負債")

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

        close(add(iv("netPremiumsEarned"), iv("netInvestmentIncome"), iv("netRealizedGainsLosses"),
                  iv("otherRevenueOrIncome")), iv("revenueTotal"), f"{year} 總收入組成")
        close(add(iv("lossesAndLossExpenses"), iv("policyBenefitsLife"), iv("policyAcquisitionCosts"),
                  iv("administrativeExpenses"), iv("interestExpense"), iv("otherExpensesAndAmortization")),
              iv("totalBenefitsAndExpenses"), f"{year} 總赔付及費用組成")
        close(subtract(iv("revenueTotal"), iv("totalBenefitsAndExpenses")), iv("profitBeforeTax"),
              f"{year} 稅前利潤")
        close(subtract(iv("profitBeforeTax"), iv("incomeTaxExpense")), iv("netProfitConsolidated"),
              f"{year} 合併淨利潤")
        close(subtract(iv("netProfitConsolidated"), iv("nonControllingInterestsProfit")), iv("netProfitIFRS"),
              f"{year} Chubb 歸屬淨利潤")
        close(percent(iv("profitBeforeTax"), iv("revenueTotal")), iv("operatingMarginPct"),
              f"{year} operatingMarginPct", 0.051)
        close(add(iv("netPremiumsWrittenPc"), iv("netPremiumsWrittenLife")), iv("netPremiumsWrittenTotal"),
              f"{year} NPW P&C + Life = 總 NPW")
        segment_total = safe_sum([at(segment_npw.get(segment), index) for segment in sorted(SEGMENT_KEYS)])
        close(segment_total, iv("netPremiumsWrittenTotal"), f"{year} 六分部 NPW 合計")
        close(add(bv("shareholdersEquity"), bv("nonControllingInterestsEquity")), bv("totalEquity"),
              f"{year} Chubb 權益 + NCI = 總權益")
        close(add(bv("totalLiabilities"), bv("totalEquity")), bv("totalAssets"), f"{year} 負債 + 權益 = 資產")
        close(bv("shareholdersEquity"), bv("ordinaryShareholdersEquity"),
              f"{year} shareholdersEquity = ordinaryShareholdersEquity", 0.0)
        close(add(cv("dividendsPaid"), cv("shareBuybacks")), cv("totalCapitalReturn"),
              f"{year} 股息 + 回購 = 總資本返還")
        close(percent(add(bv("goodwill"), bv("otherIntangiblesNet")), bv("shareholdersEquity")),
              kv("goodwillAndIntangiblesToEquityPct"), f"{year} 商譽無形資產佔權益", 0.051)
        close(percent(bv("bankBorrowingsTotal"), add(bv("bankBorrowingsTotal"), bv("shareholdersEquity"))),
              kv("debtToTotalCapitalPct"), f"{year} 債務佔總資本", 0.051)
        close(divide(bv("totalInvestments"), bv("shareholdersEquity")), kv("investmentsToEquityX"),
              f"{year} 投資／權益倍數", 0.0051)
        close(percent(bv("reinsuranceRecoverables"), bv("shareholdersEquity")),
              rv("reinsuranceRecoverablesToEquityPct"), f"{year} 再保應收／權益", 0.051)
        close(divide(iv("netProfitIFRS"), kv("dilutedSharesMillion")), kv("epsDilutedGaapUsd"),
              f"{year} GAAP 淨利潤／加權平均攤薄股數 = EPS", 0.051)
        close(divide(iv("coreOperatingIncome"), kv("dilutedSharesMillion")), kv("coreOperatingEpsUsd"),
              f"{year} Core Operating Income／同口径加權股數 = Core EPS", 0.051)
        close(add(kv("pcLossAndLaeRatioPct"), kv("pcExpenseRatioPct")), kv("pcCombinedRatioPct"),
              f"{year} P&C loss + expense = combined ratio", 0.199999)
        close(add(kv("pcCayExCatCombinedRatioPct"), kv("pcCatastropheLossPointsPct"),
                  kv("pcPriorPeriodDevelopmentPointsPct")), kv("pcCombinedRatioPct"),
              f"{year} CAY ex-Cat + Cat + PPD = combined ratio", 0.249999)
        for key in ("periodEndCommonSharesMillion", "dilutedSharesMillion"):
            check(finite(kv(key)) and kv(key) > 0, f"{year} {key}：股數必須為正")

        if index == 0:
            previous_common = baseline.get("ordinaryShareholdersEquity")
            previous_tce = baseline.get("tangibleCommonEquity")
        else:
            previous_common = at(balance.get("ordinaryShareholdersEquity"), index - 1)
            previous_tce = at(balance.get("tangibleCommonEquity"), index - 1)
        two_point_roe = percent(iv("netProfitIFRS"), average(previous_common, bv("ordinaryShareholdersEquity")))
        two_point_core_roe = percent(iv("coreOperatingIncome"), average(previous_common, bv("ordinaryShareholdersEquity")))
        two_point_core_rote = percent(iv("coreOperatingIncome"), average(previous_tce, bv("tangibleCommonEquity")))
        check(all(finite(value) for value in (two_point_roe, two_point_core_roe, two_point_core_rote)),
              f"{year} 兩點年末平均僅作有限性交叉核驗，不得覆蓋官方平均或 ex-AOCI 指標")
        if "ordinaryShareholdersEquity" in official_average:
            close(percent(iv("netProfitIFRS"), at(official_average.get("ordinaryShareholdersEquity"), index)),
                  kv("roeGaapPct"), f"{year} roeGaapPct 官方平均分母復算", 0.051)
        for numerator_key, kpi_key, base_key in (
            ("coreOperatingIncome", "coreOperatingRoePct", "ordinaryShareholdersEquity"),
            ("coreOperatingIncome", "coreOperatingRotePct", "tangibleCommonEquity"),
        ):
            ex_aoci_key = base_key + "ExAoci"
            if base_key in official_average:
                denominator = at(official_average.get(base_key), index)
            elif ex_aoci_key in official_average:
                denominator = at(official_average.get(ex_aoci_key), index)
            else:
                continue
            close(percent(iv(numerator_key), denominator), kv(kpi_key),
                  f"{year} {kpi_key} 官方平均分母復算", 0.051)

    close(shares, at(kpis.get("periodEndCommonSharesMillion"), -1),
          "snapshot shares = 最新 periodEndCommonSharesMillion", 0.0)

    # 5. 三年 TBV/AOCI 調節橋、期末股數與每股口径。
    reconciliation_bindings = {
        "shareholdersEquity": balance.get("shareholdersEquity"),
        "goodwill": balance.get("goodwill"), "otherIntangiblesNet": balance.get("otherIntangiblesNet"),
        "tangibleCommonEquity": balance.get("tangibleCommonEquity"), "aociBalance": balance.get("aociBalance"),
        "periodEndCommonSharesMillion": kpis.get("periodEndCommonSharesMillion"),
        "bvpsUsd": kpis.get("bvpsUsd"), "bvpsExAociUsd": kpis.get("bvpsExAociUsd"),
        "tbvpsUsd": kpis.get("tbvpsUsd"), "tbvpsExAociUsd": kpis.get("tbvpsExAociUsd"),
    }
    reconciliation_source = field_source_text(
        field_sources, "pcUnderwritingAndReserves", "tangibleEquityReconciliation"
    )
    nonstandard_ex_aoci = bool(re.search(
        r"ex-AOCI.{0,100}(?:additional|other).{0,40}adjust|"
        r"(?:additional|other).{0,40}adjust.{0,100}ex-AOCI|"
        r"ex-AOCI.{0,60}(?:其他|額外|额外).{0,20}(?:調整|调整)", reconciliation_source, re.I
    ))
    if nonstandard_ex_aoci:
        check(bool(re.search(r"official|官方", reconciliation_source, re.I)),
              "非標準 ex-AOCI 調節必須明示官方依據")
    for index, year in enumerate(YEARS):
        item = as_dict(at(reconciliation, index))
        for key, source_series in reconciliation_bindings.items():
            close(item.get(key), at(source_series, index), f"{year} 調節橋 {key} 綁定主表／KPI", 0.0)
        other_adjustment = item.get("otherTangibleEquityAdjustments", 0)
        close(add(item.get("shareholdersEquity"), multiply(-1, item.get("goodwill")),
                  multiply(-1, item.get("otherIntangiblesNet")), other_adjustment),
              item.get("tangibleCommonEquity"), f"{year} 官方 TCE 調節橋")
        if not nonstandard_ex_aoci:
            close(subtract(item.get("shareholdersEquity"), item.get("aociBalance")),
                  item.get("shareholdersEquityExAoci"), f"{year} 股東權益 ex-AOCI")
            close(subtract(item.get("tangibleCommonEquity"), item.get("aociBalance")),
                  item.get("tangibleCommonEquityExAoci"), f"{year} TCE ex-AOCI")
        period_shares = item.get("periodEndCommonSharesMillion")
        close(divide(item.get("shareholdersEquity"), period_shares), item.get("bvpsUsd"),
              f"{year} BVPS 調節", 0.149999)
        close(divide(item.get("tangibleCommonEquity"), period_shares), item.get("tbvpsUsd"),
              f"{year} TBVPS 調節", 0.149999)
        close(divide(item.get("shareholdersEquityExAoci"), period_shares), item.get("bvpsExAociUsd"),
              f"{year} BVPS ex-AOCI 調節", 0.149999)
        close(divide(item.get("tangibleCommonEquityExAoci"), period_shares), item.get("tbvpsExAociUsd"),
              f"{year} TBVPS ex-AOCI 調節", 0.149999)

    # 6. 六項排雷由正確 P&C 或 Chubb 權益底數獨立復算。
    forensic_items = data.get("forensicChecks")
    check(isinstance(forensic_items, list) and len(forensic_items) == 6,
          "forensicChecks：必須恰好六項")
    forensic_items = forensic_items if isinstance(forensic_items, list) else []
    forensics = {}
    for index, item in enumerate(forensic_items):
        path = f"forensicChecks[{index}]"
        exact_keys(item, FORENSIC_KEYS, path)
        if not isinstance(item, dict):
            continue
        check_id = item.get("id")
        check(isinstance(check_id, str) and bool(check_id), f"{path}.id：必須非空")
        if isinstance(check_id, str):
            check(check_id not in forensics, f"forensicChecks：ID {check_id} 不得重複")
            forensics[check_id] = item
        check(isinstance(item.get("formula"), str) and bool(item.get("formula", "").strip()),
              f"{path}.formula：必須是非空公式字符串")
        for key in ("name", "calculation", "cpaCommentary", "source"):
            bilingual(item.get(key), f"{path}.{key}")
        check_first_sentence(item.get("cpaCommentary"), f"{path}.cpaCommentary")
        numeric_series(item.get("valuesByYear"), f"{path}.valuesByYear")
        check(isinstance(item.get("metrics"), dict), f"{path}.metrics：必須是字段到三年數組的對象")
        for metric, series in as_dict(item.get("metrics")).items():
            numeric_series(series, f"{path}.metrics.{metric}")
            check(metric in labels, f"{path}.metrics.{metric}：缺少雙語標籤")
        narrative_source = source_text(item.get("source"))
        check(bool(re.search(r"https://[^\s；;]+", narrative_source, re.I))
              and bool(re.search(r"page|printed|table|item|note|頁|页|表|附註|附注", narrative_source, re.I)),
              f"{path}.source：排雷 metrics 須有官方 URL 與頁碼／表名定位")
    exact(set(forensics), set(FORENSIC_SPECS), "六項 forensic ID 集合")

    ppd_item = as_dict(forensics.get("pc_reserve_development_integrity"))
    ppd_text = source_text(ppd_item.get("calculation")) + " " + field_source_text(
        field_sources, "pcUnderwritingAndReserves", "preTaxPriorPeriodDevelopmentUsdMillion"
    )
    ppd_sign = ppd_points_sign(ppd_text)
    check(ppd_sign is not None,
          "PPD calculation／來源必須明確有利金額正負號與 combined ratio points 的映射")

    primary_metric_sources = {
        "pcCayExCatCombinedRatioPct": kpis.get("pcCayExCatCombinedRatioPct"),
        "pcCombinedRatioPct": kpis.get("pcCombinedRatioPct"),
        "pcCatastropheLossPointsPct": kpis.get("pcCatastropheLossPointsPct"),
        "pcPriorPeriodDevelopmentPointsPct": kpis.get("pcPriorPeriodDevelopmentPointsPct"),
        "preTaxCatastropheLossesUsdMillion": risk.get("preTaxCatastropheLossesUsdMillion"),
        "preTaxPriorPeriodDevelopmentUsdMillion": risk.get("preTaxPriorPeriodDevelopmentUsdMillion"),
        "goodwill": balance.get("goodwill"), "otherIntangiblesNet": balance.get("otherIntangiblesNet"),
        "shareholdersEquity": balance.get("shareholdersEquity"),
        "bankBorrowingsTotal": balance.get("bankBorrowingsTotal"), "aociBalance": balance.get("aociBalance"),
        "investmentsToEquityX": kpis.get("investmentsToEquityX"),
        "reinsuranceRecoverables": balance.get("reinsuranceRecoverables"),
    }
    pc_npe_series = []
    for check_id, spec in FORENSIC_SPECS.items():
        item = forensics.get(check_id)
        if item is None:
            continue
        exact(item.get("direction"), "lower", f"{check_id}.direction")
        exact(item.get("unit"), "pct", f"{check_id}.unit")
        thresholds = as_dict(item.get("thresholds"))
        exact_keys(thresholds, {"green", "yellow"}, f"{check_id}.thresholds")
        close(thresholds.get("green"), spec["green"], f"{check_id}.thresholds.green", 1e-12)
        close(thresholds.get("yellow"), spec["yellow"], f"{check_id}.thresholds.yellow", 1e-12)
        close(item.get("latestValue"), at(item.get("valuesByYear"), -1), f"{check_id}.latestValue", 0.0)
        expected_status = status_for(item.get("latestValue"), item.get("direction"), thresholds)
        check(expected_status is not None, f"{check_id}：無法判燈")
        exact(item.get("status"), expected_status, f"{check_id}.status")
        for value in item.get("valuesByYear") if isinstance(item.get("valuesByYear"), list) else []:
            check_precision(value, spec["digits"], f"{check_id}.valuesByYear")
        metrics = as_dict(item.get("metrics"))
        for metric in spec["metrics"]:
            check(metric in metrics, f"{check_id}.metrics：缺少必要底數 {metric}")
        if "pcNetPremiumsEarned" in metrics:
            pc_npe_series.append((check_id, metrics.get("pcNetPremiumsEarned")))
        for metric, source_series in primary_metric_sources.items():
            if metric in metrics:
                for index in range(3):
                    close(at(metrics.get(metric), index), at(source_series, index),
                          f"{YEARS[index]} {check_id}.metrics.{metric} 綁定官方原數", 0.0)
    for check_id, series in pc_npe_series[1:]:
        for index in range(3):
            close(at(series, index), at(pc_npe_series[0][1], index),
                  f"{YEARS[index]} {check_id} P&C NPE 與其他排雷一致", 0.0)

    for index, year in enumerate(YEARS):
        computed = {}
        combined_metrics = as_dict(as_dict(forensics.get("pc_combined_ratio_discipline")).get("metrics"))
        pc_npe = at(combined_metrics.get("pcNetPremiumsEarned"), index)
        combined_numerator = add(
            at(combined_metrics.get("pcLossesAndLossExpenses"), index),
            at(combined_metrics.get("pcPolicyAcquisitionCosts"), index),
            at(combined_metrics.get("pcAdministrativeExpenses"), index),
        )
        computed["pc_combined_ratio_discipline"] = percent(combined_numerator, pc_npe)
        close(computed["pc_combined_ratio_discipline"], at(kpis.get("pcCombinedRatioPct"), index),
              f"{year} P&C 專用底數復算 published combined ratio", 0.051)
        close(percent(at(combined_metrics.get("pcLossesAndLossExpenses"), index), pc_npe),
              at(kpis.get("pcLossAndLaeRatioPct"), index),
              f"{year} P&C losses & LAE／NPE = published loss ratio", 0.051)
        # FY2023 官方披露 25.9%，以整數百萬美元展示底數復算為 25.8124%；容差僅涵蓋此呈報差異。
        close(percent(add(at(combined_metrics.get("pcPolicyAcquisitionCosts"), index),
                          at(combined_metrics.get("pcAdministrativeExpenses"), index)), pc_npe),
              at(kpis.get("pcExpenseRatioPct"), index),
              f"{year} P&C acquisition + admin／NPE = published expense ratio", 0.101)

        computed["pc_cay_ex_cat_underwriting"] = at(kpis.get("pcCayExCatCombinedRatioPct"), index)

        cat_metrics = as_dict(as_dict(forensics.get("pc_catastrophe_loss_load")).get("metrics"))
        cat_numerator_key = (
            "catLossesForRatioBridge" if "catLossesForRatioBridge" in cat_metrics
            else "preTaxCatastropheLossesUsdMillion"
        )
        computed["pc_catastrophe_loss_load"] = percent(
            at(cat_metrics.get(cat_numerator_key), index),
            at(cat_metrics.get("pcNetPremiumsEarned"), index),
        )
        close(computed["pc_catastrophe_loss_load"], at(kpis.get("pcCatastropheLossPointsPct"), index),
              f"{year} Cat 金額／P&C NPE = published Cat points", 0.051)

        ppd_metrics = as_dict(ppd_item.get("metrics"))
        ppd_amount_ratio = percent(
            at(ppd_metrics.get("preTaxPriorPeriodDevelopmentUsdMillion"), index),
            at(ppd_metrics.get("pcNetPremiumsEarned"), index),
        )
        computed["pc_reserve_development_integrity"] = multiply(ppd_sign, ppd_amount_ratio)
        close(computed["pc_reserve_development_integrity"],
              at(kpis.get("pcPriorPeriodDevelopmentPointsPct"), index),
              f"{year} PPD 金額經官方符號映射 = published PPD points", 0.051)

        computed["pc_goodwill_intangible_overhang"] = percent(
            add(at(balance.get("goodwill"), index), at(balance.get("otherIntangiblesNet"), index)),
            at(balance.get("shareholdersEquity"), index),
        )
        debt = at(balance.get("bankBorrowingsTotal"), index)
        computed["pc_financial_leverage_and_aoci"] = percent(
            debt, add(debt, at(balance.get("shareholdersEquity"), index))
        )
        for check_id, expected in computed.items():
            item = forensics.get(check_id)
            if item is not None:
                close(at(item.get("valuesByYear"), index), expected,
                      f"{year} {check_id} 獨立復算", FORENSIC_SPECS[check_id]["tolerance"])

    # 7. RI 參數綁定、公司專用獨立復算及 rationale 數字。
    assumptions = as_dict(data.get("dcfAssumptionsBase"))
    exact_keys(assumptions, DCF_KEYS, "dcfAssumptionsBase")
    exact(assumptions.get("valuationModel"), "residual_income", "dcfAssumptionsBase.valuationModel")
    exact(assumptions.get("projectionYears"), 5, "dcfAssumptionsBase.projectionYears")
    check(isinstance(assumptions.get("projectionYears"), int)
          and not isinstance(assumptions.get("projectionYears"), bool),
          "CB projectionYears 必須寫整數 5，不接受 5.0 或 bool")
    for key in NUMERIC_ASSUMPTIONS:
        check(finite(assumptions.get(key)), f"dcfAssumptionsBase.{key}：必須為有限數字")
    close(assumptions.get("baseBookValue"), at(balance.get("tangibleCommonEquity"), -1),
          "RI baseBookValue = FY2025 期末含 AOCI TCE", 0.0)
    close(assumptions.get("baseRoePct"), at(kpis.get("coreOperatingRotePct"), -1),
          "RI baseRoePct = FY2025 官方 Core Operating ROTE", 0.0)
    check(finite(assumptions.get("costOfEquityPct")) and finite(assumptions.get("terminalGrowthPct"))
          and assumptions.get("costOfEquityPct") > assumptions.get("terminalGrowthPct"),
          "RI Ke 必須嚴格大於 terminal g")
    target = assumptions.get("roeTargetPct")
    growth = assumptions.get("terminalGrowthPct")
    payout = assumptions.get("payoutRatioPct")
    check(finite(target) and math.isclose(target / 0.2, round(target / 0.2), rel_tol=0.0, abs_tol=1e-9),
          "roeTargetPct 必須為 0.2 的整數倍")
    check(finite(growth) and math.isclose(growth / 0.1, round(growth / 0.1), rel_tol=0.0, abs_tol=1e-9),
          "terminalGrowthPct 必須為 0.1 的整數倍")
    check(isinstance(payout, int) and not isinstance(payout, bool) and 0 <= payout <= 90,
          "payoutRatioPct 必須為 0–90 的 JSON 整數")
    check(not (FCFF_FIELDS & set(assumptions)), "Residual Income 嚴禁混入 FCFF 參數")
    comparables = as_dict(assumptions.get("comparableMultiples"))
    exact_keys(comparables, {"peers", "targetPBRange", "targetPERange"}, "comparableMultiples")
    peers = comparables.get("peers")
    check(isinstance(peers, list) and bool(peers)
          and all(isinstance(peer, str) and bool(peer.strip()) for peer in peers),
          "comparableMultiples.peers：必須為非空字符串數組")
    for key in ("targetPBRange", "targetPERange"):
        bounds = comparables.get(key)
        check(isinstance(bounds, list) and len(bounds) == 2 and all(finite(value) for value in bounds),
              f"comparableMultiples.{key}：必須為兩個有限數字")
        if isinstance(bounds, list) and len(bounds) == 2 and all(finite(value) for value in bounds):
            check(bounds[0] <= bounds[1], f"comparableMultiples.{key}：下限不得高於上限")
    bilingual(assumptions.get("rationale"), "dcfAssumptionsBase.rationale")

    ri_result = None
    try:
        ri_result = recompute_company_residual_income(assumptions, shares, meta.get("fxRateRmbToHkd"))
        check(set(ri_result) == RI_OUTPUT_KEYS and "perShare" not in ri_result,
              "公司 RI 輸出形狀不得增加 perShare 別名")
        check(all(set(row) == RI_ROW_KEYS and "retainedEarnings" not in row
                  for row in ri_result["yearlyProjection"]),
              "公司 RI yearly row 不得增加 retainedEarnings")
        last_row = ri_result["yearlyProjection"][-1]
        independent_terminal = (
            (assumptions["roeTargetPct"] / 100 - assumptions["costOfEquityPct"] / 100)
            * last_row["closingBookValue"]
            / ((assumptions["costOfEquityPct"] - assumptions["terminalGrowthPct"]) / 100)
        )
        close(ri_result["terminalValue"], independent_terminal, "公司 RI 終值不乘 (1+g)", 1e-8)
        close(ri_result["pvTerminalValue"], independent_terminal * last_row["discountFactor"],
              "公司 RI 終值使用第 N 年折現因子", 1e-8)
        close(ri_result["enterpriseValue"], ri_result["equityValue"],
              "公司 RI enterpriseValue 僅為 equityValue 兼容別名", 0.0)
        check(ri_result["equityValue"] > 0 and ri_result["perShareHkd"] > 0 and ri_result["impliedPb"] > 0,
              "RI 基準情景股權價值、每股價值及 P/TBV 必須為正")
        if finite(reference_price) and reference_price > 0:
            check(0.05 < ri_result["perShareHkd"] / reference_price < 20,
                  "RI 每股美元值與參考股價不得出現數量級或幣種錯位")
    except (ValueError, OverflowError, KeyError, IndexError) as exc:
        check(False, f"Residual Income 公司資料復算失敗：{exc}")

    if ri_result is not None:
        implied_g = assumptions["roeTargetPct"] * (1 - assumptions["payoutRatioPct"] / 100)
        coordinated = math.isclose(assumptions["terminalGrowthPct"], implied_g, rel_tol=0.0, abs_tol=0.051)
        rationale = as_dict(assumptions.get("rationale"))
        explanation = all(bool(re.search(
            r"diverg|different|not.{0,30}clean.surplus|偏離|偏离|差異|差异|不採用|不采用",
            rationale.get(language, ""), re.I
        )) for language in ("zh", "en"))
        check(coordinated or explanation,
              "terminal g 須接近 target ROTE×(1-payout)，或中英文 rationale 明確解釋偏離 clean-surplus 穩態")
        for language in ("zh", "en"):
            text = rationale.get(language, "")
            check(has_number(text, ri_result["equityValue"], 1), f"rationale.{language} 缺少 equityValue")
            check(has_number(text, ri_result["equityValue"], 6), f"rationale.{language} 缺少六位小數 equityValue")
            check(has_number(text, ri_result["perShareHkd"], 2), f"rationale.{language} 缺少每股價值")
            check(has_number(text, ri_result["perShareHkd"], 6), f"rationale.{language} 缺少六位小數每股價值")
            check(has_number(text, ri_result["impliedPb"], 2), f"rationale.{language} 缺少 implied P/TBV")
            check(has_number(text, ri_result["impliedPb"], 6), f"rationale.{language} 缺少六位小數 implied P/TBV")
            check(has_number(text, reference_price, 2), f"rationale.{language} 缺少參考股價")
            if finite(reference_price) and reference_price > 0:
                difference = (ri_result["perShareHkd"] / reference_price - 1) * 100
                check(has_number(text, difference, 1, flexible=True),
                      f"rationale.{language} 缺少相對股價差")
                check(has_number(text, difference, 6, flexible=True),
                      f"rationale.{language} 缺少六位小數相對股價差")
            for key in NUMERIC_ASSUMPTIONS:
                check(has_number(text, assumptions.get(key), 1, flexible=True),
                      f"rationale.{language} 缺少或誤寫參數 {key}")
            check(has_number(text, shares, 1, flexible=True), f"rationale.{language} 缺少期末股數")
            check("FCFF" in text and bool(re.search(r"residual income|剩餘收益|剩余收益", text, re.I)),
                  f"rationale.{language} 須說明不採用 FCFF 而採用 Residual Income")
            check("TCE" in text and bool(re.search(r"P/TBV|P-TBV", text, re.I)),
                  f"rationale.{language} 須說明 TCE 與 P/TBV 口径")
            check(bool(re.search(r"goodwill|intangible|商譽|商誉|無形|无形", text, re.I)),
                  f"rationale.{language} 須說明商譽及無形資產調節")
            check(bool(re.search(r"GAAP ROTE", text, re.I))
                  and bool(re.search(r"Core Operating ROE", text, re.I)),
                  f"rationale.{language} 須披露 GAAP ROTE 與 Core Operating ROE")
            check(has_number(text, at(kpis.get("coreOperatingRoePct"), -1), 1, flexible=True),
                  f"rationale.{language} 缺少最新 Core Operating ROE 數值")
            check(bool(re.search(r"average|ex-AOCI|period.end|平均|期末", text, re.I))
                  and bool(re.search(r"different|difference|mismatch|splice|basis|bridge|拼接|差異|差异|不同", text, re.I)),
                  f"rationale.{language} 須解釋 Core ROTE 與期末含 AOCI TCE 的口径拼接")
        check("研究" in rationale.get("zh", "") and bool(re.search(r"情景|情境", rationale.get("zh", "")))
              and bool(re.search(r"非投資建議|不構成.{0,20}投資建議|不构成.{0,20}投资建议", rationale.get("zh", ""))),
              "rationale.zh 缺少研究情景及非投資建議聲明")
        check(bool(re.search(r"research", rationale.get("en", ""), re.I))
              and bool(re.search(r"scenario", rationale.get("en", ""), re.I))
              and bool(re.search(r"not.{0,100}investment advice", rationale.get("en", ""), re.I)),
              "rationale.en 缺少 research scenario 及 not investment advice 聲明")

    # 8. 管理層狀態法、商業卡片與證據清單。
    management = as_dict(data.get("managementCredibility"))
    exact_keys(management, {"overallScorePct", "verdict", "promises"}, "managementCredibility")
    bilingual(management.get("verdict"), "managementCredibility.verdict")
    promises = management.get("promises")
    check(isinstance(promises, list) and 10 <= len(promises) <= 14,
          "managementCredibility.promises：必須為 10–14 條")
    promises = promises if isinstance(promises, list) else []
    promise_ids = []
    scores = []
    excluded = 0
    allowed_statuses = set(SCORE_MAP) | {"ongoing", "pending"}
    for index, promise in enumerate(promises):
        path = f"managementCredibility.promises[{index}]"
        exact_keys(promise, PROMISE_KEYS, path)
        promise = as_dict(promise)
        promise_id = promise.get("id")
        check(isinstance(promise_id, str) and bool(promise_id.strip()), f"{path}.id：必須非空")
        if isinstance(promise_id, str):
            promise_ids.append(promise_id)
        status = promise.get("status")
        check(status in allowed_statuses, f"{path}.status：不支持 {status!r}")
        if status in SCORE_MAP:
            scores.append(SCORE_MAP[status])
        elif status in ("ongoing", "pending"):
            excluded += 1
        for key in (
            "dateOrReportMade", "executive", "category", "promiseStatement", "targetPeriod",
            "targetMetric", "actualResult", "sourcePromise", "sourceActual",
            "verificationNote", "scoringMethod",
        ):
            bilingual(promise.get(key), f"{path}.{key}")
        exact(promise.get("evidenceTier"), "T1", f"{path}.evidenceTier")
        check(promise.get("achievementRatioPct") is None,
              f"{path}.achievementRatioPct：狀態法下必須為 null")
        promise_source = source_text(promise.get("sourcePromise"))
        actual_source = source_text(promise.get("sourceActual"))
        check(bool(re.search(r"https://[^\s；;]+", promise_source, re.I))
              and bool(re.search(r"https://[^\s；;]+", actual_source, re.I)),
              f"{path}：sourcePromise 與 sourceActual 必須分別提供官方 URL")
    exact(len(promise_ids), len(set(promise_ids)), "管理層承諾 ID 唯一性")
    expected_score = round(sum(scores) / len(scores), 1) if scores else None
    if scores:
        close(management.get("overallScorePct"), expected_score, "管理層已到期承諾狀態法平均分", 1e-9)
        check_precision(management.get("overallScorePct"), 1, "managementCredibility.overallScorePct")
    else:
        check(management.get("overallScorePct") is None, "無已到期承諾時 overallScorePct 必須為 null")
    verdict = as_dict(management.get("verdict"))
    for language in ("zh", "en"):
        text = verdict.get(language, "")
        check(has_number(text, len(scores), 0) and has_number(text, excluded, 0),
              f"verdict.{language}：須與計分項及 ongoing/pending 排除項筆數一致")
        check(bool(re.search(r"ongoing|pending|進行|进行|待核|未到期", text, re.I))
              and bool(re.search(r"exclud|unscored|不進|不进|排除|不計分|不计分", text, re.I)),
              f"verdict.{language}：須說明 ongoing/pending 不進分子或分母")
        check(bool(re.search(r"not.{0,30}(?:endorsement|guarantee)|不構成|不构成|並非|并非|不是", text, re.I)),
              f"verdict.{language}：須說明評分不構成無風險背書")

    behavioral = data.get("behavioralMoat")
    check(isinstance(behavioral, list) and len(behavioral) == 3, "behavioralMoat：必須恰好三項")
    for index, card in enumerate(behavioral if isinstance(behavioral, list) else []):
        path = f"behavioralMoat[{index}]"
        exact_keys(card, {"title", "psychologyLogic", "financialImpact", "source"}, path)
        for key in ("title", "psychologyLogic", "financialImpact", "source"):
            bilingual(as_dict(card).get(key), f"{path}.{key}")
        check_first_sentence(as_dict(card).get("psychologyLogic"), f"{path}.psychologyLogic")

    evidence = data.get("evidenceSources")
    check(isinstance(evidence, list) and len(evidence) >= 7,
          "evidenceSources：至少覆蓋三份 10-K、兩份 Q4 材料、2026 承諾材料與市場快照")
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
        check(isinstance(url, str) and url.startswith("https://"), f"{path}.url：必須使用 HTTPS")
        if isinstance(url, str):
            check(not re.search(r"(?:utm_|fbclid|gclid|originReferrer|referrer)", url, re.I),
                  f"{path}.url：禁止追蹤參數")
            urls.append(url)
        evidence_texts.append(source_text(source.get("title")) + " " + source_text(source.get("scope")) + " " + str(url))
    exact(len(urls), len(set(urls)), "evidenceSources URL 唯一性")
    for year in ("2023", "2024", "2025"):
        check(any(year in text and re.search(r"10-K", text, re.I) for text in evidence_texts),
              f"evidenceSources：缺少 FY{year} Form 10-K")
    for year in ("2024", "2025"):
        check(any(year in text and re.search(r"Q4|fourth.quarter|第四季度|第四季", text, re.I)
                  and re.search(r"earnings|financial supplement|業績|业绩", text, re.I)
                  for text in evidence_texts),
              f"evidenceSources：缺少 Q4 FY{year} 業績公告／Financial Supplement")
    ongoing_2026 = any(
        "2026" in text and bool(re.search(r"ongoing|commitment|promise|承諾|承诺", text, re.I))
        and bool(re.search(r"only|僅|仅|只", text, re.I))
        and "FY2023" in text and "FY2025" in text
        and bool(re.search(r"not.{0,40}(?:mix|annual|array)|不.{0,20}(?:混入|年度數組|年度数组)", text, re.I))
        for text in evidence_texts
    )
    check(ongoing_2026,
          "evidenceSources：2026 材料須明示僅核驗 ongoing 承諾，不混入 FY2023–FY2025 年度數組")
    market_texts = [text for text in evidence_texts if re.search(
        r"market|share price|stock price|quote|close|市場|市场|股價|股价|報價|报价|收市|收盤|收盘", text, re.I
    )]
    check(bool(market_texts), "evidenceSources：缺少市場快照來源")
    check(any(re.search(r"\b20\d{2}-\d{2}-\d{2}\b", text)
              and re.search(r"regular.session|unadjusted|常規時段|常规时段|未調整|未调整", text, re.I)
              and "USD" in text for text in market_texts),
          "市場快照來源須含具體日期、常規時段未調整 USD 收市價口径")

    status_counts = {
        status: sum(as_dict(item).get("status") == status for item in forensic_items)
        for status in ("green", "yellow", "red")
    }
    return {
        "statusCounts": status_counts, "managementScore": management.get("overallScorePct"),
        "maturedPromises": len(scores), "excludedPromises": excluded,
        "promiseCount": len(promises), "ri": ri_result, "referencePrice": reference_price,
    }


def print_errors():
    print(f"結果：FAILED——發現 {len(errors)} 項問題")
    for index, error in enumerate(errors, 1):
        print(f"{index:03d}. {error}")


def main():
    print("《CB.US P&C 保險、雙語 Schema、六項排雷與 Residual Income 體檢報告》")
    formula_result = run_formula_tests()
    formula_failures = len(formula_result.failures) + len(formula_result.errors)
    print(f"合成公式 unittest：{formula_result.testsRun} 項，{formula_failures} 項失敗")

    if not DATA_PATH.is_file():
        print(f"公司資料：SKIP——正式 JSON 尚未生成：{DATA_PATH}")
        if errors:
            print_errors()
            raise SystemExit(1)
        print(f"結果：PASS（僅合成測試）——{formula_result.testsRun} 項公式測試通過；未執行公司全量驗證。")
        return

    try:
        raw = DATA_PATH.read_text(encoding="utf-8")
        data = json.loads(raw, parse_constant=reject_constant)
    except (OSError, ValueError) as exc:
        errors.append(f"無法讀取或解析資料文件 {DATA_PATH}：{exc}")
        print_errors()
        raise SystemExit(1)
    if not isinstance(data, dict):
        errors.append("JSON 頂層必須是對象")
        print_errors()
        raise SystemExit(1)

    result = validate_company(data, raw)
    meta = as_dict(data.get("meta"))
    name = as_dict(meta.get("name")).get("zh", "CB.US")
    print(f"公司：{name}（{meta.get('ticker', 'CB.US')}）")
    print("期間：FY2023、FY2024、FY2025")
    print(f"獨立勾稽與 Schema 斷言數：{checks}")
    print(f"雙語對象數：{bilingual_objects}")
    print(f"年度數值數組數：{numeric_arrays}")
    print(f"六項排雷燈號：{result['statusCounts']}")
    print(f"管理層承諾：{result['promiseCount']} 條；已到期計分 {result['maturedPromises']} 條；"
          f"ongoing/pending 排除 {result['excludedPromises']} 條；得分 {result['managementScore']}")
    ri_result = result["ri"]
    if ri_result is not None:
        print(f"RI：股權價值 {ri_result['equityValue']:,.1f} 百萬美元；"
              f"每股 US${ri_result['perShareHkd']:.2f}；P/TBV {ri_result['impliedPb']:.2f}x")
        reference_price = result["referencePrice"]
        if finite(reference_price) and reference_price > 0:
            difference = (ri_result["perShareHkd"] / reference_price - 1) * 100
            print(f"參考股價：US${reference_price:.2f}；相對股價差 {difference:+.1f}%")

    if errors:
        print_errors()
        raise SystemExit(1)
    print(f"結果：PASS——全部 {checks} 項公司資料斷言及 {formula_result.testsRun} 項公式測試通過。")


if __name__ == "__main__":
    main()
