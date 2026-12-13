"""Build HSBC's bilingual FY2023-FY2025 banking research data pack from official inputs."""
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "companies" / "0005.HK.json"
YEARS = ["FY2023", "FY2024", "FY2025"]
AR2025 = "https://www.hsbc.com/-/files/hsbc/investors/hsbc-results/2025/annual/pdfs/hsbc-holdings-plc/260225-annual-report-and-accounts-2025.pdf"
AR2024 = "https://www.hsbc.com/-/files/hsbc/investors/hsbc-results/2024/annual/pdfs/hsbc-holdings-plc/250219-annual-report-and-accounts-2024.pdf"
AR2023 = "https://www.hsbc.com/-/files/hsbc/investors/hsbc-results/2023/annual/pdfs/hsbc-holdings-plc/240226-annual-report-and-accounts-2023.pdf"
RESULTS2025 = "https://www.hsbc.com/news-and-views/news/media-releases/2026/hsbc-holdings-plc-annual-results-2025"


def B(zh, en):
    return {"zh": zh, "en": en}


def r1(value):
    return round(value + 0.0, 1)


def r2(value):
    return round(value + 0.0, 2)


def pct(numerator, denominator):
    return numerator / denominator * 100


def annual(zh, en):
    return [B(zh.format(year=year), en.format(year=year)) for year in YEARS]


def status_for(value, direction, thresholds):
    if direction == "higher":
        return "green" if value >= thresholds["green"] else "yellow" if value >= thresholds["yellow"] else "red"
    return "green" if value <= thresholds["green"] else "yellow" if value <= thresholds["yellow"] else "red"


income = {
    "revenueTotal": [66058.0, 65854.0, 68274.0],
    "netInterestIncome": [35796.0, 32733.0, 34794.0],
    "feeAndCommissionIncome": [11845.0, 12301.0, 13343.0],
    "operatingExpensesTotal": [32070.0, 33043.0, 36428.0],
    "creditImpairmentLosses": [3447.0, 3414.0, 3850.0],
    "profitBeforeTax": [30348.0, 32309.0, 29907.0],
    "netProfitIFRS": [24559.0, 24999.0, 23131.0],
    "attributableOrdinaryProfit": [22432.0, 22917.0, 21102.0],
    "netInterestMarginPct": [1.66, 1.56, 1.59],
}
income["nonInterestIncome"] = [revenue - nii for revenue, nii in zip(income["revenueTotal"], income["netInterestIncome"])]
income["preProvisionOperatingProfit"] = [revenue - opex for revenue, opex in zip(income["revenueTotal"], income["operatingExpensesTotal"])]
income["operatingMarginPct"] = [r1(pct(pbt, revenue)) for pbt, revenue in zip(income["profitBeforeTax"], income["revenueTotal"])]
income["costToIncomeRatioPct"] = [r1(pct(opex, revenue)) for opex, revenue in zip(income["operatingExpensesTotal"], income["revenueTotal"])]

balance = {
    "cashAndEquivalents": [285868.0, 267674.0, 242859.0],
    "interbankAssets": [112902.0, 102039.0, 108462.0],
    "investmentSecuritiesTotal": [442763.0, 493166.0, 567211.0],
    "termDepositsAndShortTermInvestments": [442763.0, 493166.0, 567211.0],
    "loansAndAdvancesGross": [949609.0, 940373.0, 999091.0],
    "loanLossAllowance": [11074.0, 9715.0, 10692.0],
    "loansAndAdvancesNet": [938535.0, 930658.0, 988399.0],
    "totalAssets": [3038677.0, 3017048.0, 3233034.0],
    "customerDeposits": [1611647.0, 1654955.0, 1786828.0],
    "debtSecuritiesInIssue": [93917.0, 105785.0, 99675.0],
    "subordinatedLiabilities": [24954.0, 25958.0, 28406.0],
    "leaseLiabilitiesTotal_IFRS16": [2813.0, 2459.0, 3320.0],
    "totalLiabilities": [2846067.0, 2824775.0, 3027368.0],
    "ordinaryShareholdersEquity": [167610.0, 165903.0, 177509.0],
    "tangibleCommonEquity": [155710.0, 154295.0, 165153.0],
    "totalEquity": [192610.0, 192273.0, 205666.0],
    "riskWeightedAssets": [854114.0, 838254.0, 888647.0],
}
balance["bankBorrowingsTotal"] = [debt + subordinated for debt, subordinated in zip(balance["debtSecuritiesInIssue"], balance["subordinatedLiabilities"])]

cash = {
    "operatingCashFlow_IFRS": [39111.0, 65305.0, 29766.0],
    "dividendsPaid": [10492.0, 15348.0, 11581.0],
    "shareBuybacks": [5812.0, 11348.0, 9091.0],
}

baseline = {
    "loansAndAdvancesGross": 935008.0,
    "ordinaryShareholdersEquity": 158087.0,
    "tangibleCommonEquity": 146927.0,
    "source": B(
        "FY2022 客户贷款总额：HSBC FY2023 年报 p.150，IFRS 9 减值金融工具摘要；FY2022 普通股及有形普通股权益：HSBC FY2025 年报 p.72 五年财务摘要（IFRS 17 重列口径）。仅用于 FY2023 平均余额复算。",
        "FY2022 gross customer loans: HSBC FY2023 Annual Report, p.150, summary of financial instruments subject to IFRS 9 impairment; FY2022 ordinary and tangible ordinary equity: HSBC FY2025 Annual Report, p.72, five-year selected financial information (IFRS 17 recast basis). Used only for FY2023 average-balance calculations.",
    ),
}
previous_loans = [baseline["loansAndAdvancesGross"]] + balance["loansAndAdvancesGross"][:-1]
previous_equity = [baseline["ordinaryShareholdersEquity"]] + balance["ordinaryShareholdersEquity"][:-1]
average_loans = [(opening + closing) / 2 for opening, closing in zip(previous_loans, balance["loansAndAdvancesGross"])]
credit_cost = [ecl / avg * 10000 for ecl, avg in zip(income["creditImpairmentLosses"], average_loans)]
non_interest_share = [pct(non_nii, revenue) for non_nii, revenue in zip(income["nonInterestIncome"], income["revenueTotal"])]
fee_share = [pct(fees, revenue) for fees, revenue in zip(income["feeAndCommissionIncome"], income["revenueTotal"])]
roe = [pct(profit, (opening + closing) / 2) for profit, opening, closing in zip(income["attributableOrdinaryProfit"], previous_equity, balance["ordinaryShareholdersEquity"])]
ldr = [pct(loans, deposits) for loans, deposits in zip(balance["loansAndAdvancesNet"], balance["customerDeposits"])]

# bankingRiskDetails、KPI、排雷、承诺与估值在官方风险及公告数据核验后写入。

field_sources = {"incomeStatement": {}, "balanceSheet": {}, "cashFlow": {}, "operationalKPIs": {}}
is_source = annual(
    "{year}：HSBC FY2025 年报 p.262，Consolidated income statement（三年比较列），金额为百万美元；费用及 ECL 以正数存储。",
    "{year}: HSBC FY2025 Annual Report, p.262, Consolidated income statement (three-year comparative columns); USD million, with expenses and ECL stored as positive amounts.",
)
nim_source = annual(
    "{year}：HSBC FY2025 年报 p.69，Income statement commentary—Net interest income；NIM 为 reported 口径。",
    "{year}: HSBC FY2025 Annual Report, p.69, Income statement commentary - Net interest income; NIM is on the reported basis.",
)
computed_is_source = annual(
    "{year}：由 HSBC FY2025 年报 p.262 的官方报表原数复算；推导字段不冒充公司单列 KPI。",
    "{year}: Recomputed from reported amounts in HSBC FY2025 Annual Report, p.262; derived fields are not represented as separately reported company KPIs.",
)
for key in income:
    if key == "netInterestMarginPct":
        field_sources["incomeStatement"][key] = nim_source
    elif key in {"nonInterestIncome", "preProvisionOperatingProfit", "operatingMarginPct", "costToIncomeRatioPct"}:
        field_sources["incomeStatement"][key] = computed_is_source
    else:
        field_sources["incomeStatement"][key] = is_source

bs_2025 = annual(
    "{year}：FY2023 比较数见 HSBC FY2024 年报 p.343；FY2024–FY2025 见 HSBC FY2025 年报 p.264，Consolidated balance sheet。",
    "{year}: FY2023 comparative from HSBC FY2024 Annual Report, p.343; FY2024-FY2025 from HSBC FY2025 Annual Report, p.264, Consolidated balance sheet.",
)
gross_loan_source = annual(
    "{year}：FY2023 见 HSBC FY2024 年报 p.142；FY2024–FY2025 见 HSBC FY2025 年报 p.112，信用风险摘要；总额、ECL 准备与净额按资产负债表口径勾稽。",
    "{year}: FY2023 from HSBC FY2024 Annual Report, p.142; FY2024-FY2025 from HSBC FY2025 Annual Report, p.112, credit risk summary; gross carrying amount, ECL allowance and net carrying amount reconcile to the balance-sheet basis.",
)
nav_source = annual(
    "{year}：HSBC FY2025 年报 p.94，NAV 与 TNAV reconciliation；普通股及有形普通股权益为期末口径。",
    "{year}: HSBC FY2025 Annual Report, p.94, NAV and TNAV reconciliation; ordinary and tangible ordinary equity are period-end amounts.",
)
rwa_source = annual(
    "{year}：HSBC FY2025 年报 p.72，Five-year selected financial information；风险加权资产为期末监管口径。",
    "{year}: HSBC FY2025 Annual Report, p.72, Five-year selected financial information; risk-weighted assets are period-end regulatory amounts.",
)
lease_source = annual(
    "{year}：FY2023 见 HSBC FY2024 年报 p.414；FY2024–FY2025 见 HSBC FY2025 年报 p.332，Note 27—Lease liabilities。",
    "{year}: FY2023 from HSBC FY2024 Annual Report, p.414; FY2024-FY2025 from HSBC FY2025 Annual Report, p.332, Note 27 - Lease liabilities.",
)
computed_bs_source = annual(
    "{year}：由相应财年合并资产负债表 p.343/p.264 的 Debt securities in issue 与 Subordinated liabilities 原数加总；不含交易及指定公允价值类别。",
    "{year}: Sum of Debt securities in issue and Subordinated liabilities from the applicable consolidated balance sheet, p.343/p.264; excludes trading and designated fair-value categories.",
)
for key in balance:
    if key in {"loansAndAdvancesGross", "loanLossAllowance"}:
        field_sources["balanceSheet"][key] = gross_loan_source
    elif key in {"ordinaryShareholdersEquity", "tangibleCommonEquity"}:
        field_sources["balanceSheet"][key] = nav_source
    elif key == "riskWeightedAssets":
        field_sources["balanceSheet"][key] = rwa_source
    elif key == "leaseLiabilitiesTotal_IFRS16":
        field_sources["balanceSheet"][key] = lease_source
    elif key == "bankBorrowingsTotal":
        field_sources["balanceSheet"][key] = computed_bs_source
    else:
        field_sources["balanceSheet"][key] = bs_2025

