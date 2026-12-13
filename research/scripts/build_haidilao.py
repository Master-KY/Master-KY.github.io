#!/usr/bin/env python3
"""Build the standalone bilingual Haidilao v2.0 company data pack."""

import json
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "data" / "companies" / "6862.HK.json"
YEARS = ["FY2023", "FY2024", "FY2025"]
REPORT_URLS = {
    "FY2023": "https://www1.hkexnews.hk/listedco/listconews/sehk/2024/0425/2024042501638.pdf",
    "FY2024": "https://www.hkexnews.hk/listedco/listconews/sehk/2025/0424/2025042400828.pdf",
    "FY2025": "https://www1.hkexnews.hk/listedco/listconews/sehk/2026/0424/2026042401134.pdf",
}
RESULTS_2024 = "https://www1.hkexnews.hk/listedco/listconews/sehk/2025/0325/2025032501303.pdf"
INTERIM_2026 = "https://www1.hkexnews.hk/listedco/listconews/sehk/2026/0825/2026082501119.pdf"
FX_RATE = 1.169399
REFERENCE_PRICE = 9.99
DILUTED_SHARES_LATEST = 5415.08


def B(zh, en):
    return {"zh": zh, "en": en}


def rounded(value, digits):
    if value is None:
        return None
    quantum = Decimal("1").scaleb(-digits)
    return float(Decimal(str(value)).quantize(quantum, rounding=ROUND_HALF_UP))


def r1(value):
    return rounded(value, 1)


def r2(value):
    return rounded(value, 2)


def mm(values):
    return [None if value is None else r1(Decimal(str(value)) / Decimal(1000)) for value in values]


def ratio(numerator, denominator, digits=1):
    return rounded(numerator / denominator * 100, digits)


def status_for(value, direction, green, yellow):
    if direction == "higher":
        return "green" if value >= green else "yellow" if value >= yellow else "red"
    return "green" if value <= green else "yellow" if value <= yellow else "red"


# Raw audited amounts are RMB'000. Expenses and cash outflows are positive unless
# the reported line is itself a net reversal or a loss attributable to NCI.
raw_income = {
    "revenueTotal": [41453348, 42754687, 43225355],
    "revenueCoreRestaurants": [39266603, 40397616, 37543043],
    "costOfSales": [16946214, 16211077, 17526186],
    "employeeCosts": [13039844, 14113263, 14072970],
    "propertyRentalsAndRelatedExp": [361903, 425543, 428606],
    "depreciationPPE": [2178211, 1808050, 1422264],
    "depreciationROUAssets_IFRS16": [730634, 726607, 742739],
    "amortizationIntangibles": [36554, 23839, 17058],
    "depreciationAndAmortization": [2945399, 2558496, 2182061],
    "impairmentLossesPPEAndROU": [-12116, 12874, 19427],
    "operatingProfitEBIT": [6184502, 6898733, 6049900],
    "profitBeforeTax": [5833072, 6624055, 5811695],
    "financeCosts": [351430, 274678, 238205],
    "incomeTaxExpense": [1337673, 1923777, 1769810],
    "netProfitIFRS": [4495399, 4700278, 4041885],
    "attributableProfit": [4499080, 4708084, 4049824],
    "minorityInterestProfit": [-3681, -7806, -7939],
}
income = {key: mm(values) for key, values in raw_income.items()}
income["revenueDeliveryAndOther"] = [r1(income["revenueTotal"][i] - income["revenueCoreRestaurants"][i]) for i in range(3)]
income["grossProfit"] = [r1(income["revenueTotal"][i] - income["costOfSales"][i]) for i in range(3)]
income["grossMarginPct"] = [ratio(income["grossProfit"][i], income["revenueTotal"][i]) for i in range(3)]
income["operatingMarginPct"] = [ratio(income["operatingProfitEBIT"][i], income["revenueTotal"][i]) for i in range(3)]
income = {
    "revenueTotal": income["revenueTotal"],
    "revenueCoreRestaurants": income["revenueCoreRestaurants"],
    "revenueDeliveryAndOther": income["revenueDeliveryAndOther"],
    "costOfSales": income["costOfSales"],
    "grossProfit": income["grossProfit"],
    "grossMarginPct": income["grossMarginPct"],
    "employeeCosts": income["employeeCosts"],
    "propertyRentalsAndRelatedExp": income["propertyRentalsAndRelatedExp"],
    "depreciationPPE": income["depreciationPPE"],
    "depreciationROUAssets_IFRS16": income["depreciationROUAssets_IFRS16"],
    "amortizationIntangibles": income["amortizationIntangibles"],
    "depreciationAndAmortization": income["depreciationAndAmortization"],
    "impairmentLossesPPEAndROU": income["impairmentLossesPPEAndROU"],
    "operatingProfitEBIT": income["operatingProfitEBIT"],
    "operatingMarginPct": income["operatingMarginPct"],
    "profitBeforeTax": income["profitBeforeTax"],
    "financeCosts": income["financeCosts"],
    "incomeTaxExpense": income["incomeTaxExpense"],
    "netProfitIFRS": income["netProfitIFRS"],
    "attributableProfit": income["attributableProfit"],
    "minorityInterestProfit": income["minorityInterestProfit"],
}

raw_balance = {
    "cashAndEquivalents": [6475515, 6406880, 3950920],
    "bankDepositsOverThreeMonths": [2854500, 1067940, 2651428],
    "otherDebtFinancialAssets": [2202571, 2946240, 3539663],
    "fvtplFinancialAssets": [792178, 1157225, 1286254],
    "fvtociListedEquitySecurities": [149853, 323929, 182671],
    "bankAndOtherBorrowings": [635912, 97549, 399183],
    "bondsPayable": [2120333, 2073175, 2028881],
    "leaseLiabilitiesTotal_IFRS16": [4547837, 3997522, 3506506],
    "tradeReceivables": [411995, 346347, 448214],
    "inventoryNet": [1074627, 1060641, 1076904],
    "rightOfUseAssets_IFRS16": [3461284, 3018798, 2867679],
    "tradePayables": [1859438, 1796362, 1910661],
    "totalEquity": [11516940, 10417496, 10005135],
}
balance = {key: mm(values) for key, values in raw_balance.items()}
balance["termDepositsAndShortTermInvestments"] = mm([
    raw_balance["bankDepositsOverThreeMonths"][i]
    + raw_balance["otherDebtFinancialAssets"][i]
    + raw_balance["fvtplFinancialAssets"][i]
    + raw_balance["fvtociListedEquitySecurities"][i]
    for i in range(3)
])
balance["bankBorrowingsTotal"] = mm([
    raw_balance["bankAndOtherBorrowings"][i] + raw_balance["bondsPayable"][i]
    for i in range(3)
])
balance = {
    "cashAndEquivalents": balance["cashAndEquivalents"],
    "bankDepositsOverThreeMonths": balance["bankDepositsOverThreeMonths"],
    "otherDebtFinancialAssets": balance["otherDebtFinancialAssets"],
    "fvtplFinancialAssets": balance["fvtplFinancialAssets"],
    "fvtociListedEquitySecurities": balance["fvtociListedEquitySecurities"],
    "termDepositsAndShortTermInvestments": balance["termDepositsAndShortTermInvestments"],
    "bankAndOtherBorrowings": balance["bankAndOtherBorrowings"],
    "bondsPayable": balance["bondsPayable"],
    "bankBorrowingsTotal": balance["bankBorrowingsTotal"],
    "leaseLiabilitiesTotal_IFRS16": balance["leaseLiabilitiesTotal_IFRS16"],
    "tradeReceivables": balance["tradeReceivables"],
    "inventoryNet": balance["inventoryNet"],
    "rightOfUseAssets_IFRS16": balance["rightOfUseAssets_IFRS16"],
    "tradePayables": balance["tradePayables"],
    "totalEquity": balance["totalEquity"],
}

raw_cash_flow = {
    "operatingCashFlow_IFRS": [9000350, 7634465, 5664189],
    "capexPPE": [452410, 1299048, 1672555],
    "capexIntangibles": [8168, 10131, 14282],
    "leasePrincipalAndInterestPaid_IFRS16": [880634, 891815, 1023766],
    "dividendsPaid": [553798, 6071486, 4133303],
    "shareBuybacks": [0, 0, 50207],
}
cash_flow = {key: mm(values) for key, values in raw_cash_flow.items()}
cash_flow["leaseAdjustedOCF"] = [r1(cash_flow["operatingCashFlow_IFRS"][i] - cash_flow["leasePrincipalAndInterestPaid_IFRS16"][i]) for i in range(3)]
cash_flow["freeCashFlow_LeaseAdjusted"] = [r1(cash_flow["leaseAdjustedOCF"][i] - cash_flow["capexPPE"][i] - cash_flow["capexIntangibles"][i]) for i in range(3)]
cash_flow = {
    "operatingCashFlow_IFRS": cash_flow["operatingCashFlow_IFRS"],
    "capexPPE": cash_flow["capexPPE"],
    "capexIntangibles": cash_flow["capexIntangibles"],
    "leasePrincipalAndInterestPaid_IFRS16": cash_flow["leasePrincipalAndInterestPaid_IFRS16"],
    "leaseAdjustedOCF": cash_flow["leaseAdjustedOCF"],
    "freeCashFlow_LeaseAdjusted": cash_flow["freeCashFlow_LeaseAdjusted"],
    "dividendsPaid": cash_flow["dividendsPaid"],
    "shareBuybacks": cash_flow["shareBuybacks"],
}

operations = {
    "avgTableTurnoverRateX": [3.8, 4.1, 3.9],
    "sameStoreTableTurnoverRateX": [3.9, 4.1, 3.9],
    "avgSpendingPerGuestRmb": [99.1, 97.5, 97.7],
    "customerVisitsMillion": [397.0, 415.0, 383.9],
    "totalHaidilaoStores": [1374, 1368, 1383],
    "selfOperatedStores": [1374, 1355, 1304],
    "franchiseStores": [0, 13, 79],
    "newStores": [9, 62, 100],
    "reopenedStores": [26, 2, None],
    "closedOrRelocatedStores": [None, 70, 85],
    "otherBrandCount": [None, 11, 20],
    "otherBrandStores": [None, 74, 207],
    "otherRestaurantRevenue": mm([346176, 483335, 1520586]),
    "deliveryRevenue": mm([1041475, 1253869, 2657550]),
    "declaredDividendsTotal": mm([4061454, 4459673, 3482570]),
    "declaredDividendPerShareHkd": [0.824, 0.898, 0.722],
    "dilutedSharesMillion": [5415.0, 5415.0, 5415.1],
}
operations["laborAndRentRatioPct"] = [
    ratio(income["employeeCosts"][i] + income["depreciationROUAssets_IFRS16"][i]
          + income["propertyRentalsAndRelatedExp"][i], income["revenueTotal"][i])
    for i in range(3)
]
operations["payoutRatioPct"] = [
    ratio(operations["declaredDividendsTotal"][i], income["attributableProfit"][i])
    for i in range(3)
]
operations = {
    "avgTableTurnoverRateX": operations["avgTableTurnoverRateX"],
    "sameStoreTableTurnoverRateX": operations["sameStoreTableTurnoverRateX"],
    "avgSpendingPerGuestRmb": operations["avgSpendingPerGuestRmb"],
    "customerVisitsMillion": operations["customerVisitsMillion"],
    "totalHaidilaoStores": operations["totalHaidilaoStores"],
    "selfOperatedStores": operations["selfOperatedStores"],
    "franchiseStores": operations["franchiseStores"],
    "newStores": operations["newStores"],
    "reopenedStores": operations["reopenedStores"],
    "closedOrRelocatedStores": operations["closedOrRelocatedStores"],
    "otherBrandCount": operations["otherBrandCount"],
    "otherBrandStores": operations["otherBrandStores"],
    "otherRestaurantRevenue": operations["otherRestaurantRevenue"],
    "deliveryRevenue": operations["deliveryRevenue"],
    "laborAndRentRatioPct": operations["laborAndRentRatioPct"],
    "declaredDividendsTotal": operations["declaredDividendsTotal"],
    "declaredDividendPerShareHkd": operations["declaredDividendPerShareHkd"],
    "payoutRatioPct": operations["payoutRatioPct"],
    "dilutedSharesMillion": operations["dilutedSharesMillion"],
}