cf_source = annual(
    "{year}：HSBC FY2025 年报 p.268，Consolidated statement of cash flows；经营现金流为净流入，普通股回购支出按正数绝对值存储。",
    "{year}: HSBC FY2025 Annual Report, p.268, Consolidated statement of cash flows; operating cash flow is a net inflow and ordinary-share repurchases are stored as positive absolute outflows.",
)
dividend_source = annual(
    "{year}：HSBC FY2025 年报 p.302，Note 8—Dividends，Dividends paid on ordinary shares；不含 AT1 票息及非控股股东股息。",
    "{year}: HSBC FY2025 Annual Report, p.302, Note 8 - Dividends, Dividends paid on ordinary shares; excludes AT1 coupons and non-controlling-interest dividends.",
)
for key in cash:
    field_sources["cashFlow"][key] = dividend_source if key == "dividendsPaid" else cf_source

kpis = {
    "netInterestMarginPct": income["netInterestMarginPct"],
    "nonInterestIncomeSharePct": [r1(value) for value in non_interest_share],
    "feeIncomeSharePct": [r1(value) for value in fee_share],
    "costToIncomeRatioPct": income["costToIncomeRatioPct"],
    "creditCostBps": [r1(value) for value in credit_cost],
    "loanToDepositRatioPct": [r1(value) for value in ldr],
    "rotePct": [14.6, 14.6, 13.3],
    "roteExcludingNotableItemsPct": [16.0, 15.6, 17.2],
    "roePct": [13.6, 13.6, 12.3],
    "tbvps": [8.19, 8.61, 9.64],
    "bvps": [8.82, 9.26, 10.36],
    "dps": [0.61, 0.87, 0.75],
    "payoutRatioPct": [50.0, 50.0, 50.0],
    "dilutedSharesMillion": [19600.0, 18485.0, 17547.0],
}

kpi_apm_source = annual(
    "{year}：HSBC FY2025 年报 p.93，Alternative performance measures reconciliation；RoTE 主序列为 reported，另列 RoTE excluding notable items。2025 年起剔除重大项目的口径已重列比较数，不与 FY2024 年报旧口径混用。",
    "{year}: HSBC FY2025 Annual Report, p.93, Alternative performance measures reconciliation; the primary RoTE series is reported, with RoTE excluding notable items shown separately. The 2025 basis recasts comparatives and is not mixed with the FY2024 report's former basis.",
)
nav_per_share_source = annual(
    "{year}：HSBC FY2025 年报 p.94，NAV/TNAV per ordinary share；使用期末普通股股数，不使用 EPS 的加权平均摊薄股数。",
    "{year}: HSBC FY2025 Annual Report, p.94, NAV/TNAV per ordinary share; uses period-end ordinary shares rather than weighted-average diluted EPS shares.",
)
dps_source = annual(
    "{year}：HSBC FY2025 年报 pp.13、96，ordinary dividends in respect of the period 与派息率；FY2024 DPS 0.87 含 0.21 加拿大出售特别股息，50% 派息率剔除特别股息并采用 target-basis EPS。",
    "{year}: HSBC FY2025 Annual Report, pp.13,96, ordinary dividends in respect of the period and payout ratio; FY2024 DPS of 0.87 includes the USD 0.21 Canada special dividend, while the 50% payout ratio excludes the special dividend and uses target-basis EPS.",
)
shares_source = annual(
    "{year}：HSBC FY2025 年报 p.303，Note 9—Earnings per share；加权平均摊薄股数由官方原数换算为百万股，仅用于 EPS 分析。",
    "{year}: HSBC FY2025 Annual Report, p.303, Note 9 - Earnings per share; weighted-average diluted shares are converted to millions and used only for EPS analysis.",
)
for key in kpis:
    if key == "netInterestMarginPct":
        field_sources["operationalKPIs"][key] = nim_source
    elif key in {"rotePct", "roteExcludingNotableItemsPct"}:
        field_sources["operationalKPIs"][key] = kpi_apm_source
    elif key in {"tbvps", "bvps"}:
        field_sources["operationalKPIs"][key] = nav_per_share_source
    elif key in {"dps", "payoutRatioPct"}:
        field_sources["operationalKPIs"][key] = dps_source
    elif key == "dilutedSharesMillion":
        field_sources["operationalKPIs"][key] = shares_source
    elif key in {"nonInterestIncomeSharePct", "feeIncomeSharePct", "costToIncomeRatioPct"}:
        field_sources["operationalKPIs"][key] = computed_is_source
    elif key == "creditCostBps":
        field_sources["operationalKPIs"][key] = annual(
            "{year}：ECL 见 FY2025 年报 p.262；平均客户贷款按 FY2022–FY2025 年末总额两点平均复算，贷款总额见 FY2024 年报 p.142、FY2025 年报 p.112 与 FY2023 年报 p.150。不同于公司另披露的全口径日均/年度平均贷款余额。",
            "{year}: ECL from FY2025 Annual Report, p.262; average customer loans recomputed as the two-point average of FY2022-FY2025 year-end gross balances from FY2024 p.142, FY2025 p.112 and FY2023 p.150. This differs from the company's separately disclosed all-period average-loan basis.",
        )
    elif key == "loanToDepositRatioPct":
        field_sources["operationalKPIs"][key] = annual(
            "{year}：客户贷款净额与客户存款见 FY2024 年报 p.343 及 FY2025 年报 p.264；LDR 为净贷款/客户存款复算值。",
            "{year}: Net customer loans and customer accounts from FY2024 Annual Report, p.343 and FY2025 Annual Report, p.264; LDR is recomputed as net loans divided by customer accounts.",
        )
    elif key == "roePct":
        field_sources["operationalKPIs"][key] = annual(
            "{year}：HSBC FY2025 年报 p.93，return on average ordinary shareholders' equity；采用公司平均权益口径。两点年末平均仅作交叉核验，不覆盖官方 RoE。",
            "{year}: HSBC FY2025 Annual Report, p.93, return on average ordinary shareholders' equity; uses the company's average-equity basis. A two-point year-end average is only a cross-check and does not replace reported RoE.",
        )

custom_labels = {
    "debtSecuritiesInIssue": B("已发行债务证券（资产负债表口径）", "Debt securities in issue (balance-sheet basis)"),
    "subordinatedLiabilities": B("后偿负债（资产负债表口径）", "Subordinated liabilities (balance-sheet basis)"),
    "roteExcludingNotableItemsPct": B("剔除重大项目的有形股本回报率", "RoTE excluding notable items"),
    "stage3LoansGross": B("Stage 3 客户贷款总额", "Stage 3 gross customer loans"),
    "stage3LoanLossAllowance": B("Stage 3 客户贷款减值准备", "Stage 3 customer-loan ECL allowance"),
    "cet1Capital": B("核心一级资本 (CET1 Capital)", "Common equity tier 1 capital"),
    "averageInterestEarningAssets": B("平均生息资产", "Average interest-earning assets"),
    "averageGrossCustomerLoans": B("平均客户贷款总额（两点平均）", "Average gross customer loans (two-point average)"),
    "liquidityCoverageRatioPct": B("流动性覆盖率 (LCR)", "Liquidity coverage ratio (LCR)"),
    "bankingNii": B("银行账簿净利息收入 (Banking NII)", "Banking net interest income"),
    "wealthRevenue": B("财富管理收入", "Wealth revenue"),
}

statement_order = {
    "incomeStatement": [
        "revenueTotal", "netInterestIncome", "nonInterestIncome", "feeAndCommissionIncome",
        "operatingExpensesTotal", "preProvisionOperatingProfit", "creditImpairmentLosses",
        "profitBeforeTax", "operatingMarginPct", "netProfitIFRS", "attributableOrdinaryProfit",
        "netInterestMarginPct", "costToIncomeRatioPct",
    ],
    "balanceSheet": [
        "cashAndEquivalents", "interbankAssets", "investmentSecuritiesTotal", "loansAndAdvancesGross",
        "loanLossAllowance", "loansAndAdvancesNet", "totalAssets", "customerDeposits",
        "debtSecuritiesInIssue", "subordinatedLiabilities", "bankBorrowingsTotal",
        "leaseLiabilitiesTotal_IFRS16", "totalLiabilities", "ordinaryShareholdersEquity",
        "tangibleCommonEquity", "totalEquity", "riskWeightedAssets", "termDepositsAndShortTermInvestments",
    ],
    "cashFlow": ["operatingCashFlow_IFRS", "dividendsPaid", "shareBuybacks"],
    "operationalKPIs": [
        "netInterestMarginPct", "nonInterestIncomeSharePct", "feeIncomeSharePct", "costToIncomeRatioPct",
        "nplRatioPct", "provisionCoverageRatioPct", "creditCostBps", "cet1RatioPct",
        "loanToDepositRatioPct", "rotePct", "roteExcludingNotableItemsPct", "roePct",
        "tbvps", "bvps", "dps", "payoutRatioPct", "dilutedSharesMillion",
    ],
}


def forensic_check(check_id, name, formula, direction, unit, values, thresholds, metrics, calculation, commentary, source, digits=1):
    rounded_values = [r2(value) if digits == 2 else r1(value) for value in values]
    return {
        "id": check_id,
        "name": name,
        "formula": formula,
        "direction": direction,
        "unit": unit,
        "valuesByYear": rounded_values,
        "latestValue": rounded_values[-1],
        "thresholds": thresholds,
        "status": status_for(rounded_values[-1], direction, thresholds),
        "metrics": metrics,
        "calculation": calculation,
        "cpaCommentary": commentary,
        "source": source,
    }


def promise(pid, date, executive_zh, executive_en, category_zh, category_en, statement_zh, statement_en, period_zh, period_en, target_zh, target_en, actual_zh, actual_en, status, source_promise_zh, source_promise_en, source_actual_zh, source_actual_en, note_zh, note_en, scoring_zh, scoring_en, date_en=None):
    return {
        "id": pid,
        "dateOrReportMade": B(date, date_en or date),
        "executive": B(executive_zh, executive_en),
        "category": B(category_zh, category_en),
        "promiseStatement": B(statement_zh, statement_en),
        "targetPeriod": B(period_zh, period_en),
        "targetMetric": B(target_zh, target_en),
        "actualResult": B(actual_zh, actual_en),
        "achievementRatioPct": None,
        "status": status,
        "sourcePromise": B(source_promise_zh, source_promise_en),
        "sourceActual": B(source_actual_zh, source_actual_en),
        "evidenceTier": "T1_company_official_disclosure",
        "verificationNote": B(note_zh, note_en),
        "scoringMethod": B(scoring_zh, scoring_en),
    }


def evidence(title_zh, title_en, url, scope_zh, scope_en):
    return {"title": B(title_zh, title_en), "url": url, "scope": B(scope_zh, scope_en)}

Q1_2025 = "https://www.hsbc.com/-/files/hsbc/investors/hsbc-results/2025/1q/pdfs/hsbc-holdings-plc/250429-1q-2025-earnings-release.pdf"
INTERIM_2025 = "https://www.hsbc.com/-/files/hsbc/investors/hsbc-results/2025/interim/pdfs/hsbc-holdings-plc/250730-hsbc-holdings-plc-interim-report-2025.pdf"
Q3_2026 = "https://www.hsbc.com/-/files/hsbc/investors/hsbc-results/2026/3q/pdfs/hsbc-holdings-plc/261027-3q-2026-earnings-release.pdf"
YAHOO_0005 = "https://finance.yahoo.com/quote/0005.HK/history/"
HKMA_FX = "https://api.hkma.gov.hk/public/market-data-and-statistics/monthly-statistical-bulletin/er-ir/hkd-fer-endperiod?offset=0"

promises = [
    promise(
        "ROTE_FY2024", "2024-02-21", "Noel Quinn（时任集团行政总裁）", "Noel Quinn (then Group CEO)", "回报率指引", "Return guidance",
        "FY2024 剔除须予注意项目的 RoTE 达到 mid-teens。", "FY2024 RoTE excluding notable items in the mid-teens.", "FY2024", "FY2024",
        "RoTE excluding notable items 处于 mid-teens", "Mid-teens RoTE excluding notable items",
        "FY2024 原披露为 16.0%；FY2025 年报按修订口径重列为 15.6%，两种口径均处于 mid-teens。", "FY2024 was originally reported at 16.0% and recast to 15.6% in the FY2025 report; both are within the mid-teens.",
        "met", f"T1 HSBC FY2023 年报 pp.2、25：{AR2023}", f"T1 HSBC FY2023 Annual Report, pp.2,25: {AR2023}",
        f"T1 HSBC FY2024 年报 pp.25–26；FY2025 年报 p.93 重列比较数：{AR2025}", f"T1 HSBC FY2024 Annual Report, pp.25-26; FY2025 Annual Report, p.93, recast comparative: {AR2025}",
        "mid-teens 是区间而非精确 15.0%；本项保守判 met，不把区间上沿写成显著超额。", "Mid-teens is a range rather than exactly 15.0%; scored conservatively as met rather than claiming a material beat at the upper end.",
        "实际值处于目标区间，判 met，计 100 分。", "Actual result within the target range; met and 100 points.",
    ),
    promise(
        "ROTE_FY2025", "2025-02-19", "Georges Elhedery（集团行政总裁）", "Georges Elhedery (Group CEO)", "回报率指引", "Return guidance",
        "2025–2027 每年剔除须予注意项目的 RoTE 达到 mid-teens；本项只核验已到期的 FY2025。", "Mid-teens RoTE excluding notable items in each of 2025-2027; this item assesses only FY2025, which is due.", "FY2025", "FY2025",
        "RoTE excluding notable items 处于 mid-teens", "Mid-teens RoTE excluding notable items",
        "FY2025 reported RoTE 为 13.3%，承诺口径 RoTE excluding notable items 为 17.2%。", "FY2025 reported RoTE was 13.3%, while RoTE excluding notable items, the guidance basis, was 17.2%.",
        "exceeded", f"T1 HSBC FY2024 年报 p.2：{AR2024}", f"T1 HSBC FY2024 Annual Report, p.2: {AR2024}",
        f"T1 HSBC FY2025 年报 pp.12、93：{AR2025}", f"T1 HSBC FY2025 Annual Report, pp.12,93: {AR2025}",
        "评分使用承诺约定的剔除须予注意项目口径，同时保留 reported 13.3%，不掩盖一次性项目影响。", "Scoring uses the guidance basis excluding notable items while retaining reported RoTE of 13.3%, so one-off effects remain visible.",
        "17.2% 高于 mid-teens 区间，判 exceeded，计 100 分。", "17.2% exceeded the mid-teens range; exceeded and 100 points.",
    ),
    promise(
        "PAYOUT_FY2024", "2024-02-21", "HSBC 董事会", "HSBC Board", "普通股派息", "Ordinary dividends",
        "FY2024 普通股派息率 50%，剔除重大须予注意项目及相关影响。", "FY2024 ordinary dividend payout ratio of 50%, excluding material notable items and related impacts.", "FY2024", "FY2024",
        "目标口径派息率 50%", "50% payout on the target basis",
        "官方列示 50%；普通股息 0.66 美元 ÷ 目标口径 EPS 1.31 美元 = 50.4%（四舍五入 50%）。另派 0.21 美元特别股息。", "Reported as 50%; ordinary DPS of USD 0.66 divided by target-basis EPS of USD 1.31 equals 50.4%, rounded to 50%. A further USD 0.21 special dividend was paid.",
        "met", f"T1 HSBC FY2023 年报 p.2：{AR2023}", f"T1 HSBC FY2023 Annual Report, p.2: {AR2023}",
        f"T1 HSBC FY2024 年报 p.26；FY2025 年报 p.96：{AR2025}", f"T1 HSBC FY2024 Annual Report, p.26; FY2025 Annual Report, p.96: {AR2025}",
        "FY2024 总 DPS 0.87 含 0.21 特别股息；不得用 0.87 作 50% 普通股派息率分子，也不得把 FY2025 的 EPS 1.51 错置到 FY2024。", "FY2024 total DPS of 0.87 includes the USD 0.21 special dividend; do not use 0.87 as the ordinary payout numerator or misplace FY2025 EPS of 1.51 into FY2024.",
        "普通股息与目标口径 EPS 相符，判 met，计 100 分。", "Ordinary dividends matched target-basis EPS; met and 100 points.",
    ),
    promise(
        "PAYOUT_FY2025", "2025-02-19", "HSBC 董事会", "HSBC Board", "普通股派息", "Ordinary dividends",
        "FY2025 目标口径普通股派息率 50%。", "FY2025 ordinary dividend payout ratio of 50% on the target basis.", "FY2025", "FY2025",
        "目标口径派息率 50%", "50% payout on the target basis",
        "普通股息 0.75 美元 ÷ 剔除重大须予注意项目及相关影响后的 EPS 1.51 美元 = 49.7%，官方列示 50%。", "Ordinary DPS of USD 0.75 divided by EPS of USD 1.51 excluding material notable items and related impacts equals 49.7%, reported as 50%.",
        "met", f"T1 HSBC FY2024 年报 p.3：{AR2024}", f"T1 HSBC FY2024 Annual Report, p.3: {AR2024}",
        f"T1 HSBC FY2025 年报 pp.12、96：{AR2025}", f"T1 HSBC FY2025 Annual Report, pp.12,96: {AR2025}",
        "本项没有特别股息混入；50% 是四舍五入后的目标口径，不等于报告 EPS 派息率。", "No special dividend is included; 50% is the rounded target-basis ratio, not a reported-EPS payout ratio.",
        "49.7% 四舍五入符合 50% 目标，判 met，计 100 分。", "49.7% rounds to the 50% target; met and 100 points.",
    ),
    promise(
        "BUYBACK_FEB2025_2BN", "2025-02-19", "HSBC 董事会", "HSBC Board", "股份回购", "Share buy-back",
        "启动最高 20 亿美元回购，预计于 1Q25 业绩公告前完成。", "Launch a buy-back of up to USD 2 billion, expected to complete before the 1Q25 results announcement.", "1Q25 业绩公告前", "Before the 1Q25 results announcement",
        "最高 20 亿美元并按节点完成", "Up to USD 2 billion completed by the stated milestone",
        "2025-02-21 启动，2025-04-25 完成，早于 2025-04-29 的 1Q25 公告。", "Launched on 2025-02-21 and completed on 2025-04-25, ahead of the 1Q25 announcement on 2025-04-29.",
        "met", f"T1 HSBC FY2024 年报 p.2：{AR2024}", f"T1 HSBC FY2024 Annual Report, p.2: {AR2024}",
        f"T1 HSBC FY2025 年报 p.241：{AR2025}", f"T1 HSBC FY2025 Annual Report, p.241: {AR2025}",
        "up to 是授权上限；met 依据公司确认已完成，而非把授权额等同现金流出。", "'Up to' is an authorization ceiling; met reflects company confirmation of completion, not equating authorization with cash outflow.",
        "金额与完成节点均兑现，判 met，计 100 分。", "Both amount and completion milestone were delivered; met and 100 points.",
    ),
    promise(
        "BUYBACK_Q1_2025_3BN", "2025-04-29", "HSBC 董事会", "HSBC Board", "股份回购", "Share buy-back",
        "启动最高 30 亿美元回购，在 2025 年中期业绩公告前完成。", "Launch a buy-back of up to USD 3 billion for completion before the 2025 interim results announcement.", "2025 年中期业绩公告前", "Before the 2025 interim results announcement",
        "最高 30 亿美元并按节点完成", "Up to USD 3 billion completed by the stated milestone",
        "2025-05-07 启动，2025-07-25 完成，早于 2025-07-30 中期业绩。", "Launched on 2025-05-07 and completed on 2025-07-25, ahead of the interim results on 2025-07-30.",
        "met", f"T1 HSBC 1Q25 Earnings Release p.1：{Q1_2025}", f"T1 HSBC 1Q25 Earnings Release, p.1: {Q1_2025}",
        f"T1 HSBC FY2025 年报 p.241：{AR2025}", f"T1 HSBC FY2025 Annual Report, p.241: {AR2025}",
        "回购计划完成额与现金流量表年度回购支出不是同一口径。", "Program completion amounts and annual cash-flow repurchase payments are different bases.",
        "计划按公告节点完成，判 met，计 100 分。", "The program completed by the disclosed milestone; met and 100 points.",
    ),
    promise(
        "BUYBACK_INTERIM_2025_3BN", "2025-07-30", "HSBC 董事会", "HSBC Board", "股份回购", "Share buy-back",
        "再启动最高 30 亿美元回购，预计于 3Q25 业绩公告前完成。", "Launch a further buy-back of up to USD 3 billion, expected to complete before the 3Q25 results announcement.", "3Q25 业绩公告前", "Before the 3Q25 results announcement",
        "最高 30 亿美元并按节点完成", "Up to USD 3 billion completed by the stated milestone",
        "2025-08-01 启动，2025-10-24 完成，早于 2025-10-28 的 3Q25 公告。", "Launched on 2025-08-01 and completed on 2025-10-24, ahead of the 3Q25 announcement on 2025-10-28.",
        "met", f"T1 HSBC Interim Report 2025 p.1：{INTERIM_2025}", f"T1 HSBC Interim Report 2025, p.1: {INTERIM_2025}",
        f"T1 HSBC FY2025 年报 p.241：{AR2025}", f"T1 HSBC FY2025 Annual Report, p.241: {AR2025}",
        "三轮 2025 回购分别核验，不将计划授权总额与 FY2025 现金支出 9,091 百万美元混写。", "The three 2025 programs are assessed separately; authorization totals are not conflated with FY2025 cash outflows of USD 9,091 million.",
        "计划按公告节点完成，判 met，计 100 分。", "The program completed by the disclosed milestone; met and 100 points.",
    ),
    promise(
        "BANKING_NII_FY2024", "2024-02-21", "Noel Quinn／管理层", "Noel Quinn / Management", "Banking NII 指引", "Banking NII guidance",
        "FY2024 Banking NII 至少 410 亿美元。", "FY2024 Banking NII of at least USD 41 billion.", "FY2024", "FY2024",
        "Banking NII ≥ 41,000 百万美元", "Banking NII >= USD 41,000 million",
        "FY2024 Banking NII 为 43,700 百万美元。", "FY2024 Banking NII was USD 43,700 million.",
        "exceeded", f"T1 HSBC FY2023 年报 p.2：{AR2023}", f"T1 HSBC FY2023 Annual Report, p.2: {AR2023}",
        f"T1 HSBC FY2024 年报 p.2：{AR2024}", f"T1 HSBC FY2024 Annual Report, p.2: {AR2024}",
        "Banking NII 是管理层银行账簿口径，不等于 IFRS reported NII。", "Banking NII is management's banking-book measure and is not IFRS reported NII.",
        "实际值高于最低指引，判 exceeded，计 100 分。", "Actual result exceeded the minimum guidance; exceeded and 100 points.",
    ),
    promise(
        "BANKING_NII_FY2025", "2025-02-19", "Georges Elhedery／管理层", "Georges Elhedery / Management", "Banking NII 指引", "Banking NII guidance",
        "FY2025 Banking NII 约 420 亿美元。", "FY2025 Banking NII of approximately USD 42 billion.", "FY2025", "FY2025",
        "Banking NII 约 42,000 百万美元", "Banking NII of approximately USD 42,000 million",
        "FY2025 Banking NII 为 44,084 百万美元，较原指引高约 2,084 百万美元。", "FY2025 Banking NII was USD 44,084 million, approximately USD 2,084 million above the original guidance.",
        "exceeded", f"T1 HSBC FY2024 年报 p.2：{AR2024}", f"T1 HSBC FY2024 Annual Report, p.2: {AR2024}",
        f"T1 HSBC FY2025 年报 p.13：{AR2025}", f"T1 HSBC FY2025 Annual Report, p.13: {AR2025}",
        "这是模型驱动的 Banking NII 指引，不与 p.262 的 reported NII 34,794 混用。", "This model-based Banking NII guidance is not conflated with reported NII of USD 34,794 million on p.262.",
        "实际值明显高出约数指引，判 exceeded，计 100 分。", "Actual result was materially above the approximate guidance; exceeded and 100 points.",
    ),
    promise(
        "TARGET_OPEX_FY2025", "2025-02-19", "HSBC 管理层", "HSBC Management", "成本管控", "Cost discipline",
        "FY2025 目标口径营业支出较 2024 年增长约 3%。", "FY2025 target-basis operating expenses to grow approximately 3% versus 2024.", "FY2025", "FY2025",
        "目标口径费用同比约 +3%", "Approximately 3% YoY growth in target-basis expenses",
        "目标口径费用由 32,478 增至 33,464 百万美元，官方列示增长 3%。", "Target-basis expenses increased from USD 32,478 million to USD 33,464 million, reported as 3% growth.",
        "met", f"T1 HSBC FY2024 年报 p.2：{AR2024}", f"T1 HSBC FY2024 Annual Report, p.2: {AR2024}",
        f"T1 HSBC FY2025 年报 pp.12、95：{AR2025}", f"T1 HSBC FY2025 Annual Report, pp.12,95: {AR2025}",
        "目标口径剔除出售直接影响、须予注意项目及指定汇率因素；不得拿 reported 费用增速作同口径比较。", "The target basis excludes direct disposal effects, notable items and specified FX effects; reported expense growth is not comparable.",
        "实际增速符合约 3% 指引，判 met，计 100 分。", "Actual growth met the approximately 3% guidance; met and 100 points.",
    ),
    promise(
        "SIMPLIFICATION_FY2025_300M", "2025-02-19", "HSBC 管理层", "HSBC Management", "组织简化", "Organizational simplification",
        "组织简化计划在 FY2025 损益表产生约 300 百万美元成本削减。", "The simplification program to generate approximately USD 300 million of cost reductions in the FY2025 income statement.", "FY2025", "FY2025",
        "当年损益表成本削减约 300 百万美元", "Approximately USD 300 million of in-year P&L cost reductions",
        "FY2025 实际损益表成本削减约 600 百万美元；另披露已采取行动的年化节省 1,200 百万美元。", "FY2025 P&L cost reductions were approximately USD 600 million; annualized savings from actions taken were separately USD 1,200 million.",
        "exceeded", f"T1 HSBC FY2024 年报 p.2：{AR2024}", f"T1 HSBC FY2024 Annual Report, p.2: {AR2024}",
        f"T1 HSBC FY2025 年报 pp.3、71：{AR2025}", f"T1 HSBC FY2025 Annual Report, pp.3,71: {AR2025}",
        "当年损益表节省与年化节省是两种口径，本项只将 600 与 300 比较。", "In-year P&L savings and annualized savings are distinct; only USD 600 million versus USD 300 million is scored here.",
        "当年节省约为目标两倍，判 exceeded，计 100 分。", "In-year savings were approximately twice the target; exceeded and 100 points.",
    ),
    promise(
        "ECL_GUIDANCE_FY2025", "2025-02-19", "HSBC 管理层", "HSBC Management", "信用成本指引", "Credit-cost guidance",
        "FY2025 ECL 占平均客户贷款总额 30–40 个基点，包括持作出售贷款。", "FY2025 ECL at 30-40 basis points of average gross customer loans, including loans held for sale.", "FY2025", "FY2025",
        "官方口径信用成本 30–40 bps", "Company-basis credit cost of 30-40 bps",
        "实际为 39 bps，处于指引区间。", "Actual outcome was 39 bps, within the guided range.",
        "met", f"T1 HSBC FY2024 年报 p.2：{AR2024}", f"T1 HSBC FY2024 Annual Report, p.2: {AR2024}",
        f"T1 HSBC FY2025 年报 pp.13、95：{AR2025}", f"T1 HSBC FY2025 Annual Report, pp.13,95: {AR2025}",
        "官方 39 bps 包含持作出售贷款并使用公司平均贷款；排雷模块的两点年末平均口径为 39.7 bps，两者并列不混用。", "The official 39 bps includes held-for-sale loans and uses the company's average-loan basis; the forensic two-point year-end calculation is 39.7 bps, shown separately.",
        "实际值处于指引区间，判 met，计 100 分。", "Actual result within the guided range; met and 100 points.",
    ),
    promise(
        "ROTE_2026_2028", "2025-02-19；2026-02-25 上调", "HSBC 管理层", "HSBC Management", "中期回报率", "Medium-term returns",
        "原目标为 2025–2027 每年 mid-teens RoTE；2026 年上调为 2026–2028 每年 17% 或以上，均剔除须予注意项目。", "The original mid-teens RoTE target for 2025-2027 was raised in 2026 to at least 17% in each of 2026-2028, excluding notable items.", "FY2026–FY2028", "FY2026-FY2028",
        "每年 RoTE excluding notable items ≥ 17%", "RoTE excluding notable items of at least 17% each year",
        "9M26 年化 RoTE excluding notable items 为 18.8%，暂时高于目标，但全年及后续年度尚未结束。", "Annualized 9M26 RoTE excluding notable items was 18.8%, temporarily above target, but the full year and later years remain unfinished.",
        "ongoing", f"T1 HSBC FY2024 年报 p.2：{AR2024}；FY2025 年报 p.3：{AR2025}", f"T1 HSBC FY2024 Annual Report, p.2: {AR2024}; FY2025 Annual Report, p.3: {AR2025}",
        f"T1 HSBC 3Q26 Earnings Release p.1：{Q3_2026}", f"T1 HSBC 3Q26 Earnings Release, p.1: {Q3_2026}",
        "季度年化表现不能提前替代 FY2026–FY2028 每年目标；保留上调后的新目标。", "Annualized quarterly performance cannot prematurely satisfy annual targets through FY2028; the upgraded target is retained.",
        "目标未到期，列 ongoing，不纳入分母。", "Target not yet due; ongoing and excluded from the denominator.", date_en="2025-02-19; upgraded on 2026-02-25",
    ),
    promise(
        "CET1_MEDIUM_TERM", "2025-02-19", "HSBC 管理层", "HSBC Management", "资本管理", "Capital management",
        "中期将 CET1 资本比率管理在 14.0%–14.5% 区间。", "Manage the CET1 ratio within a 14.0%-14.5% range over the medium term.", "持续中期目标", "Ongoing medium-term target",
        "CET1 14.0%–14.5%", "CET1 ratio of 14.0%-14.5%",
        "FY2025 年末为 14.9%，高于区间；3Q26 为 13.9%，略低于区间。持续目标不提前判成功或失败。", "FY2025 ended at 14.9%, above the range; 3Q26 was 13.9%, slightly below it. An ongoing target is not prematurely scored as success or failure.",
        "ongoing", f"T1 HSBC FY2024 年报 p.3：{AR2024}", f"T1 HSBC FY2024 Annual Report, p.3: {AR2024}",
        f"T1 HSBC FY2025 年报 p.12；3Q26 Earnings Release p.1：{Q3_2026}", f"T1 HSBC FY2025 Annual Report, p.12; 3Q26 Earnings Release, p.1: {Q3_2026}",
        "高于上限不等于更优的精确达标，低于下限的季度也不等于中期目标已经失败。", "Above the ceiling is not automatically superior delivery, and one quarter below the floor does not prove medium-term failure.",
        "持续管理目标，列 ongoing，不纳入分母。", "Ongoing management target; excluded from the denominator.",
    ),
    promise(
        "SIMPLIFICATION_2026_RUNRATE", "2025-02-19；2026 年上调", "HSBC 管理层", "HSBC Management", "成本节降", "Cost savings",
        "至 2026 年底实现组织简化成本基础年化削减 1,500 百万美元；2026 年目标上调至 2,000 百万美元。", "Annualized simplification savings of USD 1,500 million by end-2026, with the target raised to USD 2,000 million in 2026.", "2026 年底", "By end-2026",
        "年化成本削减 2,000 百万美元（最新目标）", "USD 2,000 million annualized cost reduction (latest target)",
        "3Q26 已采取行动的年化节省为 1,900 百万美元，超过原门槛但较新目标尚差约 100 百万美元。", "Annualized savings from actions taken reached USD 1,900 million at 3Q26, above the original threshold but approximately USD 100 million below the new target.",
        "ongoing", f"T1 HSBC FY2024 年报 p.2：{AR2024}", f"T1 HSBC FY2024 Annual Report, p.2: {AR2024}",
        f"T1 HSBC 3Q26 Earnings Release p.3：{Q3_2026}", f"T1 HSBC 3Q26 Earnings Release, p.3: {Q3_2026}",
        "原目标已越过不代表上调后的目标完成；年化节省也不等于当年损益表节省。", "Exceeding the original target does not complete the upgraded target; annualized savings are not in-year P&L savings.",
        "截至 3Q26 尚未到期且新目标未完全达到，列 ongoing。", "Not yet due at 3Q26 and the upgraded target remains incomplete; ongoing.", date_en="2025-02-19; upgraded in 2026",
    ),
    promise(
        "WEALTH_MEDIUM_TERM_GROWTH", "2025-02-19", "HSBC 管理层", "HSBC Management", "财富管理", "Wealth franchise",
        "中期内财富业务费用及其他收入实现双位数平均年增长。", "Double-digit average annual growth in wealth fees and other income over the medium term.", "中期", "Medium term",
        "财富费用及其他收入平均年增速 ≥ 10%", "Average annual growth of at least 10% in wealth fees and other income",
        "FY2025 财富费用及其他收入为 9,390 百万美元（约 9,400）、固定汇率增长 24%；单年达标但中期均值尚未完成验证。", "FY2025 wealth fees and other income reached USD 9,390 million (approximately USD 9,400 million), up 24% at constant currency; one strong year does not yet establish the medium-term average.",
        "ongoing", f"T1 HSBC FY2024 年报 p.3：{AR2024}", f"T1 HSBC FY2024 Annual Report, p.3: {AR2024}",
        f"T1 HSBC FY2025 年报 pp.8、10–11：{AR2025}", f"T1 HSBC FY2025 Annual Report, pp.8,10-11: {AR2025}",
        "单年 24% 是积极进展，不足以证明整个中期平均增速；2026 年起指引口径亦有变化。", "Single-year growth of 24% is positive but insufficient to prove the medium-term average; the guidance basis also changed from 2026.",
        "中期目标仍在进行，列 ongoing，不纳入分母。", "Medium-term target remains in progress; ongoing and excluded.",
    ),
]
scored_promises = [item for item in promises if item["status"] not in {"ongoing", "pending"}]
management_score = r1(sum(0 if item["status"] in {"missed", "delayed"} else 50 if item["status"] == "partial" else 100 for item in scored_promises) / len(scored_promises)) if scored_promises else None