labels = {
    "revenueTotal": B("营业总收入", "Total revenue"),
    "revenueCoreRestaurants": B("海底捞主品牌餐厅经营收入", "Haidilao core restaurant revenue"),
    "revenueDeliveryAndOther": B("外卖、其他餐厅、调味品、加盟及其他收入", "Delivery, other restaurants, condiments, franchise and other revenue"),
    "costOfSales": B("原材料及易耗品成本（食材毛利口径）", "Raw materials and consumables (food-cost gross-profit basis)"),
    "grossProfit": B("食材毛利（收入减原材料及易耗品）", "Food-cost gross profit (revenue less raw materials and consumables)"),
    "grossMarginPct": B("食材毛利率", "Food-cost gross margin"),
    "employeeCosts": B("员工成本", "Employee costs"),
    "propertyRentalsAndRelatedExp": B("物业租金及相关开支", "Property rentals and related expenses"),
    "depreciationPPE": B("物业厂房及设备折旧", "Depreciation of property, plant and equipment"),
    "depreciationROUAssets_IFRS16": B("IFRS 16 使用权资产折旧", "IFRS 16 right-of-use asset depreciation"),
    "amortizationIntangibles": B("其他无形资产摊销", "Amortisation of other intangible assets"),
    "depreciationAndAmortization": B("折旧及摊销合计", "Total depreciation and amortisation"),
    "impairmentLossesPPEAndROU": B("PPE＋ROU 减值净损失／（拨回）", "Net PPE and ROU impairment losses / (reversals)"),
    "operatingProfitEBIT": B("经营利润 EBIT（除税前利润＋财务成本）", "Operating profit EBIT (profit before tax plus finance costs)"),
    "operatingMarginPct": B("经营利润率", "Operating margin"),
    "profitBeforeTax": B("除税前利润", "Profit before tax"),
    "financeCosts": B("财务成本", "Finance costs"),
    "incomeTaxExpense": B("所得税开支", "Income tax expense"),
    "netProfitIFRS": B("IFRS 年内净利润", "IFRS profit for the year"),
    "attributableProfit": B("归母净利润", "Profit attributable to owners"),
    "minorityInterestProfit": B("非控股权益应占利润／（亏损）", "Profit / (loss) attributable to non-controlling interests"),
    "cashAndEquivalents": B("现金及现金等价物", "Cash and cash equivalents"),
    "bankDepositsOverThreeMonths": B("原到期日超过三个月的银行存款（不重复计入现金）", "Bank deposits with original maturity over three months (excluded from cash)"),
    "otherDebtFinancialAssets": B("存款证、票据、结构性存款及其他债务工具", "Certificates of deposit, notes, structured deposits and other debt instruments"),
    "fvtplFinancialAssets": B("按公允价值计入损益的金融资产", "Financial assets at FVTPL"),
    "fvtociListedEquitySecurities": B("按公允价值计入其他全面收益的上市股本证券", "Listed equity securities at FVTOCI"),
    "termDepositsAndShortTermInvestments": B("广义定期存款及金融投资", "Broad term deposits and financial investments"),
    "bankAndOtherBorrowings": B("银行及其他借款", "Bank and other borrowings"),
    "bondsPayable": B("长期债券（流动＋非流动）", "Long-term bonds (current plus non-current)"),
    "bankBorrowingsTotal": B("计息借款及债券总额", "Total interest-bearing borrowings and bonds"),
    "leaseLiabilitiesTotal_IFRS16": B("IFRS 16 租赁负债总额", "Total IFRS 16 lease liabilities"),
    "tradeReceivables": B("贸易应收款项净额", "Net trade receivables"),
    "inventoryNet": B("存货", "Inventories"),
    "rightOfUseAssets_IFRS16": B("IFRS 16 使用权资产", "IFRS 16 right-of-use assets"),
    "tradePayables": B("贸易应付款项", "Trade payables"),
    "totalEquity": B("总权益", "Total equity"),
    "operatingCashFlow_IFRS": B("IFRS 经营活动现金流净额", "IFRS net operating cash flow"),
    "capexPPE": B("购置物业厂房及设备", "Purchases of property, plant and equipment"),
    "capexIntangibles": B("购置其他无形资产", "Purchases of other intangible assets"),
    "leasePrincipalAndInterestPaid_IFRS16": B("偿还租赁负债本金及利息", "Lease liability principal and interest paid"),
    "leaseAdjustedOCF": B("租赁还原后经营现金流", "Lease-adjusted operating cash flow"),
    "freeCashFlow_LeaseAdjusted": B("租赁还原后自由现金流", "Lease-adjusted free cash flow"),
    "dividendsPaid": B("现金流量表实际股息付款", "Dividends paid per cash flow statement"),
    "shareBuybacks": B("股份回购现金付款", "Cash paid for share buybacks"),
    "avgTableTurnoverRateX": B("自营海底捞餐厅平均翻台率（次／天）", "Average table turnover at self-operated Haidilao restaurants (times/day)"),
    "sameStoreTableTurnoverRateX": B("同店平均翻台率（次／天）", "Same-store average table turnover (times/day)"),
    "avgSpendingPerGuestRmb": B("自营餐厅顾客人均消费（人民币元）", "Average spending per guest at self-operated restaurants (RMB)"),
    "customerVisitsMillion": B("顾客人次（百万；FY2023 为超过）", "Customer visits (million; FY2023 exceeds stated figure)"),
    "totalHaidilaoStores": B("海底捞餐厅总数（自营＋加盟）", "Total Haidilao restaurants (self-operated plus franchised)"),
    "selfOperatedStores": B("自营海底捞餐厅数", "Self-operated Haidilao restaurants"),
    "franchiseStores": B("加盟海底捞餐厅数", "Franchised Haidilao restaurants"),
    "newStores": B("年内新开餐厅数（自营＋加盟）", "New restaurants opened (self-operated plus franchised)"),
    "reopenedStores": B("年内硬骨头重开餐厅数", "Restaurants reopened under Hard Bone plan"),
    "closedOrRelocatedStores": B("年内关闭或搬迁餐厅数", "Restaurants closed or relocated"),
    "otherBrandCount": B("其他餐饮副牌品牌数", "Other restaurant brand count"),
    "otherBrandStores": B("其他／红石榴副牌门店数", "Other / Pomegranate Plan brand stores"),
    "otherRestaurantRevenue": B("其他餐厅经营收入", "Other restaurant operation revenue"),
    "deliveryRevenue": B("外卖业务收入", "Delivery business revenue"),
    "laborAndRentRatioPct": B("人工＋门店租金刚性费用率", "Labor and store-rent rigidity ratio"),
    "declaredDividendsTotal": B("归属财年股息总额（批准日人民币等值）", "Dividends attributable to fiscal year (approval-date RMB equivalent)"),
    "declaredDividendPerShareHkd": B("归属财年每股股息（港元）", "Dividend per share attributable to fiscal year (HKD)"),
    "payoutRatioPct": B("宣派派息率（批准日口径）", "Declared payout ratio (approval-date basis)"),
    "dilutedSharesMillion": B("加权平均摊薄股数（百万股）", "Weighted-average diluted shares (million)"),
}

source_pages = {
    "FY2023": {
        "incomeStatement": "FY2024 年报 FY2023 比较列，印刷 pp.141–142；附注 5–11，pp.187–210",
        "balanceSheet": "FY2024 年报 FY2023 比较列，印刷 pp.143–145；附注 17、21–31，pp.210–231",
        "cashFlow": "FY2024 年报 FY2023 比较列，印刷 pp.148–150；附注 9、17，pp.195、210–211",
        "operationalKPIs": "FY2023 年报及全年业绩公告，印刷 pp.15–25；FY2024 中期报告附注 10，p.65",
    },
    "FY2024": {
        "incomeStatement": "FY2025 年报 FY2024 比较列，印刷 pp.151–152；附注 5–11，pp.199–210",
        "balanceSheet": "FY2025 年报 FY2024 比较列，印刷 pp.153–155；附注 17、21–31，pp.222–243",
        "cashFlow": "FY2025 年报 FY2024 比较列，印刷 pp.158–160；附注 9、17，pp.207、222–223",
        "operationalKPIs": "FY2024 经审计全年业绩公告 pp.2–9、34；FY2025 年报股息附注 pp.215–216",
    },
    "FY2025": {
        "incomeStatement": "FY2025 年报，印刷 pp.151–152；附注 5–11，pp.199–210",
        "balanceSheet": "FY2025 年报，印刷 pp.153–155；附注 17、21–31，pp.222–243",
        "cashFlow": "FY2025 年报，印刷 pp.158–160；附注 9、17，pp.207、222–223",
        "operationalKPIs": "FY2025 年报，印刷 pp.17–27、156、215–217；2026 中期业绩公告附注 9，pp.24–25",
    },
}
source_pages_en = {
    "FY2023": {
        "incomeStatement": "FY2024 Annual Report FY2023 comparatives, printed pp.141–142; Notes 5–11, pp.187–210",
        "balanceSheet": "FY2024 Annual Report FY2023 comparatives, printed pp.143–145; Notes 17 and 21–31, pp.210–231",
        "cashFlow": "FY2024 Annual Report FY2023 comparatives, printed pp.148–150; Notes 9 and 17, pp.195 and 210–211",
        "operationalKPIs": "FY2023 Annual Report and results announcement, printed pp.15–25; FY2024 Interim Report Note 10, p.65",
    },
    "FY2024": {
        "incomeStatement": "FY2025 Annual Report FY2024 comparatives, printed pp.151–152; Notes 5–11, pp.199–210",
        "balanceSheet": "FY2025 Annual Report FY2024 comparatives, printed pp.153–155; Notes 17 and 21–31, pp.222–243",
        "cashFlow": "FY2025 Annual Report FY2024 comparatives, printed pp.158–160; Notes 9 and 17, pp.207 and 222–223",
        "operationalKPIs": "FY2024 audited annual results announcement pp.2–9 and 34; FY2025 Annual Report dividend notes, pp.215–216",
    },
    "FY2025": {
        "incomeStatement": "FY2025 Annual Report, printed pp.151–152; Notes 5–11, pp.199–210",
        "balanceSheet": "FY2025 Annual Report, printed pp.153–155; Notes 17 and 21–31, pp.222–243",
        "cashFlow": "FY2025 Annual Report, printed pp.158–160; Notes 9 and 17, pp.207 and 222–223",
        "operationalKPIs": "FY2025 Annual Report, printed pp.17–27, 156 and 215–217; 2026 interim results Note 9, pp.24–25",
    },
}