period_end_shares = 17140.0
fx_usd_hkd = 7.78375
reference_price_hkd = 123.40

meta = {
    "schemaVersion": "2.0",
    "ticker": "0005.HK",
    "name": B("汇丰控股", "HSBC Holdings plc"),
    "sector": B("商业银行 · 全球财富与交易银行", "Commercial Banking · Global Wealth & Transaction Bank"),
    "tagline": B("以香港与英国存款 franchise 为负债底座，通过战略瘦身、亚洲财富管理与资本返还重塑回报；FY2025 reported RoTE 13.3%，剔除重大项目后 17.2%", "A Hong Kong and UK deposit franchise funding strategic exits, Asian wealth growth and capital returns; FY2025 reported RoTE was 13.3%, or 17.2% excluding notable items"),
    "moatSection": {
        "nav": B("银行护城河与资本", "Bank Moat & Capital"),
        "title": B("存款护城河、财富管理与资本配置如何映射至银行账本", "How HSBC's Deposit Moat, Wealth Franchise & Capital Allocation Map Into the Ledger"),
        "note": B("银行的关键不是把存贷款当作普通企业营运资金，而是拆解负债成本、信用损失、资本占用与每股有形净资产。以下三项驱动和六项排雷均以官方原数复算，并区分 reported、剔除重大项目及 Banking NII 口径。", "Bank analysis requires deposit costs, credit losses, capital consumption and tangible book value per share rather than corporate working-capital shortcuts. Three drivers and six forensic tests are recomputed from official amounts, with reported, excluding-notable-items and Banking NII bases kept separate."),
    },
    "accountingStandard": "IFRS",
    "reportingCurrency": "USD",
    "tradingCurrency": "HKD",
    "fxRateRmbToHkd": fx_usd_hkd,
    "unit": "USD_Million",
    "unitLabel": B("百万美元", "USD Million"),
    "fiscalYears": YEARS,
    "overviewKpis": [
        {"label": B("FY2025 Reported RoTE", "FY2025 Reported RoTE"), "displayValue": B("13.3%", "13.3%"), "note": B("剔除须予注意项目后为 17.2%；估值从 reported 口径起步", "17.2% excluding notable items; valuation starts from the reported basis")},
        {"label": B("净息差 (NIM)", "Net Interest Margin"), "displayValue": B("1.59%", "1.59%"), "note": B("FY2024 为 1.56%，降息周期仍须观察敏感度", "FY2024 was 1.56%; rate-cut sensitivity remains important")},
        {"label": B("CET1 资本充足率", "CET1 Capital Ratio"), "displayValue": B("14.9%", "14.9%"), "note": B("高于 14.0%–14.5% 管理区间，资本返还须保留缓冲", "Above the 14.0%-14.5% management range; capital returns must preserve headroom")},
        {"label": B("每股有形净资产 (TNAV)", "Tangible NAV per Share"), "displayValue": B("US$9.64", "US$9.64"), "note": B("按 17,140 百万股期末基本流通股数计算", "Based on 17,140 million period-end basic shares outstanding")},
    ],
    "latestMarketSnapshot": {
        "dilutedSharesMillion": period_end_shares,
        "referenceSharePriceHkd": reference_price_hkd,
        "source": B(
            "兼容字段 dilutedSharesMillion 此处实际采用 FY2025 期末基本流通股数 17,140 百万股（扣除自身股份），与 TNAV/BVPS 同口径，见 HSBC FY2025 年报 p.72；并非全年加权平均摊薄股数 17,547 百万股（Note 9 p.303）。参考股价为 Yahoo Finance 0005.HK 于 2026-12-11 的港元收盘价 123.40。fxRateRmbToHkd 为兼容键，实际采用 HKMA 2025-12-31 月末 USD/HKD 即期中间电汇报价 7.78375，将报表 USD 折算为交易币种 HKD。",
            "The compatibility field dilutedSharesMillion contains FY2025 period-end basic shares outstanding of 17,140 million, net of own shares held, matching TNAV/BVPS (HSBC FY2025 Annual Report, p.72); it is not the weighted-average diluted EPS count of 17,547 million (Note 9, p.303). The reference price is Yahoo Finance's 0005.HK HKD close of 123.40 on 2026-12-11. The legacy fxRateRmbToHkd key uses HKMA's USD/HKD spot middle telegraphic-transfer rate of 7.78375 at 2025-12-31 to translate reporting USD into trading HKD.",
        ),
    },
    "auditTrail": {
        "reportPath": "../research/raw-notes/hsbc_banking_and_audit_report.md",
        "jsonPath": "../data/companies/0005.HK.json",
        "validatorPath": "../research/scripts/validate_hsbc.py",
    },
}

assumptions = {
    "valuationModel": "residual_income",
    "projectionYears": 5,
    "baseBookValue": balance["tangibleCommonEquity"][-1],
    "baseRoePct": kpis["rotePct"][-1],
    "roeTargetPct": 14.0,
    "costOfEquityPct": 10.5,
    "payoutRatioPct": 50.0,
    "terminalGrowthPct": 2.5,
    "comparableMultiples": {
        "peers": ["Standard Chartered (2888.HK)", "BOC Hong Kong (2388.HK)", "DBS Group (D05.SI)", "JPMorgan Chase (JPM)"],
        "targetPBRange": [1.0, 1.5],
        "targetPERange": [8.0, 11.5],
    },
    "rationale": B(
        "商业银行的负债既是资金来源也是经营投入，利息支出已嵌入收入与利润，不能把 FCFF 的无杠杆现金流和 WACC 机械套用到银行。本情景以 FY2025 有形普通股权益 165,153 百万美元为期初账面值，以 reported RoTE 13.3% 起步，五年线性过渡至可持续 14.0%；该目标低于 FY2025 剔除重大项目的 17.2%，避免把一次性收益和出售利得常态化。股权成本 10.5% 是研究者中性假设，覆盖全球系统重要性银行、利率与信用周期风险；普通股派息率 50% 对齐公司目标，回购不当作永久固定派息；永续增长 2.5% 低于长期名义增长与 Ke。按年末折现复算，股权价值约 248,699 百万美元、P/TBV 1.51x、每股 112.94 港元，较 123.40 港元参考价低 8.5%。参考价折算后对应约 1.65x FY2025 P/TBV 和 12.9x 归属普通股利润 P/E，市场已计入高于本情景的持续回报。1.0–1.5x P/TBV 与 8.0–11.5x P/E 仅作研究情景区间，不是实时可比公司统计或投资评级。",
        "A bank's liabilities are both funding and operating inputs, and interest expense is embedded in earnings; unlevered FCFF and WACC should not be applied mechanically. This scenario starts with FY2025 tangible ordinary equity of USD 165,153 million and reported RoTE of 13.3%, transitioning linearly to a sustainable 14.0% over five years. The target is below FY2025 RoTE excluding notable items of 17.2%, avoiding normalization of one-off gains and disposal profits. The 10.5% cost of equity is a neutral researcher assumption for a globally systemically important bank exposed to rate and credit cycles. The 50% ordinary payout aligns with company policy, while buybacks are not capitalized as a permanent fixed distribution; terminal growth of 2.5% is below Ke. Year-end discounting produces equity value of approximately USD 248,699 million, 1.51x P/TBV and HKD 112.94 per share, 8.5% below the HKD 123.40 reference price. That price implies approximately 1.65x FY2025 P/TBV and 12.9x P/E on profit attributable to ordinary shareholders, embedding stronger durable returns than this scenario. The 1.0-1.5x P/TBV and 8.0-11.5x P/E ranges are research scenarios, not live peer statistics or an investment rating.",
    ),
}