def source_for(section, key, year_index):
    year = YEARS[year_index]
    zh = source_pages[year][section]
    en = source_pages_en[year][section]
    if section == "incomeStatement" and key in {"depreciationPPE", "depreciationROUAssets_IFRS16", "amortizationIntangibles", "depreciationAndAmortization", "impairmentLossesPPEAndROU"}:
        zh += "；折旧摊销及减值取附注 8、11"
        en += "; depreciation, amortisation and impairment from Notes 8 and 11"
    if section == "operationalKPIs" and key in {"declaredDividendsTotal", "declaredDividendPerShareHkd", "payoutRatioPct"}:
        zh += "；主序列采用后续股东会批准日人民币等值，非现金实际付款"
        en += "; primary series uses subsequent shareholder-approval-date RMB equivalents, not cash payment timing"
    if section == "operationalKPIs" and key == "dilutedSharesMillion":
        zh += "；每股收益附注 15，三年无潜在摊薄普通股"
        en += "; EPS Note 15, with no potentially dilutive ordinary shares in all three years"
    if key in {"grossProfit", "grossMarginPct", "operatingMarginPct", "revenueDeliveryAndOther", "termDepositsAndShortTermInvestments", "bankBorrowingsTotal", "leaseAdjustedOCF", "freeCashFlow_LeaseAdjusted", "laborAndRentRatioPct", "payoutRatioPct"}:
        zh += "；本字段按披露原数及入库百万元口径复算，四舍五入差不超过 RMB0.1m"
        en += "; derived from disclosed inputs in RMB million, with rounding differences no greater than RMB0.1m"
    if key == "shareBuybacks" and year == "FY2023":
        zh = "FY2023 年报董事会报告印刷 p.122、综合权益变动表 pp.282–283、现金流量表 p.286：除优先票据赎回外无上市证券购买、赎回或出售，股份回购及现金付款为零"
        en = "FY2023 Annual Report Directors' Report printed p.122, equity statement pp.282–283 and cash flow p.286: no listed-security purchase, redemption or sale other than the note redemption; share buybacks and cash paid are zero"
    return B(zh, en)


def make_field_sources(section, fields):
    return {key: [source_for(section, key, i) for i in range(3)] for key in fields}


def compute_dcf(assumptions):
    base_revenue = income["revenueTotal"][-1]
    base_margin = income["operatingMarginPct"][-1]
    growth = assumptions["revenueCagr5YrBasePct"] / 100
    wacc = assumptions["waccBasePct"] / 100
    terminal_growth = assumptions["terminalGrowthPct"] / 100
    previous_revenue = base_revenue
    pv_fcff_total = 0.0
    last_fcff = None
    last_df = None
    for year in range(1, assumptions["projectionYears"] + 1):
        revenue = base_revenue * (1 + growth) ** year
        margin = base_margin + (assumptions["ebitMarginTargetPct"] - base_margin) * year / assumptions["projectionYears"]
        ebit = revenue * margin / 100
        nopat = ebit * (1 - assumptions["effectiveTaxRatePct"] / 100)
        da = revenue * assumptions["daPctOfRevenue"] / 100
        capex = revenue * assumptions["capexPctOfRevenue"] / 100
        nwc_change = (revenue - previous_revenue) * assumptions["nwcChangePctOfRevenueDelta"] / 100
        last_fcff = nopat + da - capex - nwc_change
        last_df = 1 / (1 + wacc) ** year
        pv_fcff_total += last_fcff * last_df
        previous_revenue = revenue
    terminal_value = last_fcff * (1 + terminal_growth) / (wacc - terminal_growth)
    enterprise_value = pv_fcff_total + terminal_value * last_df
    net_cash = (balance["cashAndEquivalents"][-1] + balance["termDepositsAndShortTermInvestments"][-1]
                - balance["bankBorrowingsTotal"][-1] - balance["leaseLiabilitiesTotal_IFRS16"][-1])
    equity_value = enterprise_value + net_cash
    per_share_hkd = equity_value / DILUTED_SHARES_LATEST * FX_RATE
    return {
        "enterpriseValueRmbMillion": r1(enterprise_value),
        "netCashRmbMillion": r1(net_cash),
        "equityValueRmbMillion": r1(equity_value),
        "perShareHkd": r2(per_share_hkd),
        "referenceSharePriceHkd": REFERENCE_PRICE,
        "upsideDownsidePct": r1((per_share_hkd / REFERENCE_PRICE - 1) * 100),
    }


assumptions = {
    "projectionYears": 5,
    "revenueCagr5YrBasePct": 4.0,
    "grossMarginTargetPct": income["grossMarginPct"][-1],
    "ebitMarginTargetPct": 13.0,
    "effectiveTaxRatePct": 27.0,
    "capexPctOfRevenue": 4.0,
    "daPctOfRevenue": 5.5,
    "nwcChangePctOfRevenueDelta": 0.0,
    "waccBasePct": 9.5,
    "terminalGrowthPct": 2.0,
    "comparableMultiples": {
        "peers": ["Yum China (9987.HK)", "Jiumaojiu (9922.HK)", "Super Hi (9658.HK)", "Darden Restaurants (DRI)"],
        "targetPERange": [12, 18],
        "targetEvEbitdaRange": [6, 10],
    },
}
base_case = compute_dcf(assumptions)
assumptions["baseCaseValuation"] = base_case
assumptions["rationale"] = B(
    f"基准情景以 FY2025 收入 RMB{income['revenueTotal'][-1]:,.1f}m 为基数，收入五年 CAGR 4.0%，低于外卖与副牌早期增速，避免把第二曲线直接资本化；EBIT 率由 {income['operatingMarginPct'][-1]:.1f}% 线性回归 13.0%，反映翻台率回落、主题店改造和多品牌投入。CapEx／收入 4.0% 接近 FY2025 实际，D&A／收入 5.5% 含 ROU 折旧；NWC 增量设为零，不永久资本化供应商融资。WACC 9.5%、永续增长 2.0%。按五年年末折现、净现金 RMB{base_case['netCashRmbMillion']:,.1f}m、摊薄股数 {DILUTED_SHARES_LATEST:,.2f}m 及 RMB→HKD {FX_RATE:.6f}，得每股 HK${base_case['perShareHkd']:.2f}，相对 2026-12-11 收盘价 HK${REFERENCE_PRICE:.2f} 为 {base_case['upsideDownsidePct']:+.1f}%。广义净现金含私募基金等非现金等价金融资产，未作流动性折价；审慎估值应另做折价与翻台率下行情景。本结果仅为研究复算，不构成投资建议。",
    f"The base case starts from FY2025 revenue of RMB{income['revenueTotal'][-1]:,.1f}m and applies a 4.0% five-year CAGR, deliberately below early delivery and new-brand growth. EBIT margin fades linearly from {income['operatingMarginPct'][-1]:.1f}% to 13.0% for lower turnover, themed-store upgrades and multi-brand investment. CapEx/revenue of 4.0% is close to FY2025 actual, D&A/revenue of 5.5% includes ROU depreciation, and incremental NWC is zero so supplier financing is not permanently capitalised. With 9.5% WACC, 2.0% terminal growth, year-end discounting, net cash of RMB{base_case['netCashRmbMillion']:,.1f}m, {DILUTED_SHARES_LATEST:,.2f}m diluted shares and RMB/HKD conversion at {FX_RATE:.6f}, value is HK${base_case['perShareHkd']:.2f} per share, {base_case['upsideDownsidePct']:+.1f}% versus the HK${REFERENCE_PRICE:.2f} close on 11 December 2026. Broad net cash includes non-cash-equivalent assets such as private funds without a liquidity haircut; downside cases should apply haircuts and weaker turnover. This is a research calculation, not investment advice."
)

revenue_yoy = ratio(income["revenueTotal"][-1] - income["revenueTotal"][-2], income["revenueTotal"][-2])
net_margin_latest = ratio(income["netProfitIFRS"][-1], income["revenueTotal"][-1])
meta = {
    "schemaVersion": "2.0",
    "ticker": "6862.HK",
    "name": B("海底捞", "Haidilao International"),
    "sector": B("可选消费 · 连锁餐饮零售", "Consumer Discretionary · Chain Dining Retail"),
    "tagline": B("翻台率经营杠杆 × 啄木鸟止血 × 高派息现金牛", "Turnover operating leverage × Woodpecker repair × high-payout cash generation"),
    "moatSection": {
        "nav": B("单店经济与杠杆", "Unit Economics"),
        "title": B("火锅巨头的翻台率自救与第二曲线边界", "Turnover-led Repair and the Limits of New Growth Curves"),
        "note": B("门店数、翻台率与客单价决定收入，但人工、折旧与多年租约决定利润弹性；IFRS 16 租金还原后，才看得见真实现金牛。", "Stores, turnover and spending drive revenue, while labor, depreciation and multi-year leases drive profit elasticity. True cash generation emerges only after reversing IFRS 16 rent presentation."),
    },
    "accountingStandard": "IFRS",
    "reportingCurrency": "RMB",
    "tradingCurrency": "HKD",
    "fxRateRmbToHkd": FX_RATE,
    "unit": "RMB_Million",
    "unitLabel": B("百万元人民币", "RMB Million"),
    "fiscalYears": YEARS,
    "overviewKpis": [
        {
            "label": B("营业总收入与同比", "Revenue and YoY"),
            "displayValue": B(f"RMB {income['revenueTotal'][-1]:,.1f}m｜同比 {revenue_yoy:+.1f}%", f"RMB {income['revenueTotal'][-1]:,.1f}m | YoY {revenue_yoy:+.1f}%"),
            "note": B("FY2025 总收入仅增 1.1%，主品牌餐厅收入同比下降，增长主要由外卖及其他餐厅贡献。", "FY2025 revenue grew only 1.1%; core restaurant revenue declined while delivery and other restaurants drove growth."),
        },
        {
            "label": B("平均翻台率与客单价", "Table Turnover and Spending"),
            "displayValue": B(f"{operations['avgTableTurnoverRateX'][-1]:.1f} 次／天｜RMB {operations['avgSpendingPerGuestRmb'][-1]:.1f}／位", f"{operations['avgTableTurnoverRateX'][-1]:.1f}x/day | RMB {operations['avgSpendingPerGuestRmb'][-1]:.1f}/guest"),
            "note": B("翻台率由 4.1 回落至 3.9；客单价微升 0.2 元，并未以明显降价换量。", "Turnover fell from 4.1 to 3.9; spending per guest edged up RMB0.2, so the latest year was not a simple price-for-volume trade."),
        },
        {
            "label": B("IFRS 净利润与净利率", "IFRS Net Profit and Margin"),
            "displayValue": B(f"RMB {income['netProfitIFRS'][-1]:,.1f}m｜{net_margin_latest:.1f}%", f"RMB {income['netProfitIFRS'][-1]:,.1f}m | {net_margin_latest:.1f}%"),
            "note": B("归母净利润 RMB4,049.8m；利润回落体现收入结构与刚性成本压力。", "Attributable profit was RMB4,049.8m; lower profit reflects revenue mix and rigid costs."),
        },
        {
            "label": B("租赁还原 OCF／FCF 与派息", "Lease-adjusted OCF / FCF and Payout"),
            "displayValue": B(f"RMB {cash_flow['leaseAdjustedOCF'][-1]:,.1f}m／{cash_flow['freeCashFlow_LeaseAdjusted'][-1]:,.1f}m｜{operations['payoutRatioPct'][-1]:.1f}%", f"RMB {cash_flow['leaseAdjustedOCF'][-1]:,.1f}m / {cash_flow['freeCashFlow_LeaseAdjusted'][-1]:,.1f}m | {operations['payoutRatioPct'][-1]:.1f}%"),
            "note": B("派息率降至 86.0% 仍为黄灯；FY2025 实际股息付款高于当年租赁还原 FCF。", "Payout fell to 86.0% but remains yellow; FY2025 cash dividends exceeded lease-adjusted FCF."),
        },
    ],
    "latestMarketSnapshot": {
        "dilutedSharesMillion": DILUTED_SHARES_LATEST,
        "referenceSharePriceHkd": REFERENCE_PRICE,
        "source": B(
            "股价 HK$9.99 为 2026-12-11 港股收盘，MarketWatch 延迟报价并由 Wind 交叉核对；摊薄股数取 FY2025 年报附注 15 加权平均 5,415.080 百万股；RMB→HKD 1.169399 取 Open FX 2026-12-13 00:02:32 UTC。",
            "HK$9.99 is the 11 December 2026 Hong Kong close from MarketWatch, cross-checked with Wind; diluted shares are the FY2025 Annual Report Note 15 weighted average of 5,415.080 million; RMB/HKD 1.169399 is from Open FX at 00:02:32 UTC on 13 December 2026."
        ),
    },
    "auditTrail": {
        "reportPath": "../research/raw-notes/haidilao_dining_and_audit_report.md",
        "jsonPath": "../data/companies/6862.HK.json",
        "validatorPath": "../research/scripts/validate_haidilao.py",
    },
}

behavioral_moat = [
    {
        "title": B("单店经济铁三角：门店数 × 翻台率 × 客单价", "Unit-economics Triangle: Stores × Turnover × Spending"),
        "psychologyLogic": B(
            "火锅是强场景、强服务的即时消费。门店一开，员工、PPE 折旧与商场租约已在短期内相对固定；翻台率就像产能利用率。多翻一桌在扣除食材后形成贡献，用于摊薄固定成本，但额外服务人工、水电与变动租金意味着它并非全部变成净利润。FY2024 翻台率由 3.8 升至 4.1、客单价由 RMB99.1 降至 RMB97.5，体现以价换量；FY2025 翻台率回落至 3.9，客单价微升至 RMB97.7，说明流量压力不能简单归因于价格。",
            "Hot pot is immediate, service-heavy consumption. Once a store opens, labor, PPE depreciation and mall leases are largely fixed in the short run, making turnover the capacity-utilisation gauge. An extra table turn contributes after food cost and spreads fixed costs, but incremental service labor, utilities and variable rent mean not all of it becomes net profit. In FY2024 turnover rose from 3.8 to 4.1 while spending fell from RMB99.1 to RMB97.5, showing price-for-volume. In FY2025 turnover fell to 3.9 while spending edged up to RMB97.7, so traffic pressure cannot be explained by price alone."
        ),
        "financialImpact": B(
            f"FY2025 主品牌餐厅收入 RMB{income['revenueCoreRestaurants'][-1]:,.1f}m，同比下降约 7.1%；集团 EBIT 率由 {income['operatingMarginPct'][-2]:.1f}% 降至 {income['operatingMarginPct'][-1]:.1f}%。静态敏感度假设门店数、营业天数、客单价和成本结构不变，翻台率每变动 ±0.2 次／天，主品牌收入约变动 ±RMB{income['revenueCoreRestaurants'][-1] * 0.2 / operations['avgTableTurnoverRateX'][-1]:,.1f}m；按食材毛利率 {income['grossMarginPct'][-1]:.1f}% 计算，食材后贡献约 ±RMB{income['revenueCoreRestaurants'][-1] * 0.2 / operations['avgTableTurnoverRateX'][-1] * income['grossMarginPct'][-1] / 100:,.1f}m。这是未扣增量人工、水电、租金和税的上限式敏感度，不是盈利预测。",
            f"FY2025 core restaurant revenue was RMB{income['revenueCoreRestaurants'][-1]:,.1f}m, down about 7.1%, while group EBIT margin fell from {income['operatingMarginPct'][-2]:.1f}% to {income['operatingMarginPct'][-1]:.1f}%. Holding stores, days, guest spending and cost structure constant, ±0.2 daily table turns implies roughly ±RMB{income['revenueCoreRestaurants'][-1] * 0.2 / operations['avgTableTurnoverRateX'][-1]:,.1f}m core revenue. At the {income['grossMarginPct'][-1]:.1f}% food-cost gross margin, post-food contribution is about ±RMB{income['revenueCoreRestaurants'][-1] * 0.2 / operations['avgTableTurnoverRateX'][-1] * income['grossMarginPct'][-1] / 100:,.1f}m. This upper-bound sensitivity excludes incremental labor, utilities, rent and tax and is not an earnings forecast."
        ),
        "source": B("FY2023–FY2025 年报经营回顾及附注 5、8；FY2025 年报印刷 pp.17–24、151–152、199、206。", "FY2023–FY2025 Annual Report operating reviews and Notes 5 and 8; FY2025 Annual Report printed pp.17–24, 151–152, 199 and 206."),
    },
    {
        "title": B("啄木鸟 → 硬骨头 → 加盟与红石榴：止血后的边界", "Woodpecker to Hard Bone, Franchising and Pomegranate: Life after Repair"),
        "psychologyLogic": B(
            "2021 年盲目扩店后，啄木鸟计划先把持续亏损变成一次性闭店与减值代价，换取未来经营止血；硬骨头计划只重开经重新评估的门店。加盟把部分资本开支和经营风险转给加盟商，但增加食品安全、服务一致性与品牌控制难题。红石榴计划提供多品牌期权，却不等于第二曲线已经验证：其他餐厅经营收入还包含露营火锅、企业火锅等场景，不能全部归为独立副牌。",
            "After aggressive 2021 expansion, the Woodpecker Plan converted ongoing losses into one-off closure and impairment costs to stop future bleeding; Hard Bone reopened only reassessed sites. Franchising shifts some capital and operating risk to franchisees but adds food-safety, service-consistency and brand-control challenges. Pomegranate creates a multi-brand option, not a proven second curve: other restaurant revenue also includes camping and corporate hot pot formats and cannot all be assigned to stand-alone sub-brands."
        ),
        "financialImpact": B(
            "FY2025 海底捞总门店 1,383 家，其中加盟 79 家；自营店由 1,355 降至 1,304，年内 45 家自营转加盟。副牌由 11 个／74 家增至 20 个／207 家，其他餐厅收入由 RMB483.3m 升至 RMB1,520.6m，但仅占总收入约 3.5%。FY2025 PPE＋ROU 净减值仅 RMB19.4m，占 EBIT 0.3%，说明旧店减值得以控制；与此同时 CapEx 升至 RMB1,672.6m，需警惕多品牌试错重新抬高资本强度。",
            "FY2025 ended with 1,383 Haidilao restaurants, including 79 franchised outlets. Self-operated stores fell from 1,355 to 1,304, with 45 conversions. Other brands expanded from 11 brands/74 stores to 20/207, and other restaurant revenue rose from RMB483.3m to RMB1,520.6m, still only about 3.5% of total revenue. FY2025 net PPE+ROU impairment was just RMB19.4m, or 0.3% of EBIT, indicating contained legacy-store impairment; however, CapEx rose to RMB1,672.6m, so multi-brand experimentation may raise capital intensity again."
        ),
        "source": B("2021-11-05 啄木鸟公告 pp.1–2；2022 中期业绩公告 p.2；2024-03-04 加盟公告 pp.1–2；FY2025 年报印刷 pp.17–24、206、210。", "Woodpecker announcement dated 5 November 2021, pp.1–2; 2022 interim results p.2; franchise announcement dated 4 March 2024, pp.1–2; FY2025 Annual Report printed pp.17–24, 206 and 210."),
    },
    {
        "title": B("现款现货与供应商账期：高派息必须过租赁现金流这一关", "Immediate Receipts and Supplier Terms: Dividends Must Survive Lease-adjusted Cash Flow"),
        "psychologyLogic": B(
            "到店消费即时收现、食材高频周转和供应商账期天然压低营运资金；但 IFRS 16 把大部分门店租金付款移到融资活动，使报表 OCF 看起来比餐厅真实现金创造更高。扩店放缓后，维护型 CapEx 下降可释放现金，高派息是成熟现金牛的选择，也可能反映主品牌增长机会减少。",
            "Immediate customer receipts, fast food inventory turnover and supplier terms naturally depress working capital. IFRS 16, however, moves much store-rent payment into financing and makes reported OCF look stronger than underlying restaurant cash generation. Slower expansion and maintenance-level CapEx release cash; high dividends fit a mature cash cow but may also signal fewer core-brand reinvestment opportunities."
        ),
        "financialImpact": B(
            f"FY2025 报表 OCF RMB{cash_flow['operatingCashFlow_IFRS'][-1]:,.1f}m，扣除租赁本金及利息 RMB{cash_flow['leasePrincipalAndInterestPaid_IFRS16'][-1]:,.1f}m 后为 RMB{cash_flow['leaseAdjustedOCF'][-1]:,.1f}m；再扣 PPE 与无形 CapEx 后 FCF 为 RMB{cash_flow['freeCashFlow_LeaseAdjusted'][-1]:,.1f}m。批准日口径年度股息 RMB{operations['declaredDividendsTotal'][-1]:,.1f}m、派息率 {operations['payoutRatioPct'][-1]:.1f}%，而现金流量表实际派息 RMB{cash_flow['dividendsPaid'][-1]:,.1f}m 已高于当年 FCF。高派息由存量净现金缓冲，但不能无限超过内生 FCF。",
            f"FY2025 reported OCF was RMB{cash_flow['operatingCashFlow_IFRS'][-1]:,.1f}m; after RMB{cash_flow['leasePrincipalAndInterestPaid_IFRS16'][-1]:,.1f}m of lease principal and interest, lease-adjusted OCF was RMB{cash_flow['leaseAdjustedOCF'][-1]:,.1f}m. After PPE and intangible CapEx, FCF was RMB{cash_flow['freeCashFlow_LeaseAdjusted'][-1]:,.1f}m. Approval-date dividends attributable to the year were RMB{operations['declaredDividendsTotal'][-1]:,.1f}m with an {operations['payoutRatioPct'][-1]:.1f}% payout ratio, while actual cash dividends of RMB{cash_flow['dividendsPaid'][-1]:,.1f}m exceeded annual FCF. Existing net cash provides a buffer, but distributions cannot indefinitely exceed internally generated FCF."
        ),
        "source": B("FY2025 年报综合现金流量表印刷 pp.158–160、附注 17 pp.222–223、附注 14 pp.215–216；2026 中期业绩公告附注 9 pp.24–25。", "FY2025 Annual Report cash flow statement printed pp.158–160, Note 17 pp.222–223 and Note 14 pp.215–216; 2026 interim results Note 9, pp.24–25."),
    },
]