sources = [
    evidence("HSBC FY2025 年报及账目", "HSBC Annual Report and Accounts 2025", AR2025, "FY2023–FY2025 三年利润表与现金流、FY2024–FY2025 资产负债表、监管指标、附注与管理层目标；核心报表 pp.262–268，APM pp.93–96。", "Three-year FY2023-FY2025 income statements and cash flows, FY2024-FY2025 balance sheets, regulatory metrics, notes and management targets; core statements pp.262-268 and APM pp.93-96."),
    evidence("HSBC FY2024 年报及账目", "HSBC Annual Report and Accounts 2024", AR2024, "FY2023 比较资产负债表 p.343、FY2023 信用风险贷款总额 p.142，以及 FY2024 管理层指引。", "FY2023 comparative balance sheet p.343, FY2023 gross customer loans p.142, and FY2024 management guidance."),
    evidence("HSBC FY2023 年报及账目", "HSBC Annual Report and Accounts 2023", AR2023, "FY2022 客户贷款期初基数 p.150，以及 FY2024 RoTE、派息与 Banking NII 指引。", "FY2022 opening gross customer loans p.150 and FY2024 RoTE, payout and Banking NII guidance."),
    evidence("HSBC 1Q25 业绩公告", "HSBC 1Q 2025 Earnings Release", Q1_2025, "2025 年第二轮最高 30 亿美元回购计划及完成节点。", "Second 2025 buy-back of up to USD 3 billion and its completion milestone."),
    evidence("HSBC 2025 中期报告", "HSBC Interim Report 2025", INTERIM_2025, "2025 年第三轮最高 30 亿美元回购计划及完成节点。", "Third 2025 buy-back of up to USD 3 billion and its completion milestone."),
    evidence("HSBC 3Q26 业绩公告", "HSBC 3Q 2026 Earnings Release", Q3_2026, "2026–2028 RoTE、最新 CET1 与年化成本节降持续目标的进度；不提前计入已到期评分。", "Progress on ongoing 2026-2028 RoTE, latest CET1 and annualized cost-saving targets; excluded from due-promise scoring."),
    evidence("Yahoo Finance 0005.HK 历史行情", "Yahoo Finance 0005.HK Historical Prices", YAHOO_0005, "2026-12-11 港元收盘价 123.40，仅作市场快照，不混入历史财务序列。", "HKD closing price of 123.40 on 2026-12-11; market snapshot only and excluded from historical financial series."),
    evidence("HKMA 月末 USD/HKD 汇率", "HKMA Month-end USD/HKD Exchange Rate", HKMA_FX, "2025-12-31 月末即期中间电汇报价 7.78375，用作 USD 报表至 HKD 交易币种的换算键。", "Spot middle telegraphic-transfer rate of 7.78375 at 2025-12-31, used to translate USD reporting amounts into HKD trading currency."),
]


risk_details = {
    "stage3LoansGross": [19273.0, 22615.0, 24389.0],
    "stage3LoanLossAllowance": [6950.0, 6040.0, 7097.0],
    "cet1Capital": [126501.0, 124911.0, 132593.0],
    "averageInterestEarningAssets": [2161746.0, 2099285.0, 2190078.0],
}

kpis.update({
    "nplRatioPct": [r1(pct(stage3, gross)) for stage3, gross in zip(risk_details["stage3LoansGross"], balance["loansAndAdvancesGross"])],
    "provisionCoverageRatioPct": [r1(pct(allowance, stage3)) for allowance, stage3 in zip(risk_details["stage3LoanLossAllowance"], risk_details["stage3LoansGross"])],
    "cet1RatioPct": [r1(pct(capital, rwa)) for capital, rwa in zip(risk_details["cet1Capital"], balance["riskWeightedAssets"])],
    "liquidityCoverageRatioPct": [136.0, 138.0, 137.0],
    "bankingNii": [44095.0, 43738.0, 44084.0],
    "wealthRevenue": [6339.0, 7559.0, 9390.0],
})
custom_labels["officialCreditCostBps"] = B("官方信用成本（固定汇率口径）", "Official credit cost (constant-currency basis)")
custom_labels["wealthRevenue"] = B("财富业务费用及其他收入（管理呈报口径）", "Wealth fee and other income (management presentation basis)")

stage3_source = annual(
    "{year}：FY2023 比较数见 HSBC FY2024 年报 p.144；FY2024–FY2025 见 HSBC FY2025 年报 p.112，客户贷款按 Stage 划分总额及 ECL 准备。覆盖率为 Stage 3 准备/Stage 3 贷款，不含 POCI。",
    "{year}: FY2023 comparative from HSBC FY2024 Annual Report, p.144; FY2024-FY2025 from HSBC FY2025 Annual Report, p.112, gross customer loans and ECL allowances by stage. Coverage is Stage 3 allowance divided by Stage 3 loans and excludes POCI.",
)
cet1_source = annual(
    "{year}：FY2023 见 HSBC FY2024 年报 pp.204–205；FY2024–FY2025 见 HSBC FY2025 年报 pp.158–159，CET1 capital 与 RWA。",
    "{year}: FY2023 from HSBC FY2024 Annual Report, pp.204-205; FY2024-FY2025 from HSBC FY2025 Annual Report, pp.158-159, CET1 capital and RWA.",
)
average_iea_source = annual(
    "{year}：HSBC FY2025 年报 pp.69–70，Net interest income 与平均生息资产；NIM 以 reported NII/平均生息资产复算。",
    "{year}: HSBC FY2025 Annual Report, pp.69-70, Net interest income and average interest-earning assets; NIM is recomputed as reported NII divided by average interest-earning assets.",
)
field_sources["operationalKPIs"]["nplRatioPct"] = stage3_source
field_sources["operationalKPIs"]["provisionCoverageRatioPct"] = stage3_source
field_sources["operationalKPIs"]["cet1RatioPct"] = cet1_source
field_sources["operationalKPIs"]["liquidityCoverageRatioPct"] = annual(
    "{year}：FY2023 见 HSBC FY2024 年报 pp.26、204；FY2024–FY2025 见 HSBC FY2025 年报 pp.72–73、158。LCR 为此前 12 个月平均值，不是年末单日值。",
    "{year}: FY2023 from HSBC FY2024 Annual Report, pp.26,204; FY2024-FY2025 from HSBC FY2025 Annual Report, pp.72-73,158. LCR is a trailing 12-month average, not a year-end point-in-time ratio.",
)
field_sources["operationalKPIs"]["bankingNii"] = annual(
    "{year}：HSBC FY2025 年报 p.70，reported Banking NII；属于银行账簿管理口径，不等于 p.262 的 IFRS reported NII。",
    "{year}: HSBC FY2025 Annual Report, p.70, reported Banking NII; this banking-book management measure is not IFRS reported NII on p.262.",
)
field_sources["operationalKPIs"]["wealthRevenue"] = annual(
    "{year}：HSBC FY2025 年报 p.15 及 FY2024 年报 pp.107、109，集团 Wealth fee and other income；采用管理补充呈报口径，不等同全部财富管理会计收入。",
    "{year}: HSBC FY2025 Annual Report, p.15 and FY2024 Annual Report, pp.107,109, Group Wealth fee and other income; management supplementary presentation rather than total wealth accounting revenue.",
)