def forensic(check_id, name, formula, direction, unit, values, green, yellow, metrics, calculation, commentary, source):
    return {
        "id": check_id,
        "name": name,
        "formula": formula,
        "direction": direction,
        "unit": unit,
        "valuesByYear": values,
        "latestValue": values[-1],
        "thresholds": {"green": green, "yellow": yellow},
        "status": status_for(values[-1], direction, green, yellow),
        "metrics": metrics,
        "calculation": calculation,
        "cpaCommentary": commentary,
        "source": source,
    }


cash_quality_values = [r2(cash_flow["leaseAdjustedOCF"][i] / income["netProfitIFRS"][i]) for i in range(3)]
impairment_values = [ratio(income["impairmentLossesPPEAndROU"][i], income["operatingProfitEBIT"][i]) for i in range(3)]
lease_leverage_values = [r2(balance["leaseLiabilitiesTotal_IFRS16"][i] / income["operatingProfitEBIT"][i]) for i in range(3)]
forensics = [
    forensic(
        "hdl_lease_adjusted_cash_quality",
        B("IFRS 16 租金还原后真实现金含金量", "Lease-adjusted Cash Earnings Quality"),
        "(operatingCashFlow_IFRS - leasePrincipalAndInterestPaid_IFRS16) / netProfitIFRS",
        "higher", "x", cash_quality_values, 1.0, 0.75,
        {"operatingCashFlow_IFRS": cash_flow["operatingCashFlow_IFRS"], "leasePrincipalAndInterestPaid_IFRS16": cash_flow["leasePrincipalAndInterestPaid_IFRS16"], "netProfitIFRS": income["netProfitIFRS"]},
        B(f"FY2025：(RMB{cash_flow['operatingCashFlow_IFRS'][-1]:,.1f}m − RMB{cash_flow['leasePrincipalAndInterestPaid_IFRS16'][-1]:,.1f}m) ÷ RMB{income['netProfitIFRS'][-1]:,.1f}m = {cash_quality_values[-1]:.2f}x。", f"FY2025: (RMB{cash_flow['operatingCashFlow_IFRS'][-1]:,.1f}m − RMB{cash_flow['leasePrincipalAndInterestPaid_IFRS16'][-1]:,.1f}m) ÷ RMB{income['netProfitIFRS'][-1]:,.1f}m = {cash_quality_values[-1]:.2f}x."),
        B("高于 1.0x 表示扣除租赁负债现金付款后，现金利润仍覆盖 IFRS 净利润；但比率由 FY2023 高位下降，且现金转化并不等于可全额分红，还须扣 CapEx。压力测试应同步下调翻台率并维持租赁现金付款刚性。", "Above 1.0x means cash earnings after lease-liability payments cover IFRS profit. The ratio has declined from FY2023, and cash conversion does not make the whole amount distributable because CapEx remains. Stress tests should lower turnover while keeping lease cash payments rigid."),
        B("FY2023–FY2025 综合现金流量表及附注 17；FY2025 年报印刷 pp.158–160、222–223。", "FY2023–FY2025 consolidated cash flow statements and Note 17; FY2025 Annual Report printed pp.158–160 and 222–223."),
    ),
    forensic(
        "hdl_table_turnover_health",
        B("核心翻台率生死线", "Core Table-turnover Health"),
        "avgTableTurnoverRateX",
        "higher", "x", operations["avgTableTurnoverRateX"], 3.8, 3.2,
        {"avgTableTurnoverRateX": operations["avgTableTurnoverRateX"], "sameStoreTableTurnoverRateX": operations["sameStoreTableTurnoverRateX"], "avgSpendingPerGuestRmb": operations["avgSpendingPerGuestRmb"], "totalHaidilaoStores": operations["totalHaidilaoStores"]},
        B("FY2025 平均翻台率 3.9 次／天；同店 3.9 次／天，客单价 RMB97.7，期末总门店 1,383 家。3.9 ≥ 3.8，故为绿灯。", "FY2025 average turnover was 3.9x/day; same-store turnover was 3.9x, guest spending RMB97.7 and 1,383 total restaurants. Since 3.9 ≥ 3.8, status is green."),
        B("绿灯不代表无压力：FY2025 翻台率低于 FY2024 的 4.1，顾客人次由 415.0m 降至 383.9m。同店池按各年当期披露口径使用，不能把 FY2024 的 1,222 家与 FY2025 重列的 1,135 家比较池拼接。压力测试重点为 3.8 以下的固定成本反噬。", "Green does not mean pressure is absent: FY2025 turnover fell from 4.1 and customer visits fell from 415.0m to 383.9m. Same-store cohorts use each year's contemporaneous disclosure; FY2024's 1,222-store cohort must not be spliced with FY2025's recast 1,135-store comparator. The key stress case is fixed-cost reverse leverage below 3.8x."),
        B("FY2023 年报印刷 pp.15–16、23；FY2024 全年业绩公告 pp.2、7；FY2025 年报印刷 pp.17、23–25。", "FY2023 Annual Report printed pp.15–16 and 23; FY2024 annual results pp.2 and 7; FY2025 Annual Report printed pp.17 and 23–25."),
    ),
    forensic(
        "hdl_labor_and_rent_rigidity",
        B("员工成本＋门店租金刚性费用率", "Labor and Store-rent Rigidity"),
        "(employeeCosts + depreciationROUAssets_IFRS16 + propertyRentalsAndRelatedExp) / revenueTotal * 100",
        "lower", "pct", operations["laborAndRentRatioPct"], 36.0, 42.0,
        {"employeeCosts": income["employeeCosts"], "depreciationROUAssets_IFRS16": income["depreciationROUAssets_IFRS16"], "propertyRentalsAndRelatedExp": income["propertyRentalsAndRelatedExp"], "revenueTotal": income["revenueTotal"]},
        B(f"FY2025：(RMB{income['employeeCosts'][-1]:,.1f}m＋RMB{income['depreciationROUAssets_IFRS16'][-1]:,.1f}m＋RMB{income['propertyRentalsAndRelatedExp'][-1]:,.1f}m) ÷ RMB{income['revenueTotal'][-1]:,.1f}m ×100 = {operations['laborAndRentRatioPct'][-1]:.1f}%。", f"FY2025: (RMB{income['employeeCosts'][-1]:,.1f}m + RMB{income['depreciationROUAssets_IFRS16'][-1]:,.1f}m + RMB{income['propertyRentalsAndRelatedExp'][-1]:,.1f}m) ÷ RMB{income['revenueTotal'][-1]:,.1f}m ×100 = {operations['laborAndRentRatioPct'][-1]:.1f}%."),
        B("该口径把 IFRS 16 折旧化固定租金与当期物业租金合并，避免只看租金行低估门店负担。FY2025 低于 36% 绿灯线但缓冲不足 1 个百分点；收入下滑而人工及 ROU 折旧刚性时，利润率会迅速承压。", "This combines IFRS 16 depreciation-based fixed rent with current property rentals, avoiding an understated occupancy burden from the rent line alone. FY2025 is below the 36% green threshold but with less than one percentage point of headroom; rigid labor and ROU depreciation can compress margins quickly when revenue falls."),
        B("FY2023–FY2025 年报综合损益表、附注 8；FY2025 年报印刷 pp.151–152、206。", "FY2023–FY2025 Annual Report income statements and Note 8; FY2025 Annual Report printed pp.151–152 and 206."),
    ),
    forensic(
        "hdl_store_impairment_ratio",
        B("闭店与单店资产减值侵蚀率", "Store-closure and Asset-impairment Erosion"),
        "impairmentLossesPPEAndROU / operatingProfitEBIT * 100",
        "lower", "pct", impairment_values, 3.0, 8.0,
        {"impairmentLossesPPEAndROU": income["impairmentLossesPPEAndROU"], "operatingProfitEBIT": income["operatingProfitEBIT"]},
        B(f"FY2025：PPE 减值 RMB16.3m＋ROU 减值 RMB3.1m＝RMB{income['impairmentLossesPPEAndROU'][-1]:,.1f}m；÷ EBIT RMB{income['operatingProfitEBIT'][-1]:,.1f}m ×100 = {impairment_values[-1]:.1f}%。", f"FY2025: PPE impairment RMB16.3m plus ROU impairment RMB3.1m equals RMB{income['impairmentLossesPPEAndROU'][-1]:,.1f}m; divided by EBIT of RMB{income['operatingProfitEBIT'][-1]:,.1f}m ×100 = {impairment_values[-1]:.1f}%."),
        B("FY2023 为净拨回 RMB12.1m，因此比率保留负号，不改写成减值费用。FY2025 仅 0.3% 表明历史闭店减值未明显复燃，但 85 家关闭或搬迁与 207 家副牌门店仍需跟踪租约退出成本、装修回收期及副牌资产可收回金额。", "FY2023 was a net reversal of RMB12.1m, so the ratio retains its negative sign rather than being presented as an expense. FY2025's 0.3% indicates no major recurrence of legacy closure impairment, but 85 closures or relocations and 207 sub-brand stores still require monitoring of lease-exit costs, fit-out payback and recoverable amounts."),
        B("FY2023–FY2025 年报附注 8、11；FY2025 年报印刷 pp.206、210。", "FY2023–FY2025 Annual Report Notes 8 and 11; FY2025 Annual Report printed pp.206 and 210."),
    ),
    forensic(
        "hdl_lease_leverage_rigidity",
        B("门店租约刚性杠杆", "Store-lease Rigidity Leverage"),
        "leaseLiabilitiesTotal_IFRS16 / operatingProfitEBIT",
        "lower", "x", lease_leverage_values, 1.2, 2.2,
        {"leaseLiabilitiesTotal_IFRS16": balance["leaseLiabilitiesTotal_IFRS16"], "operatingProfitEBIT": income["operatingProfitEBIT"]},
        B(f"FY2025：(流动 RMB856.8m＋非流动 RMB2,649.7m) ÷ EBIT RMB{income['operatingProfitEBIT'][-1]:,.1f}m = {lease_leverage_values[-1]:.2f}x。", f"FY2025: (current RMB856.8m + non-current RMB2,649.7m) ÷ EBIT of RMB{income['operatingProfitEBIT'][-1]:,.1f}m = {lease_leverage_values[-1]:.2f}x."),
        B("租赁负债相对 EBIT 较低且三年下降，是绿灯；但租赁付款是合同现金义务，不能因倍数低就在压力测试中同步缩减。门店关闭也不等于租赁负债立即消失，须核查解约、转租与拨备。", "Lease liabilities are low relative to EBIT and declined over three years, supporting green status. Lease payments remain contractual cash obligations and cannot be assumed to fall with sales in stress cases. Store closure does not immediately extinguish lease liabilities; terminations, subleases and provisions require review."),
        B("FY2023–FY2025 年报附注 17、31；FY2025 年报印刷 pp.153–155、222–223、243。", "FY2023–FY2025 Annual Report Notes 17 and 31; FY2025 Annual Report printed pp.153–155, 222–223 and 243."),
    ),
    forensic(
        "hdl_payout_sustainability",
        B("超高派息率与现金留存边界", "High Payout and Cash-retention Boundary"),
        "declaredDividendsTotal / attributableProfit * 100",
        "lower", "pct", operations["payoutRatioPct"], 70.0, 90.0,
        {"declaredDividendsTotal": operations["declaredDividendsTotal"], "attributableProfit": income["attributableProfit"], "dividendsPaid": cash_flow["dividendsPaid"], "freeCashFlow_LeaseAdjusted": cash_flow["freeCashFlow_LeaseAdjusted"]},
        B(f"FY2025：中期 RMB1,666.8m＋末期批准日等值 RMB1,815.8m＝RMB{operations['declaredDividendsTotal'][-1]:,.1f}m；÷ 归母净利润 RMB{income['attributableProfit'][-1]:,.1f}m ×100 = {operations['payoutRatioPct'][-1]:.1f}%。70% < {operations['payoutRatioPct'][-1]:.1f}% ≤ 90%，故为黄灯。", f"FY2025: interim RMB1,666.8m plus final approval-date equivalent RMB1,815.8m equals RMB{operations['declaredDividendsTotal'][-1]:,.1f}m; divided by attributable profit of RMB{income['attributableProfit'][-1]:,.1f}m ×100 = {operations['payoutRatioPct'][-1]:.1f}%. Since 70% < {operations['payoutRatioPct'][-1]:.1f}% ≤ 90%, status is yellow."),
        B("主序列采用后续批准日人民币等值，FY2023–FY2025 分别为 RMB4,061.5m、RMB4,459.7m、RMB3,482.6m，避免把现金付款年份错配到利润年份。FY2025 派息率由 94.7% 降至 86.0%，但年度股息仍高于租赁还原 FCF RMB2,953.5m，实际现金派息 RMB4,133.3m 更高。存量净现金可缓冲，持续超额分配会削弱副牌与门店改造安全边际。", "The primary series uses subsequent approval-date RMB equivalents: RMB4,061.5m, RMB4,459.7m and RMB3,482.6m for FY2023–FY2025, avoiding a mismatch between cash-payment and profit years. FY2025 payout fell from 94.7% to 86.0%, but annual dividends still exceeded lease-adjusted FCF of RMB2,953.5m, and actual cash dividends were higher at RMB4,133.3m. Net cash offers a buffer, but persistent distributions above FCF erode the margin of safety for new brands and store upgrades."),
        B("FY2023–FY2025 年报附注 14、15；FY2024 中期报告附注 10 p.65；2026 中期业绩公告附注 9 pp.24–25。", "FY2023–FY2025 Annual Report Notes 14 and 15; FY2024 Interim Report Note 10 p.65; 2026 interim results Note 9, pp.24–25."),
    ),
]


def make_promise(check_id, date_zh, date_en, category_zh, category_en, promise_zh, promise_en,
                 period_zh, period_en, metric_zh, metric_en, actual_zh, actual_en, status,
                 source_promise_zh, source_promise_en, source_actual_zh, source_actual_en,
                 tier, note_zh, note_en):
    return {
        "id": check_id,
        "dateOrReportMade": B(date_zh, date_en),
        "executive": B("董事会及管理层", "Board and management"),
        "category": B(category_zh, category_en),
        "promiseStatement": B(promise_zh, promise_en),
        "targetPeriod": B(period_zh, period_en),
        "targetMetric": B(metric_zh, metric_en),
        "actualResult": B(actual_zh, actual_en),
        "achievementRatioPct": None,
        "status": status,
        "sourcePromise": B(source_promise_zh, source_promise_en),
        "sourceActual": B(source_actual_zh, source_actual_en),
        "evidenceTier": tier,
        "verificationNote": B(note_zh, note_en),
        "scoringMethod": B("状态法评分，achievementRatioPct 留空；met／exceeded 计 100，partial 计 50，missed／delayed 计 0，ongoing／pending 剔除。", "Status-based scoring with achievementRatioPct blank: met/exceeded 100, partial 50, missed/delayed 0; ongoing/pending excluded."),
    }