forensic_checks = [
    forensic_check(
        "bank_nim_resilience",
        B("净息差韧性与降息敏感度", "NIM resilience and rate-cut sensitivity"),
        "Net interest income / Average interest-earning assets * 100",
        "higher", "pct", [pct(nii, iea) for nii, iea in zip(income["netInterestIncome"], risk_details["averageInterestEarningAssets"])],
        {"green": 1.50, "yellow": 1.30},
        {"netInterestIncome": income["netInterestIncome"], "averageInterestEarningAssets": risk_details["averageInterestEarningAssets"]},
        B("FY2025：34,794 ÷ 2,190,078 × 100 = 1.5887%，列示 1.59%。另以年末静态资产负债表测算，所有币种利率即时平行下降 100bps，会令 2026 年 Banking NII 减少 3,389 百万美元，相当于 FY2025 Banking NII 44,084 的约 7.7%。", "FY2025: 34,794 / 2,190,078 * 100 = 1.5887%, presented as 1.59%. Separately, an immediate parallel 100bps downward shock across all currencies on the year-end static balance sheet would reduce 2026 Banking NII by USD 3,389 million, approximately 7.7% of FY2025 Banking NII of USD 44,084 million."),
        B("NIM 从 1.56% 回升至 1.59%，守住房贷与存款重定价压力，但降息敏感度由上年 2,886 扩大至 3,389。该敏感度采用静态资产负债表、部分计息存款 50% pass-on 且无管理行动，是 Banking NII 而非 reported NII 压力测试；低 LDR 也不能替代 CASA 明细。", "NIM recovered from 1.56% to 1.59%, but the downward-rate sensitivity increased from USD 2,886 million to USD 3,389 million. The sensitivity assumes a static balance sheet, 50% pass-on for some interest-bearing deposits and no management action; it addresses Banking NII, not reported NII. A low LDR is not a substitute for CASA disclosure."),
        B("HSBC FY2025 年报 pp.69–70（NII、平均生息资产与 Banking NII）、pp.164–165（利率下降 100bps 敏感度及假设）。", "HSBC FY2025 Annual Report, pp.69-70 (NII, average interest-earning assets and Banking NII) and pp.164-165 (100bps downward-rate sensitivity and assumptions)."),
        digits=2,
    ),
    forensic_check(
        "bank_credit_cost_and_ecl",
        B("信用成本与香港／内地 CRE 减值", "Credit cost and Hong Kong/Mainland China CRE impairment"),
        "ECL charge / Average gross customer loans * 10000",
        "lower", "bps", credit_cost,
        {"green": 35.0, "yellow": 50.0},
        {"creditImpairmentLosses": income["creditImpairmentLosses"], "loansAndAdvancesGross": balance["loansAndAdvancesGross"], "averageGrossCustomerLoans": average_loans, "officialCreditCostBps": [33.0, 35.0, 39.0]},
        B("FY2025：平均客户贷款 = (940,373 + 999,091) ÷ 2 = 969,732；3,850 ÷ 969,732 × 10,000 = 39.71bps，列示 39.7bps。官方固定汇率及公司平均贷款口径另为 39bps。", "FY2025: average gross customer loans = (940,373 + 999,091) / 2 = 969,732; 3,850 / 969,732 * 10,000 = 39.71bps, presented as 39.7bps. The official constant-currency company-average basis is separately 39bps."),
        B("两点平均口径越过 35bps 绿灯线，必须标黄。香港 CRE（剔除内地借款人）Stage 3 由 576 升至 6,306，FY2025 Stage 2 为 13,652、当年 ECL 为 700；内地 CRE 敞口由 12,147 降至 5,802、ECL charge 由 1,000 降至 200，但 Stage 3 准备仍有 882。压力测试应聚焦香港写字楼抵押物估值、LTV 与 Stage 2 向 Stage 3 迁徙。", "The two-point average basis breaches the 35bps green threshold and must remain yellow. Hong Kong CRE excluding Mainland borrowers saw Stage 3 rise from USD 576 million to USD 6,306 million, with FY2025 Stage 2 at USD 13,652 million and annual ECL at USD 700 million. Mainland China CRE exposure fell from USD 12,147 million to USD 5,802 million and ECL charge from USD 1,000 million to USD 200 million, although Stage 3 allowance remained USD 882 million. Stress tests should focus on Hong Kong office collateral values, LTV and Stage 2-to-Stage 3 migration."),
        B("HSBC FY2025 年报 p.95（官方信用成本）、p.112（贷款与 ECL）、pp.142–144（香港及内地 CRE）；FY2024 年报 pp.178–180；FY2023 年报 p.149。两点平均公式及 FY2022 基数另见 calculationBaselines。", "HSBC FY2025 Annual Report, p.95 (official credit cost), p.112 (loans and ECL), pp.142-144 (Hong Kong and Mainland China CRE); FY2024 Annual Report, pp.178-180; FY2023 Annual Report, p.149. See calculationBaselines for the two-point formula and FY2022 opening balance."),
    ),
    forensic_check(
        "bank_stage3_npl_ratio",
        B("Stage 3 不良率与拨备覆盖缓冲", "Stage 3 NPL ratio and allowance coverage"),
        "Stage 3 gross customer loans / Total gross customer loans * 100",
        "lower", "pct", [pct(stage3, gross) for stage3, gross in zip(risk_details["stage3LoansGross"], balance["loansAndAdvancesGross"])],
        {"green": 2.0, "yellow": 3.0},
        {"stage3LoansGross": risk_details["stage3LoansGross"], "stage3LoanLossAllowance": risk_details["stage3LoanLossAllowance"], "loansAndAdvancesGross": balance["loansAndAdvancesGross"], "loanLossAllowance": balance["loanLossAllowance"]},
        B("FY2025：24,389 ÷ 999,091 × 100 = 2.4411%，列示 2.44%。Stage 3 专属覆盖率 = 7,097 ÷ 24,389 × 100 = 29.10%；总客户贷款准备/Stage 3 贷款则为 43.84%，两者不得混称。", "FY2025: 24,389 / 999,091 * 100 = 2.4411%, presented as 2.44%. Stage 3-specific coverage = 7,097 / 24,389 * 100 = 29.10%; total customer-loan allowance divided by Stage 3 loans is instead 43.84%, and the two measures must not be conflated."),
        B("Stage 3 比率由 2.03% 连续升至 2.44%，处于黄灯；专属覆盖率虽由 26.7% 回升至 29.1%，仍低于 FY2023 的 36.1%。香港 CRE Stage 3 增加是主要压力源，应继续核查抵押折扣、收回周期及 Stage 2 迁徙，不能用总拨备覆盖率的较高读数掩盖专属缓冲下降。", "The Stage 3 ratio rose successively from 2.03% to 2.44% and remains yellow. Specific coverage recovered from 26.7% to 29.1% but stayed below FY2023's 36.1%. Hong Kong CRE Stage 3 growth is a major driver; collateral haircuts, workout timing and Stage 2 migration require continued review. The higher total-allowance coverage must not obscure weaker specific coverage."),
        B("HSBC FY2024 年报 p.144（FY2023 比较数）；HSBC FY2025 年报 p.112（FY2024–FY2025 Stage 1–3 总额与准备）、pp.142–143（香港 CRE）。", "HSBC FY2024 Annual Report, p.144 (FY2023 comparative); HSBC FY2025 Annual Report, p.112 (FY2024-FY2025 Stage 1-3 gross balances and allowances) and pp.142-143 (Hong Kong CRE)."),
        digits=2,
    ),
    forensic_check(
        "bank_cet1_capital_buffer",
        B("核心一级资本安全垫", "CET1 capital buffer"),
        "CET1 capital / Risk-weighted assets * 100",
        "higher", "pct", [pct(capital, rwa) for capital, rwa in zip(risk_details["cet1Capital"], balance["riskWeightedAssets"])],
        {"green": 14.0, "yellow": 13.0},
        {"cet1Capital": risk_details["cet1Capital"], "riskWeightedAssets": balance["riskWeightedAssets"]},
        B("FY2025：132,593 ÷ 888,647 × 100 = 14.9208%，列示 14.9%。CET1 资本同比增加 7,682，但 RWA 增加 50,393，比率仍维持在 14.9%。", "FY2025: 132,593 / 888,647 * 100 = 14.9208%, presented as 14.9%. CET1 capital increased by USD 7,682 million year on year while RWA increased by USD 50,393 million, leaving the ratio at 14.9%."),
        B("年末 14.9% 高于 14.0%–14.5% 管理区间，保留绿色；但 2026 年 1 月恒生私有化带来约 110bps CET1 影响，公司表示恢复目标区间前不启动新回购。资本返还必须服从资本约束，压力测试应同时扣除分红回购、RWA 增长与信用迁移，不能把当前缓冲永久化。", "The year-end 14.9% ratio is above the 14.0%-14.5% management range and remains green. However, the Hang Seng privatization in January 2026 had an approximately 110bps CET1 impact, and HSBC stated that no new buy-backs would commence before restoration to the target range. Capital returns must remain subordinate to capital constraints; stress tests should combine distributions, RWA growth and credit migration rather than treating the current buffer as permanent."),
        B("HSBC FY2024 年报 pp.204–205；HSBC FY2025 年报 pp.3、12、158–159；HSBC FY2025 年度业绩公告（恒生私有化后续资本影响）。", "HSBC FY2024 Annual Report, pp.204-205; HSBC FY2025 Annual Report, pp.3,12,158-159; HSBC Annual Results 2025 announcement for the subsequent Hang Seng privatization capital impact."),
    ),
    forensic_check(
        "bank_cost_to_income_efficiency",
        B("成本收入比与效率管控", "Cost-to-income efficiency"),
        "Reported operating expenses / Reported revenue * 100",
        "lower", "pct", [pct(opex, revenue) for opex, revenue in zip(income["operatingExpensesTotal"], income["revenueTotal"])],
        {"green": 50.0, "yellow": 58.0},
        {"operatingExpensesTotal": income["operatingExpensesTotal"], "revenueTotal": income["revenueTotal"]},
        B("FY2025：36,428 ÷ 68,274 × 100 = 53.3705%，列示 53.4%。营业支出同比增加 3,385，收入增加 2,420，故 PPOP 反而由 32,811 降至 31,846。", "FY2025: 36,428 / 68,274 * 100 = 53.3705%, presented as 53.4%. Operating expenses increased by USD 3,385 million year on year while revenue rose by USD 2,420 million, so PPOP fell from USD 32,811 million to USD 31,846 million."),
        B("53.4% 超过 50% 绿灯线，必须标黄。FY2025 费用含法律拨备 1,432、组织简化重组等 1,030 及出售/结束/收购相关成本 502，收入亦含法国保留贷款组合储备循环损失 1,500。不能只用剔除项目后的成本目标宣称 reported 效率改善；后续须分别观察核心费用、重组现金成本与收入一次性扰动。", "At 53.4%, the ratio exceeds the 50% green threshold and remains yellow. FY2025 expenses included legal provisions of USD 1,432 million, simplification and restructuring costs of USD 1,030 million, and disposal, wind-down and acquisition costs of USD 502 million; revenue also included a USD 1,500 million reserve-recycling loss on the retained French loan portfolio. Target-basis cost delivery must not be presented as reported efficiency improvement; core expenses, restructuring cash costs and one-off revenue effects require separate monitoring."),
        B("HSBC FY2025 年报 pp.13–14、68、71、95、262、329，reported 收入、费用、成本收入比与重大项目附注。", "HSBC FY2025 Annual Report, pp.13-14,68,71,95,262,329, for reported revenue, expenses, cost-income ratio and notable-item notes."),
    ),
    forensic_check(
        "bank_loan_to_deposit_liquidity",
        B("贷存比与存款流动性缓冲", "Loan-to-deposit ratio and deposit liquidity"),
        "Net customer loans / Customer accounts * 100",
        "lower", "pct", ldr,
        {"green": 75.0, "yellow": 85.0},
        {"loansAndAdvancesNet": balance["loansAndAdvancesNet"], "customerDeposits": balance["customerDeposits"], "liquidityCoverageRatioPct": kpis["liquidityCoverageRatioPct"]},
        B("FY2025：988,399 ÷ 1,786,828 × 100 = 55.3050%，列示 55.3%。同期平均 LCR 为 137%，平均 HQLA 702.1 十亿美元、平均净流出 512.1 十亿美元。", "FY2025: 988,399 / 1,786,828 * 100 = 55.3050%, presented as 55.3%. Average LCR was 137%, based on average HQLA of USD 702.1 billion and average net outflows of USD 512.1 billion."),
        B("贷存比连续下降且 LCR 稳定在 136%–138%，流动性缓冲充足，判绿灯。但 LDR 低并不自动等于低成本 CASA 护城河：集团未披露连续三年香港及英国 CASA 绝对余额，香港实体定期存款占比在 4Q25 仍为 36%。降息时还要观察定期化、存款迁移和 pass-on 假设。", "A declining LDR and stable 136%-138% LCR support a green liquidity assessment. However, low LDR does not automatically establish a low-cost CASA moat: the Group does not disclose three years of absolute Hong Kong and UK CASA balances, and time deposits still represented 36% of Hong Kong entity customer deposits in 4Q25. Deposit migration, term mix and pass-on assumptions remain important during rate cuts."),
        B("HSBC FY2024 年报 pp.26、204、343；HSBC FY2025 年报 pp.72–73、158、264；2024 及 2025 年度固收投资者演示 slides 37、12（香港定期存款占比）。", "HSBC FY2024 Annual Report, pp.26,204,343; HSBC FY2025 Annual Report, pp.72-73,158,264; FY2024 and FY2025 fixed-income investor presentations, slides 37 and 12 respectively, for Hong Kong time-deposit mix."),
    ),
]