promises = [
    make_promise(
        "woodpecker_store_closures_2021", "2021 年 11 月 5 日", "5 November 2021", "啄木鸟止血", "Woodpecker repair",
        "2021 年末前逐步关停约 300 家客流较低、经营不如预期的门店，部分可暂时休整并择机重开。", "Gradually close or suspend about 300 low-traffic, underperforming restaurants by end-2021, with some eligible for reopening.",
        "2021 年 12 月 31 日前", "By 31 December 2021", "约 300 家关停或暂停", "About 300 closures or suspensions",
        "2021 年末永久关闭 260 家、暂时停业 32 家，合计 292 家，相当于名义目标 97.3%；因目标为‘约 300 家’，判为 met。", "By year-end, 260 permanent closures and 32 temporary suspensions totalled 292, or 97.3% of the nominal target. Because the target was approximate, status is met.",
        "met",
        "2021-11-05 自愿公告 pp.1–2：https://www1.hkexnews.hk/listedco/listconews/sehk/2021/1105/2021110501209.pdf", "Voluntary announcement dated 5 November 2021, pp.1–2: https://www1.hkexnews.hk/listedco/listconews/sehk/2021/1105/2021110501209.pdf",
        "FY2021 全年业绩公告 p.3：https://www1.hkexnews.hk/listedco/listconews/sehk/2022/0323/2022032301012_c.pdf", "FY2021 annual results p.3: https://www1.hkexnews.hk/listedco/listconews/sehk/2022/0323/2022032301012_c.pdf",
        "T1", "目标为约数，因此不以 292÷300 的比率覆盖状态分。", "The target was approximate, so the 292/300 ratio does not override status scoring."
    ),
    make_promise(
        "turnover_linked_expansion_discipline", "2021 年 11 月 5 日", "5 November 2021", "扩店纪律", "Expansion discipline",
        "平均翻台率低于 4.0 次／天时，原则上不规模化开设新店。", "In principle, do not open restaurants on a large scale when average turnover is below 4.0x/day.",
        "持续有效，无固定终止日", "Open-ended", "翻台率与规模化扩店联动", "Turnover-linked large-scale expansion",
        "2022–2025 年翻台率为 3.0、3.8、4.1、3.9，新开店为 24、9、62、100 家。2023 年低翻台率仅开 9 家；2025 年回落至 3.9 而毛新开 100 家，需持续观察。", "Turnover in 2022–2025 was 3.0, 3.8, 4.1 and 3.9, with 24, 9, 62 and 100 openings. Only nine opened in low-turnover 2023; 100 opened in 2025 after turnover fell to 3.9, requiring continued monitoring.",
        "ongoing",
        "2021-11-05 自愿公告 p.2：https://www1.hkexnews.hk/listedco/listconews/sehk/2021/1105/2021110501209.pdf", "Voluntary announcement dated 5 November 2021, p.2: https://www1.hkexnews.hk/listedco/listconews/sehk/2021/1105/2021110501209.pdf",
        "FY2023 年报 pp.15–16、23；FY2024 业绩公告 pp.2、7；FY2025 年报 pp.17、25。", "FY2023 Annual Report pp.15–16 and 23; FY2024 results pp.2 and 7; FY2025 Annual Report pp.17 and 25.",
        "T1", "‘规模化’没有公开数量定义，且原则无到期日，不机械判 missed。", "Large-scale has no disclosed numerical definition and the principle has no expiry, so a mechanical missed rating is inappropriate."
    ),
    make_promise(
        "hard_bone_reopening_plan", "2022 年 8 月 30 日", "30 August 2022", "硬骨头重开", "Hard Bone reopening",
        "择机重开此前关停或暂停门店，并重新评估选址、物业、人员、面积和改善潜力。", "Selectively reopen previously closed or suspended restaurants after reassessing site, property, staffing, scale and improvement potential.",
        "2022 年起择机实施", "From 2022 when appropriate", "计划实施与选择性重开", "Implementation and selective reopening",
        "2022、2023、2024 年分别重开 48、26、2 家，累计 76 家；原计划无公开总数量目标。", "Reopenings were 48, 26 and two in 2022, 2023 and 2024, totalling 76; no aggregate numerical target was disclosed.",
        "met",
        "2022 中期业绩公告 p.2：https://www1.hkexnews.hk/listedco/listconews/sehk/2022/0830/2022083001558.pdf", "2022 interim results p.2: https://www1.hkexnews.hk/listedco/listconews/sehk/2022/0830/2022083001558.pdf",
        "FY2023 年报 p.16；FY2024 业绩公告 p.2；2022 年 48 家由中国经济网 T2 报道补充。", "FY2023 Annual Report p.16; FY2024 results p.2; 48 reopenings in 2022 corroborated by a T2 China Economic Net report.",
        "T1/T2", "只核验计划是否实施，不编造总重开完成率。", "Only implementation is verified; no aggregate completion rate is invented."
    ),
    make_promise(
        "fy2023_profitability_and_slower_expansion", "FY2023 年度经营重点", "FY2023 annual priority", "盈利与慢扩张", "Profitability and slower expansion",
        "提高在营门店盈利能力与运营效率，同时放缓餐厅网络扩张。", "Prioritise profitability and operating efficiency at existing restaurants while slowing network expansion.",
        "FY2023", "FY2023", "盈利改善与放缓开店", "Profit improvement and slower openings",
        "持续经营利润由 FY2022 RMB1,637.3m 升至 FY2023 RMB4,495.4m；全年仅新开 9 家，年末门店净增 3 家。", "Continuing-operations profit rose from RMB1,637.3m in FY2022 to RMB4,495.4m in FY2023; only nine new stores opened and the network increased by three.",
        "met",
        "FY2023 年报印刷 pp.15–16：https://www1.hkexnews.hk/listedco/listconews/sehk/2024/0425/2024042501638.pdf", "FY2023 Annual Report printed pp.15–16: https://www1.hkexnews.hk/listedco/listconews/sehk/2024/0425/2024042501638.pdf",
        "FY2023 经审计全年业绩公告 pp.1、3–4：https://www1.hkexnews.hk/listedco/listconews/sehk/2024/0326/2024032601043.pdf", "FY2023 audited annual results pp.1 and 3–4: https://www1.hkexnews.hk/listedco/listconews/sehk/2024/0326/2024032601043.pdf",
        "T1", "属于年度经营重点回顾，不是独立事前量化指引。", "This is an annual-priority review rather than independent ex-ante quantitative guidance."
    ),
    make_promise(
        "delivery_segmentation_2023", "FY2023 年报", "FY2023 Annual Report", "外卖分层", "Delivery segmentation",
        "发展欢乐宴定制宴会与下饭火锅菜一人食两条业务线。", "Develop banquet delivery and single-serving hot pot dishes as two distinct business lines.",
        "FY2023 起", "From FY2023", "两条业务线落地", "Two business lines implemented",
        "两条业务线于 2023 年落地；外卖收入 2023–2025 年为 RMB1,041.5m、RMB1,253.9m、RMB2,657.6m，2025 年末外卖网点超过 1,200 个。", "Both lines launched in 2023. Delivery revenue was RMB1,041.5m, RMB1,253.9m and RMB2,657.6m in 2023–2025, with over 1,200 delivery networks at end-2025.",
        "met",
        "FY2023 年报印刷 pp.18–19：https://www1.hkexnews.hk/listedco/listconews/sehk/2024/0425/2024042501638.pdf", "FY2023 Annual Report printed pp.18–19: https://www1.hkexnews.hk/listedco/listconews/sehk/2024/0425/2024042501638.pdf",
        "FY2024 业绩公告 p.6；FY2025 年报 pp.19、23–24。", "FY2024 results p.6; FY2025 Annual Report pp.19 and 23–24.",
        "T1", "met 仅指业务线落地，原声明未承诺上述收入或网点数量。", "Met refers only to implementation; the original statement did not promise these revenue or network outcomes."
    ),
    make_promise(
        "franchise_model_launch", "2024 年 3 月 4 日", "4 March 2024", "加盟启动", "Franchise launch",
        "以直营为主适时引入加盟，建立加盟商甄选、统一营运品质和中后台支持体系。", "Introduce franchising while remaining primarily self-operated, with franchisee screening, unified quality and central support.",
        "2024 年起", "From 2024", "加盟模式实际落地", "Franchise model implemented",
        "2024 年末 13 家加盟店，其中 3 家新开、10 家自营转加盟；2025 年末增至 79 家，年内新开 21 家、转换 45 家。", "There were 13 franchised outlets at end-2024, comprising three openings and ten conversions; the network reached 79 at end-2025, including 21 openings and 45 conversions.",
        "met",
        "2024-03-04 自愿公告 pp.1–2：https://www1.hkexnews.hk/listedco/listconews/sehk/2024/0304/2024030401724_c.pdf", "Voluntary announcement dated 4 March 2024, pp.1–2: https://www1.hkexnews.hk/listedco/listconews/sehk/2024/0304/2024030401724_c.pdf",
        "FY2024 业绩公告 pp.2、5；FY2025 年报 p.17；2024 年 10 家转换由 36 氪业绩会报道并与门店滚动勾稽。", "FY2024 results pp.2 and 5; FY2025 Annual Report p.17; ten 2024 conversions are from a 36Kr results-meeting report and reconcile to the store roll-forward.",
        "T1/T2", "启动承诺已兑现；后续扩张仍属持续战略，不虚构门店目标。", "The launch commitment was fulfilled; further expansion remains ongoing and no store target is invented."
    ),
    make_promise(
        "fy2024_new_store_guidance", "2024 年 8 月 29 日", "29 August 2024", "年度开店指引", "Annual opening guidance",
        "预计 2024 年新开门店数量实现中单位数比例增长。", "Target mid-single-digit percentage growth in new store openings for 2024.",
        "FY2024", "FY2024", "毛新开／期初门店中单位数", "Mid-single-digit gross openings/opening base",
        "全年毛新开 62 家（59 自营＋3 加盟），相对期初 1,374 家为 4.5%，另重开 2 家不计入。", "Gross openings were 62 (59 self-operated and three franchised), or 4.5% of the 1,374 opening base; two reopenings are excluded.",
        "met",
        "大华继显 2024 年中期业绩点评：https://equitiesresearch.uobkayhian.com/Research/EquitiesItem?id=4b751998-3cc2-431e-a392-e335ec42b1ba", "UOB Kay Hian 1H24 review: https://equitiesresearch.uobkayhian.com/Research/EquitiesItem?id=4b751998-3cc2-431e-a392-e335ec42b1ba",
        "FY2024 经审计全年业绩公告 p.2：https://www1.hkexnews.hk/listedco/listconews/sehk/2025/0325/2025032501303.pdf", "FY2024 audited annual results p.2: https://www1.hkexnews.hk/listedco/listconews/sehk/2025/0325/2025032501303.pdf",
        "T1/T2", "毛新开口径排除硬骨头重开，避免重复计数。", "Gross openings exclude Hard Bone reopenings to avoid double counting."
    ),
    make_promise(
        "fy2025_new_store_guidance", "2025 年 3 月 26 日", "26 March 2025", "年度开店指引", "Annual opening guidance",
        "2025 年新店（含加盟）预计以中单位数比例增加，但不把开店数量列为强考核目标。", "New stores including franchised outlets were expected to grow at a mid-single-digit rate, without a rigid store-count assessment target.",
        "FY2025", "FY2025", "含加盟毛新开／期初总门店", "Gross openings including franchise/opening total stores",
        "全年毛新开 100 家（79 自营＋21 加盟），相对期初 1,368 家为 7.3%，数值上高于中单位数指引。", "Gross openings were 100 (79 self-operated and 21 franchised), or 7.3% of the 1,368 opening base, numerically above mid-single-digit guidance.",
        "exceeded",
        "36 氪 FY2024 业绩会报道：https://www.36kr.com/p/3223850582779143；财联社：https://www.cls.cn/detail/1984672", "36Kr FY2024 results-meeting report: https://www.36kr.com/p/3223850582779143; CLS: https://www.cls.cn/detail/1984672",
        "FY2025 年报印刷 p.17：https://www1.hkexnews.hk/listedco/listconews/sehk/2026/0424/2026042401134.pdf", "FY2025 Annual Report printed p.17: https://www1.hkexnews.hk/listedco/listconews/sehk/2026/0424/2026042401134.pdf",
        "T1/T2", "exceeded 只表示开店速度高于指引，不代表经营质量更好。", "Exceeded denotes faster opening growth only, not superior operating quality."
    ),
    make_promise(
        "pomegranate_plan_multibrand", "FY2024", "FY2024", "红石榴多品牌", "Pomegranate multi-brand plan",
        "孵化更多餐饮品牌并推动服务创新，同时接受市场检验。", "Incubate more restaurant brands and service innovation while remaining subject to market validation.",
        "持续推进", "Ongoing", "品牌、门店与收入验证", "Brand, store and revenue validation",
        "2024 年末 11 个副牌、74 家；2025 年末 20 个、207 家，其他餐厅收入由 RMB483.3m 增至 RMB1,520.6m。", "The portfolio grew from 11 brands and 74 stores at end-2024 to 20 and 207 at end-2025; other restaurant revenue rose from RMB483.3m to RMB1,520.6m.",
        "ongoing",
        "FY2024 业绩公告 pp.3–4：https://www1.hkexnews.hk/listedco/listconews/sehk/2025/0325/2025032501303.pdf", "FY2024 results pp.3–4: https://www1.hkexnews.hk/listedco/listconews/sehk/2025/0325/2025032501303.pdf",
        "FY2025 年报 pp.19、22–24：https://www1.hkexnews.hk/listedco/listconews/sehk/2026/0424/2026042401134.pdf", "FY2025 Annual Report pp.19 and 22–24: https://www1.hkexnews.hk/listedco/listconews/sehk/2026/0424/2026042401134.pdf",
        "T1", "原承诺无数量目标，且其他餐厅收入并非全为独立副牌，故不判 exceeded。", "No numerical target was set and other restaurant revenue is not wholly stand-alone sub-brands, so exceeded is inappropriate."
    ),
    make_promise(
        "different_haidilao_2025_execution", "2025 年 3 月 25 日", "25 March 2025", "差异化门店", "Differentiated stores",
        "深化‘不一样的海底捞’，落地鲜切产品、主题餐厅与差异化定价。", "Deepen Different Haidilao through fresh-cut products, themed restaurants and differentiated pricing.",
        "FY2025", "FY2025", "主题店与产品部署", "Themed-store and product deployment",
        "2025 年末累计改造超过 200 家主题餐厅，推出多类鲜切产品，区域特色产品累计超过 100 种。", "By end-2025, over 200 themed restaurants had been renovated, multiple fresh-cut lines launched and regional specialty products exceeded 100 types.",
        "met",
        "FY2024 业绩公告 p.3：https://www1.hkexnews.hk/listedco/listconews/sehk/2025/0325/2025032501303.pdf", "FY2024 results p.3: https://www1.hkexnews.hk/listedco/listconews/sehk/2025/0325/2025032501303.pdf",
        "FY2025 年报印刷 p.18：https://www1.hkexnews.hk/listedco/listconews/sehk/2026/0424/2026042401134.pdf", "FY2025 Annual Report printed p.18: https://www1.hkexnews.hk/listedco/listconews/sehk/2026/0424/2026042401134.pdf",
        "T1", "核验主要可观察部署，不把实施等同于单店盈利改善。", "Observable deployment is verified; implementation is not equated with better unit profitability."
    ),
    make_promise(
        "balanced_shareholder_return_policy", "2025 年 3 月 26 日", "26 March 2025", "股东回报政策", "Shareholder-return policy",
        "满足经营及发展资本需求后给予合理回报，可通过降低派息率平衡现金开支。", "Provide reasonable returns after funding operating and development needs, potentially lowering payout to balance cash expenditure.",
        "持续有效", "Ongoing", "合理回报而非固定高派息", "Reasonable rather than fixed high payout",
        "FY2025 每股股息由 HK$0.898 降至 HK$0.722，批准日派息率由 94.7% 降至 86.0%，同期多品牌扩张加速。", "FY2025 DPS fell from HK$0.898 to HK$0.722 and approval-date payout fell from 94.7% to 86.0% as multi-brand expansion accelerated.",
        "ongoing",
        "36 氪业绩会管理层分红政策引述：https://www.36kr.com/p/3223850582779143", "36Kr report quoting management's dividend policy: https://www.36kr.com/p/3223850582779143",
        "FY2025 年报附注 14 pp.215–216；2026 中期业绩公告附注 9 pp.24–25。", "FY2025 Annual Report Note 14, pp.215–216; 2026 interim results Note 9, pp.24–25.",
        "T1/T2", "方向与政策一致，但数据不能证明派息下降的唯一原因。", "The direction is consistent with policy, but the figures do not prove the sole cause of lower payout."
    ),
    make_promise(
        "ai_systems_and_intelligent_middle_office", "2025 年 3 月 25 日", "25 March 2025", "数字化与 AI", "Digitalisation and AI",
        "在 AI 赋能下对现有工作系统进行全面升级。", "Comprehensively upgrade existing working systems through AI enablement.",
        "持续推进", "Ongoing", "智能中台及系统升级", "Intelligent middle office and system upgrades",
        "2025 年初步实现自动排班、智能要货和精准库存管理，并建立选址、营销及供应链支持；年报仍承诺持续投入。", "Automatic scheduling, intelligent ordering and precise inventory management were preliminarily enabled in 2025, alongside site-selection, marketing and supply-chain support; further investment remains committed.",
        "ongoing",
        "FY2024 业绩公告 p.5：https://www1.hkexnews.hk/listedco/listconews/sehk/2025/0325/2025032501303.pdf", "FY2024 results p.5: https://www1.hkexnews.hk/listedco/listconews/sehk/2025/0325/2025032501303.pdf",
        "FY2025 年报 pp.20–22：https://www1.hkexnews.hk/listedco/listconews/sehk/2026/0424/2026042401134.pdf", "FY2025 Annual Report pp.20–22: https://www1.hkexnews.hk/listedco/listconews/sehk/2026/0424/2026042401134.pdf",
        "T1", "全面升级尚无完成节点，保持 ongoing 并剔除评分。", "The comprehensive upgrade has no completion point, so it remains ongoing and is excluded from scoring."
    ),
]
scored_promises = [item for item in promises if item["status"] not in {"ongoing", "pending"}]
overall_score = r1(sum(100 if item["status"] in {"met", "exceeded"} else 50 if item["status"] == "partial" else 0 for item in scored_promises) / len(scored_promises))
management = {
    "overallScorePct": overall_score,
    "verdict": B(
        f"样本内 {len(scored_promises)} 项已到期承诺均为 met／exceeded，状态法得分 {overall_score:.1f}；另有 {len(promises) - len(scored_promises)} 项 ongoing 剔除分母。100 分不代表经营无风险，也不代表已穷尽管理层全部公开表态；2025 年开店数值超标尤其不等于翻台率或盈利质量超预期。",
        f"All {len(scored_promises)} scored commitments in this sample are met/exceeded, giving {overall_score:.1f} under status scoring; {len(promises) - len(scored_promises)} ongoing items are excluded. A score of 100 does not eliminate operating risk or imply exhaustive coverage of every management statement; faster-than-guided 2025 openings in particular do not imply superior turnover or earnings quality."
    ),
    "promises": promises,
}


def evidence(title_zh, title_en, url, scope_zh, scope_en):
    return {"title": B(title_zh, title_en), "url": url, "scope": B(scope_zh, scope_en)}


evidence_sources = [
    evidence("海底捞 FY2023 年报", "Haidilao FY2023 Annual Report", REPORT_URLS["FY2023"], "持续经营口径、FY2023 门店 KPI、战略、财务报表及回购声明。", "Continuing-operations perimeter, FY2023 store KPIs, strategy, financial statements and buyback statement."),
    evidence("海底捞 FY2024 年报", "Haidilao FY2024 Annual Report", REPORT_URLS["FY2024"], "FY2023 比较列与 FY2024 三表、附注和股息。", "FY2023 comparatives and FY2024 statements, notes and dividends."),
    evidence("海底捞 FY2025 年报", "Haidilao FY2025 Annual Report", REPORT_URLS["FY2025"], "FY2024–FY2025 三表、附注、全部经营 KPI、战略执行及摊薄股数。", "FY2024–FY2025 statements, notes, operating KPIs, strategy execution and diluted shares."),
    evidence("海底捞 FY2023 经审计全年业绩公告", "Haidilao FY2023 Audited Annual Results", "https://www1.hkexnews.hk/listedco/listconews/sehk/2024/0326/2024032601043.pdf", "FY2023 持续经营利润与经营回顾。", "FY2023 continuing-operations profit and operating review."),
    evidence("海底捞 FY2024 经审计全年业绩公告", "Haidilao FY2024 Audited Annual Results", RESULTS_2024, "FY2024 门店、同店、加盟、红石榴与 2025 部署。", "FY2024 stores, same-store data, franchising, Pomegranate Plan and 2025 initiatives."),
    evidence("海底捞 2026 年中期业绩公告", "Haidilao 2026 Interim Results", INTERIM_2026, "FY2025 末期股息于 2026-05-19 批准的人民币等值 RMB1,815.816m。", "FY2025 final dividend approval-date RMB equivalent of RMB1,815.816m on 19 May 2026."),
    evidence("啄木鸟计划自愿公告", "Woodpecker Plan Voluntary Announcement", "https://www1.hkexnews.hk/listedco/listconews/sehk/2021/1105/2021110501209.pdf", "约 300 家关停目标与 4.0 次／天扩店纪律。", "Approximately 300 closures and 4.0x/day expansion discipline."),
    evidence("FY2021 全年业绩公告", "FY2021 Annual Results Announcement", "https://www1.hkexnews.hk/listedco/listconews/sehk/2022/0323/2022032301012_c.pdf", "260 家永久关闭及 32 家暂时停业。", "260 permanent closures and 32 temporary suspensions."),
    evidence("2022 年中期业绩公告", "2022 Interim Results Announcement", "https://www1.hkexnews.hk/listedco/listconews/sehk/2022/0830/2022083001558.pdf", "硬骨头计划原始重开原则。", "Original Hard Bone reopening principles."),
    evidence("引入加盟特许经营模式自愿公告", "Voluntary Announcement on Franchise Model", "https://www1.hkexnews.hk/listedco/listconews/sehk/2024/0304/2024030401724_c.pdf", "加盟启动、筛选与统一品质标准。", "Franchise launch, screening and unified quality standards."),
    evidence("36 氪 FY2024 业绩会报道", "36Kr FY2024 Results-meeting Report", "https://www.36kr.com/p/3223850582779143", "T2：2024 自营转加盟、2025 开店指引与平衡派息政策。", "T2: 2024 conversions, 2025 opening guidance and balanced dividend policy."),
    evidence("大华继显 1H24 业绩点评", "UOB Kay Hian 1H24 Results Review", "https://equitiesresearch.uobkayhian.com/Research/EquitiesItem?id=4b751998-3cc2-431e-a392-e335ec42b1ba", "T2：FY2024 中单位数比例开店指引。", "T2: FY2024 mid-single-digit opening guidance."),
    evidence("MarketWatch 6862 行情", "MarketWatch 6862 Quote", "https://www.marketwatch.com/investing/stock/6862?countrycode=hk", "2026-12-11 延迟收盘价 HK$9.99；Wind 交叉核对。", "Delayed close of HK$9.99 on 11 December 2026; cross-checked with Wind."),
    evidence("Open FX 人民币即期汇率接口", "Open FX CNY Spot Rate API", "https://open.er-api.com/v6/latest/CNY", "2026-12-13 00:02:32 UTC，1 CNY = 1.169399 HKD。", "At 00:02:32 UTC on 13 December 2026, 1 CNY = 1.169399 HKD."),
]

historical = {
    "revenueMix": [
        {"label": B("海底捞主品牌餐厅经营", "Haidilao core restaurant operations"), "value": income["revenueCoreRestaurants"][-1]},
        {"label": B("外卖、其他餐厅、调味品、加盟及其他", "Delivery, other restaurants, condiments, franchise and others"), "value": income["revenueDeliveryAndOther"][-1]},
    ],
    "revenueMixTitle": B("收入结构：主品牌餐厅 vs. 外卖与副牌等", "Revenue Mix: Core Restaurants vs. Delivery, New Brands and Others"),
    "incomeStatement": income,
    "balanceSheet": balance,
    "cashFlow": cash_flow,
    "operationalKPIs": operations,
    "customFieldLabels": labels,
    "statementOrder": {
        "incomeStatement": list(income),
        "balanceSheet": list(balance),
        "cashFlow": list(cash_flow),
        "operationalKPIs": list(operations),
    },
    "financialNote": B(
        "所有金额为 RMB 百万元，由年报 RMB'000 除以 1,000 并四舍五入至 1 位；费用与现金流出以正数存储，净拨回及非控股权益亏损保留负号。其他业务收入按总额减主品牌收入列示，以吸收 0.1 的换算尾差。EBIT＝除税前利润＋财务成本，包含利息收入、联营／合营结果及其他收益亏损，不等于公司 non-IFRS 核心经营利润。广义金融投资包含定期存款、债务工具、FVTPL 与上市 FVTOCI，未作流动性折价；计息债务包含长期债券。派息主序列采用归属财年的后续批准日人民币等值，现金实际派息另列。FY2023 副牌品牌及门店数未完整披露，保留 null。",
        "All amounts are RMB million, converted from reported RMB'000 by dividing by 1,000 and rounding to one decimal. Expenses and outflows are positive, while net reversals and NCI losses retain negative signs. Other revenue is total less core restaurant revenue to absorb a 0.1 conversion residual. EBIT equals profit before tax plus finance costs and includes interest income, associates/JV results and other gains/losses; it is not the company's non-IFRS core operating profit. Broad financial investments include deposits, debt instruments, FVTPL and listed FVTOCI without liquidity haircuts; interest-bearing debt includes bonds. The dividend series uses subsequent approval-date RMB equivalents attributable to each fiscal year, with cash dividends shown separately. FY2023 other-brand counts remain null because complete figures were not disclosed."
    ),
    "citations": {
        "incomeStatement": B(
            "FY2023 取 FY2024 年报比较列 pp.141–142 并与 FY2023 年报 pp.277–278 交叉核对；FY2024–FY2025 取 FY2025 年报 pp.151–152。收入附注 5（FY2025 p.199），费用附注 8（p.206），减值附注 11（p.210），EPS 附注 15（p.217）。原表 RMB'000÷1,000；EBIT＝PBT＋财务成本。",
            "FY2023 uses FY2024 Annual Report comparatives pp.141–142, cross-checked to FY2023 Annual Report pp.277–278; FY2024–FY2025 use FY2025 Annual Report pp.151–152. Revenue Note 5 (FY2025 p.199), expenses Note 8 (p.206), impairment Note 11 (p.210), EPS Note 15 (p.217). Reported RMB'000 is divided by 1,000; EBIT equals PBT plus finance costs."
        ),
        "balanceSheetAndNotes": B(
            "FY2024 年报 pp.143–145、附注 17、21–31 pp.210–231；FY2025 年报 pp.153–155、附注 17、21–31 pp.222–243。现金等价物与超过三个月存款严格分开，金融投资不含已抵押存款；计息债务为银行及其他借款加长期债券，租赁负债单列。",
            "FY2024 Annual Report pp.143–145 and Notes 17, 21–31 pp.210–231; FY2025 Annual Report pp.153–155 and Notes 17, 21–31 pp.222–243. Cash equivalents are separated from deposits over three months, pledged deposits are excluded from investments, interest-bearing debt includes bank/other borrowings plus bonds, and leases are separate."
        ),
        "cashFlowAndLeaseOutflow": B(
            "FY2023 年报 pp.284–286；FY2024 年报 pp.148–150、附注 17 pp.210–211；FY2025 年报 pp.158–160、附注 17 pp.222–223。偿还租赁负债已含本金及利息，年报未进一步拆现金本金与利息；不得把全部已付利息或损益租赁利息当作租赁现金付款。",
            "FY2023 Annual Report pp.284–286; FY2024 Annual Report pp.148–150 and Note 17 pp.210–211; FY2025 Annual Report pp.158–160 and Note 17 pp.222–223. Lease-liability repayment includes principal and interest without a further cash split; neither total interest paid nor P&L lease interest may be substituted."
        ),
        "operationalKPIs": B(
            "FY2023 年报及业绩公告 pp.15–25；FY2024 经审计业绩公告 pp.2–9、34；FY2025 年报 pp.17–27。翻台率、客单价及同店为自营餐厅口径，总门店含加盟。股息取 FY2023–FY2025 年报附注 14、FY2024 中期报告附注 10 与 2026 中期业绩公告附注 9 的批准日等值。",
            "FY2023 Annual Report/results pp.15–25; FY2024 audited results pp.2–9 and 34; FY2025 Annual Report pp.17–27. Turnover, guest spending and same-store KPIs cover self-operated restaurants, while total stores include franchises. Dividends use approval-date equivalents from Annual Report Note 14, FY2024 Interim Note 10 and 2026 interim results Note 9."
        ),
    },
}

field_sources = {
    "incomeStatement": make_field_sources("incomeStatement", income),
    "balanceSheet": make_field_sources("balanceSheet", balance),
    "cashFlow": make_field_sources("cashFlow", cash_flow),
    "operationalKPIs": make_field_sources("operationalKPIs", operations),
}

data = {
    "meta": meta,
    "behavioralMoat": behavioral_moat,
    "historicalFinancials": historical,
    "fieldSources": field_sources,
    "forensicChecks": forensics,
    "dcfAssumptionsBase": assumptions,
    "managementCredibility": management,
    "evidenceSources": evidence_sources,
}

OUTPUT.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
print(f"Wrote {OUTPUT}")
print(f"Base DCF: HK${base_case['perShareHkd']:.2f}/share vs HK${REFERENCE_PRICE:.2f}")
print(f"Latest forensic statuses: {', '.join(item['id'] + '=' + item['status'] for item in forensics)}")