behavioral = [
    {
        "title": B("香港与英国存款基础：负债端护城河，而非简单规模叙事", "Hong Kong and UK deposits: a liability-side moat, not merely scale"),
        "psychologyLogic": B("客户重视支付、工资入账、按揭与财富账户的一站式便利，主力银行账户具有转换成本与行为黏性。香港业务客户存款由 485,039 增至 543,381，英国业务由 330,480 增至 364,323；但集团未披露连续三年香港及英国 CASA 绝对余额，香港实体定期存款占比在 4Q25 为 36%，因此不把低 LDR 直接等同全部低成本 CASA。", "Customers value integrated payments, payroll, mortgages and wealth accounts, creating behavioral stickiness and switching costs around primary banking relationships. Hong Kong business customer accounts rose from USD 485,039 million to USD 543,381 million and UK business accounts from USD 330,480 million to USD 364,323 million. However, the Group does not disclose three years of absolute Hong Kong and UK CASA balances, and time deposits were 36% of Hong Kong entity deposits in 4Q25, so low LDR is not equated with an entirely low-cost CASA base."),
        "financialImpact": B("FY2023–FY2025 reported NII 为 35,796／32,733／34,794，NIM 为 1.66%／1.56%／1.59%，净贷存比由 58.2% 降至 55.3%。FY2025 所有币种下降 100bps 的静态压力测试将令 2026 Banking NII 减少 3,389，显示负债优势不能消除利率周期。", "FY2023-FY2025 reported NII was USD 35,796/32,733/34,794 million, NIM was 1.66%/1.56%/1.59%, and net LDR fell from 58.2% to 55.3%. A static 100bps downward shock across all currencies at FY2025 year-end would reduce 2026 Banking NII by USD 3,389 million, demonstrating that funding strength does not eliminate rate-cycle exposure."),
        "source": B("HSBC FY2025 年报 pp.69–70、76–78、164–165、264；2024 与 2025 固收投资者演示 slides 37、12。", "HSBC FY2025 Annual Report, pp.69-70,76-78,164-165,264; FY2024 and FY2025 fixed-income investor presentations, slides 37 and 12."),
    },
    {
        "title": B("战略瘦身与亚洲财富：以非息收入对冲利率，但不神化轻资本", "Strategic exits and Asian wealth: non-interest diversification without overstating capital-light economics"),
        "psychologyLogic": B("出售加拿大、法国零售和阿根廷等复杂或低回报业务，降低管理跨度并将资本重新配置到香港、亚洲财富与私人银行。财富客户对投资资产、保险与跨境服务的综合需求提高钱包份额，但市场波动也会影响风险偏好和手续费。", "Exiting complex or lower-return businesses in Canada, French retail and Argentina reduces management span and reallocates capital toward Hong Kong, Asian wealth and private banking. Wealth clients' combined demand for investments, insurance and cross-border services can increase wallet share, although market volatility also affects risk appetite and fees."),
        "financialImpact": B("非利息收入由 30,262 增至 33,480，占收入由 45.8% 升至 49.0%；净费用及佣金由 11,845 增至 13,343。集团财富费用及其他收入由 6,339 增至 9,390，FY2025 净新增投资资产 80 十亿美元，其中亚洲 39 十亿美元。Canada 出售带来 4.8 十亿美元收益及 0.21 美元特别股息；Argentina 则产生 1.0 十亿美元出售损失和 5.2 十亿美元储备循环损失，战略瘦身并非无成本。", "Non-interest income rose from USD 30,262 million to USD 33,480 million and from 45.8% to 49.0% of revenue; net fee and commission income increased from USD 11,845 million to USD 13,343 million. Group wealth fee and other income rose from USD 6,339 million to USD 9,390 million, with FY2025 net new invested assets of USD 80 billion, including USD 39 billion in Asia. The Canada disposal generated a USD 4.8 billion gain and USD 0.21 special DPS, while Argentina generated a USD 1.0 billion disposal loss and USD 5.2 billion reserve-recycling loss; strategic simplification is not costless."),
        "source": B("HSBC FY2024 年报 pp.101、107、109、200、411；HSBC FY2025 年报 pp.1、15、22、73、77、82、262、329。", "HSBC FY2024 Annual Report, pp.101,107,109,200,411; HSBC FY2025 Annual Report, pp.1,15,22,73,77,82,262,329."),
    },
    {
        "title": B("RoTE、分红与回购：每股复利必须服从 CET1 约束", "RoTE, dividends and buy-backs: per-share compounding remains subject to CET1"),
        "psychologyLogic": B("清晰的 50% 普通股派息目标和可验证的回购完成记录强化股东回报预期；回购减少分母并提升每股指标，但只有价格低于长期价值且不削弱资本时才创造经济价值。管理层以上调 RoTE 目标和资本返还传递信心，也需要接受同口径事后核验。", "A clear 50% ordinary payout target and a verifiable record of completed buy-backs reinforce shareholder-return expectations. Repurchases reduce the share count and lift per-share metrics, but create economic value only below long-run intrinsic value and without impairing capital. Upgraded RoTE targets and distributions signal management confidence and must be tested retrospectively on a consistent basis."),
        "financialImpact": B("FY2023–FY2025 普通股现金股息合计 37,421，回购现金支出合计 26,251，TNAV 由 8.19 升至 9.64 美元；reported RoTE 为 14.6%／14.6%／13.3%，CET1 为 14.8%／14.9%／14.9%。2026 年恒生私有化约 110bps 的 CET1 影响及暂停新回购安排，证明回购不是脱离资本约束的固定年金。", "FY2023-FY2025 ordinary cash dividends totaled USD 37,421 million and share repurchase cash outflows USD 26,251 million, while TNAV increased from USD 8.19 to USD 9.64. Reported RoTE was 14.6%/14.6%/13.3% and CET1 was 14.8%/14.9%/14.9%. The approximately 110bps CET1 impact from the Hang Seng privatization in 2026 and the pause on new buy-backs demonstrate that repurchases are not a fixed annuity independent of capital constraints."),
        "source": B("HSBC FY2025 年报 pp.72、93–96、241、268、302；FY2025 年度业绩公告（恒生私有化资本影响及回购安排）。", "HSBC FY2025 Annual Report, pp.72,93-96,241,268,302; HSBC Annual Results 2025 announcement for the Hang Seng privatization capital impact and buy-back position."),
    },
]

sources.extend([
    evidence("HSBC FY2025 年度业绩公告", "HSBC Annual Results 2025", RESULTS2025, "FY2025 NII、Banking NII、ECL、CRE、重大项目、2026 指引与恒生私有化后续资本影响。", "FY2025 NII, Banking NII, ECL, CRE, notable items, 2026 guidance and subsequent Hang Seng privatization capital impact."),
    evidence("HSBC 2025 年度固收投资者演示", "HSBC Annual Results 2025 Fixed Income Investor Presentation", "https://www.hsbc.com/-/files/hsbc/investors/hsbc-results/2025/annual/pdfs/hsbc-holdings-plc/260225-annual-results-2025-fixed-income-investor-presentation.pdf", "slide 12：香港实体客户定期存款占比；只用于存款结构，不反推未披露 CASA 余额。", "Slide 12: Hong Kong entity time-deposit mix; used for deposit composition without inferring undisclosed CASA balances."),
    evidence("HSBC 2024 年度固收投资者演示", "HSBC Annual Results 2024 Fixed Income Investor Presentation", "https://www.hsbc.com/-/files/hsbc/investors/hsbc-results/2024/annual/pdfs/hsbc-holdings-plc/250224-annual-results-2024-fixed-income-investor-presentation.pdf", "slide 37：4Q23 香港实体客户定期存款占比。", "Slide 37: Hong Kong entity time-deposit mix in 4Q23."),
])

historical = {
    "incomeStatement": income,
    "balanceSheet": balance,
    "cashFlow": cash,
    "operationalKPIs": kpis,
    "revenueMix": [
        {"label": B("净利息收入 (NII)", "Net interest income (NII)"), "value": income["netInterestIncome"][-1]},
        {"label": B("非利息净收入（手续费、财富与交易等）", "Non-interest income (fees, wealth, trading and other)"), "value": income["nonInterestIncome"][-1]},
    ],
    "revenueMixTitle": B("银行收入结构：净利息 vs. 非利息", "Banking Revenue Mix: NII vs. Non-Interest"),
    "tabLabels": {
        "incomeStatement": B("银行利润表", "Banking Income Statement"),
        "balanceSheet": B("资产负债与资本", "Balance Sheet & Capital"),
        "cashFlow": B("现金流与股东回报", "Cash Flows & Capital Return"),
        "operationalKPIs": B("银行核心与监管指标", "Banking & Regulatory KPIs"),
    },
    "customFieldLabels": custom_labels,
    "statementOrder": statement_order,
}

data = {
    "meta": meta,
    "historicalFinancials": historical,
    "bankingRiskDetails": risk_details,
    "forensicChecks": forensic_checks,
    "behavioralMoat": behavioral,
    "dcfAssumptionsBase": assumptions,
    "managementCredibility": {
        "overallScorePct": management_score,
        "verdict": B("12 条已到期承诺中 4 条 exceeded、8 条 met，状态法平均分 100.0；4 条 ongoing 不纳入分母。满分仅表示所选承诺按同口径兑现，不构成对香港 CRE、降息敏感度或未来资本返还的无风险背书。", "Of 12 due commitments, four were exceeded and eight met, producing a status-based score of 100.0; four ongoing items are excluded from the denominator. The score reflects delivery against the selected commitments on consistent bases, not a risk-free endorsement of Hong Kong CRE, rate sensitivity or future capital returns."),
        "promises": promises,
    },
    "fieldSources": field_sources,
    "calculationBaselines": {"FY2022": baseline},
    "citations": {
        "statementConvention": B("利润表、资产负债表和现金流金额均为百万美元；营业支出、ECL、普通股股息和回购现金流以正数绝对值保存。所有 derived 字段均明确标识复算口径，reported、excluding notable items、Banking NII 与固定汇率管理口径不混用。", "Income statement, balance sheet and cash flow amounts are USD million; operating expenses, ECL, ordinary dividends and buy-back cash flows are stored as positive absolute amounts. Derived fields identify their recomputation basis, and reported, excluding-notable-items, Banking NII and constant-currency management measures are not conflated."),
        "riskDetails": B("Stage 3、CET1、平均生息资产及六项排雷底层原数均来自 HSBC 官方年报，具体页码列于每项 source；market-pulse 兼容字段不代表银行经济分类的完整重述。", "Stage 3, CET1, average interest-earning assets and all six forensic inputs come from official HSBC annual reports, with page references in each source field; market-pulse compatibility fields do not purport to restate the bank's full economic classification."),
    },
    "evidenceSources": sources,
}


def assert_finite_numbers(value, path="$"):
    if isinstance(value, dict):
        for key, child in value.items():
            assert_finite_numbers(child, f"{path}.{key}")
    elif isinstance(value, list):
        for index, child in enumerate(value):
            assert_finite_numbers(child, f"{path}[{index}]")
    elif isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError(f"Non-finite number at {path}: {value}")


assert_finite_numbers(data)
OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(f"Wrote {OUT}")
print(f"Years: {', '.join(YEARS)}; forensic checks: {len(forensic_checks)}; due-promise score: {management_score:.1f}")
