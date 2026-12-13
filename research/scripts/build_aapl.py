"""Build Apple's bilingual FY2023-FY2025 research data pack from audited inputs."""
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "companies" / "AAPL.US.json"
YEARS = ["FY2023", "FY2024", "FY2025"]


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


def balance_source(detail_zh, detail_en):
    result = []
    for year in YEARS:
        if year == "FY2023":
            result.append(B(f"FY2023 Form 10-K，Item 8，{detail_zh}。", f"FY2023 Form 10-K, Item 8, {detail_en}."))
        else:
            result.append(B(f"{year} 比较数据：FY2025 Form 10-K，Item 8，{detail_zh}。", f"{year} comparative: FY2025 Form 10-K, Item 8, {detail_en}."))
    return result


def status_for(value, direction, thresholds):
    if direction == "higher":
        return "green" if value >= thresholds["green"] else "yellow" if value >= thresholds["yellow"] else "red"
    return "green" if value <= thresholds["green"] else "yellow" if value <= thresholds["yellow"] else "red"


income = {
    "revenueTotal": [383285.0, 391035.0, 416161.0],
    "revenueProducts": [298085.0, 294866.0, 307003.0],
    "revenueServices": [85200.0, 96169.0, 109158.0],
    "revenueGreaterChina": [72559.0, 66952.0, 64377.0],
    "productsCostOfSales": [189282.0, 185233.0, 194116.0],
    "servicesCostOfSales": [24855.0, 25119.0, 26844.0],
    "costOfSales": [214137.0, 210352.0, 220960.0],
    "productsGrossProfit": [108803.0, 109633.0, 112887.0],
    "servicesGrossProfit": [60345.0, 71050.0, 82314.0],
    "grossProfit": [169148.0, 180683.0, 195201.0],
    "grossMarginPct": [44.1, 46.2, 46.9],
    "grossMarginProductsPct": [36.5, 37.2, 36.8],
    "grossMarginServicesPct": [70.8, 73.9, 75.4],
    "researchAndDevelopmentExp": [29915.0, 31370.0, 34550.0],
    "sgaExp": [24932.0, 26097.0, 27601.0],
    "operatingProfitEBIT": [114301.0, 123216.0, 133050.0],
    "netProfitIFRS": [96995.0, 93736.0, 112010.0],
    "shareBasedCompensation": [10833.0, 11688.0, 12863.0],
    "depreciationAndAmortization": [11519.0, 11445.0, 11698.0],
}
income["operatingMarginPct"] = [r1(pct(ebit, revenue)) for ebit, revenue in zip(income["operatingProfitEBIT"], income["revenueTotal"])]

balance = {
    "cashAndEquivalents": [29965.0, 29943.0, 35934.0],
    "currentMarketableSecurities": [31590.0, 35228.0, 18763.0],
    "noncurrentMarketableSecurities": [100544.0, 91479.0, 77723.0],
    "tradeReceivables": [29508.0, 33410.0, 39777.0],
    "vendorNonTradeReceivables": [31477.0, 32833.0, 33180.0],
    "inventoryNet": [6331.0, 7286.0, 5718.0],
    "rightOfUseAssets_IFRS16": [10661.0, 10234.0, 11205.0],
    "tradePayables": [62611.0, 68960.0, 69860.0],
    "deferredRevenue": [12100.0, 12800.0, 13700.0],
    "commercialPaper": [5985.0, 9967.0, 7979.0],
    "currentTermDebt": [9822.0, 10912.0, 12350.0],
    "noncurrentTermDebt": [95281.0, 85750.0, 78328.0],
    "operatingLeaseLiabilitiesCurrent": [1410.0, 1488.0, 1579.0],
    "operatingLeaseLiabilitiesNoncurrent": [10408.0, 10046.0, 10911.0],
    "totalEquity": [62146.0, 56950.0, 73733.0],
}
balance["termDepositsAndShortTermInvestments"] = [r1(a + b) for a, b in zip(balance["currentMarketableSecurities"], balance["noncurrentMarketableSecurities"])]
balance["bankBorrowingsTotal"] = [r1(cp + current + noncurrent) for cp, current, noncurrent in zip(balance["commercialPaper"], balance["currentTermDebt"], balance["noncurrentTermDebt"])]
balance["leaseLiabilitiesTotal_IFRS16"] = [r1(current + noncurrent) for current, noncurrent in zip(balance["operatingLeaseLiabilitiesCurrent"], balance["operatingLeaseLiabilitiesNoncurrent"])]

cash = {
    "operatingCashFlow_IFRS": [110543.0, 118254.0, 111482.0],
    "capexPPE": [10959.0, 9447.0, 12715.0],
    "dividendsPaid": [15025.0, 15234.0, 15421.0],
    "shareBuybacks": [77550.0, 94949.0, 90711.0],
}
cash["freeCashFlow"] = [r1(ocf - capex) for ocf, capex in zip(cash["operatingCashFlow_IFRS"], cash["capexPPE"])]

baseline = {
    "inventoryNet": 4946.0,
    "tradeReceivables": 28184.0,
    "tradePayables": 64115.0,
    "totalEquity": 50672.0,
    "source": B("FY2023 Form 10-K，Item 8，比较资产负债表 p.30；FY2022 期末余额仅用于 FY2023 平均余额计算。", "FY2023 Form 10-K, Item 8, comparative Consolidated Balance Sheets, p.30; FY2022 closing balances are used only for FY2023 average-balance calculations."),
}
previous_inventory = [baseline["inventoryNet"]] + balance["inventoryNet"][:-1]
previous_ar = [baseline["tradeReceivables"]] + balance["tradeReceivables"][:-1]
previous_ap = [baseline["tradePayables"]] + balance["tradePayables"][:-1]
previous_equity = [baseline["totalEquity"]] + balance["totalEquity"][:-1]
average_inventory = [(a + b) / 2 for a, b in zip(previous_inventory, balance["inventoryNet"])]
average_ar = [(a + b) / 2 for a, b in zip(previous_ar, balance["tradeReceivables"])]
average_ap = [(a + b) / 2 for a, b in zip(previous_ap, balance["tradePayables"])]
dio = [avg / cost * 365 for avg, cost in zip(average_inventory, income["productsCostOfSales"])]
dso = [avg / revenue * 365 for avg, revenue in zip(average_ar, income["revenueTotal"])]
dpo = [avg / cost * 365 for avg, cost in zip(average_ap, income["productsCostOfSales"])]
ccc = [a + b - c for a, b, c in zip(dio, dso, dpo)]
roe = [pct(ni, (beginning + ending) / 2) for ni, beginning, ending in zip(income["netProfitIFRS"], previous_equity, balance["totalEquity"])]
services_gp_share = [pct(services, total) for services, total in zip(income["servicesGrossProfit"], income["grossProfit"])]
china_share = [pct(china, total) for china, total in zip(income["revenueGreaterChina"], income["revenueTotal"])]
diluted_shares = [15812.5, 15408.1, 15004.7]

kpis = {
    "servicesRevenueSharePct": [r1(pct(services, total)) for services, total in zip(income["revenueServices"], income["revenueTotal"])],
    "servicesGrossProfitSharePct": [r1(value) for value in services_gp_share],
    "greaterChinaRevenueSharePct": [r1(value) for value in china_share],
    "dilutedSharesMillion": diluted_shares,
    "cashConversionCycleDays": [r1(value) for value in ccc],
    "roePct": [r1(value) for value in roe],
}

is_source = annual("{year}：FY2025 Form 10-K，Item 8，合并经营表 p.29（三年比较列）。", "{year}: FY2025 Form 10-K, Item 8, Consolidated Statements of Operations, p.29 (three-year comparative columns).")
margin_source = annual("{year}：FY2025 Form 10-K，Item 7，Gross Margin pp.23–24；Item 8，合并经营表 p.29。", "{year}: FY2025 Form 10-K, Item 7, Gross Margin, pp.23-24; Item 8, Consolidated Statements of Operations, p.29.")
china_source = annual("{year}：FY2025 Form 10-K，Item 8，Note 13 – Segment Information and Geographic Data，pp.46–48。", "{year}: FY2025 Form 10-K, Item 8, Note 13 - Segment Information and Geographic Data, pp.46-48.")
cf_source = annual("{year}：FY2025 Form 10-K，Item 8，合并现金流量表 p.33；现金流出以正数绝对值列示。", "{year}: FY2025 Form 10-K, Item 8, Consolidated Statements of Cash Flows, p.33; cash outflows are stored as positive absolute values.")
computed_is_source = annual("{year}：由 FY2025 Form 10-K，Item 8，p.29 的报表原数复算。", "{year}: Recomputed from reported amounts in FY2025 Form 10-K, Item 8, p.29.")
computed_bs_source = annual("{year}：由相应财年资产负债表及附注原数复算；FY2023 另见 FY2023 Form 10-K p.30。", "{year}: Recomputed from the applicable balance-sheet and note amounts; FY2023 also uses FY2023 Form 10-K, p.30.")

field_sources = {"incomeStatement": {}, "balanceSheet": {}, "cashFlow": {}, "operationalKPIs": {}}
for key in income:
    if key == "revenueGreaterChina":
        field_sources["incomeStatement"][key] = china_source
    elif "GrossMargin" in key or key in {"grossMarginPct", "productsGrossProfit", "servicesGrossProfit"}:
        field_sources["incomeStatement"][key] = margin_source
    elif key == "operatingMarginPct":
        field_sources["incomeStatement"][key] = computed_is_source
    else:
        field_sources["incomeStatement"][key] = is_source
for key in balance:
    if key in {"rightOfUseAssets_IFRS16", "operatingLeaseLiabilitiesCurrent", "operatingLeaseLiabilitiesNoncurrent", "leaseLiabilitiesTotal_IFRS16"}:
        field_sources["balanceSheet"][key] = balance_source("Note 8 – Leases，pp.41–42；仅经营租赁口径", "Note 8 - Leases, pp.41-42; operating-lease-only basis")
    elif key == "deferredRevenue":
        field_sources["balanceSheet"][key] = [B("FY2023 Form 10-K，Item 8，Note 2 – Revenue，p.34；总递延收入披露为 12.1 billion。", "FY2023 Form 10-K, Item 8, Note 2 - Revenue, p.34; total deferred revenue disclosed as USD 12.1 billion."), B("FY2024 比较数据：FY2025 Form 10-K，Item 8，Note 2 – Revenue，p.35；总递延收入披露为 12.8 billion。", "FY2024 comparative: FY2025 Form 10-K, Item 8, Note 2 - Revenue, p.35; total deferred revenue disclosed as USD 12.8 billion."), B("FY2025 Form 10-K，Item 8，Note 2 – Revenue，p.35；总递延收入披露为 13.7 billion。", "FY2025 Form 10-K, Item 8, Note 2 - Revenue, p.35; total deferred revenue disclosed as USD 13.7 billion.")]
    elif key in {"termDepositsAndShortTermInvestments", "bankBorrowingsTotal"}:
        field_sources["balanceSheet"][key] = computed_bs_source
    elif key in {"currentMarketableSecurities", "noncurrentMarketableSecurities"}:
        field_sources["balanceSheet"][key] = balance_source("合并资产负债表及 Note 4 – Financial Instruments；FY2023 pp.30、35–36，FY2025 pp.31、36–37", "Consolidated Balance Sheets and Note 4 - Financial Instruments; FY2023 pp.30,35-36 and FY2025 pp.31,36-37")
    elif key in {"commercialPaper", "currentTermDebt", "noncurrentTermDebt"}:
        field_sources["balanceSheet"][key] = balance_source("合并资产负债表及 Note 9 – Debt；FY2023 pp.30、42–43，FY2025 pp.31、43–44", "Consolidated Balance Sheets and Note 9 - Debt; FY2023 pp.30,42-43 and FY2025 pp.31,43-44")
    else:
        field_sources["balanceSheet"][key] = balance_source("合并资产负债表；FY2023 p.30，FY2025 p.31", "Consolidated Balance Sheets; FY2023 p.30 and FY2025 p.31")
for key in cash:
    field_sources["cashFlow"][key] = cf_source if key != "freeCashFlow" else annual("{year}：经营现金流减资本开支复算；原数见 FY2025 Form 10-K，Item 8，p.33。", "{year}: Operating cash flow less capital expenditure; reported inputs in FY2025 Form 10-K, Item 8, p.33.")
for key in kpis:
    if key == "dilutedSharesMillion":
        field_sources["operationalKPIs"][key] = annual("{year}：FY2025 Form 10-K，Item 8，Note 3 – Earnings Per Share，p.36；加权平均摊薄股数由千股换算为百万股。", "{year}: FY2025 Form 10-K, Item 8, Note 3 - Earnings Per Share, p.36; weighted-average diluted shares converted from thousands to millions.")
    elif key == "cashConversionCycleDays":
        field_sources["operationalKPIs"][key] = annual("{year}：以期初、期末平均存货／应收账款／应付账款复算；FY2022 期初基数见 FY2023 Form 10-K p.30，其余见 FY2025 Form 10-K pp.29、31。", "{year}: Recomputed using average inventory, trade receivables and payables; FY2022 opening balances from FY2023 Form 10-K, p.30, with remaining inputs in FY2025 Form 10-K, pp.29,31.")
    elif key == "roePct":
        field_sources["operationalKPIs"][key] = annual("{year}：GAAP 净利润除以期初、期末平均股东权益；权益见 FY2023 Form 10-K p.30 及 FY2025 Form 10-K p.31。", "{year}: GAAP net income divided by average opening and closing shareholders' equity; equity per FY2023 Form 10-K, p.30 and FY2025 Form 10-K, p.31.")
    else:
        field_sources["operationalKPIs"][key] = annual("{year}：由 FY2025 Form 10-K，Item 8，pp.29、46–48 的收入及毛利原数复算。", "{year}: Recomputed from revenue and gross-profit amounts in FY2025 Form 10-K, Item 8, pp.29,46-48.")


def check(check_id, name, formula, direction, unit, values, thresholds, metrics, calculation, commentary, source):
    rounded_values = [r2(value) if unit == "x" else r1(value) for value in values]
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

fcf_ratio = [fcf / ni for fcf, ni in zip(cash["freeCashFlow"], income["netProfitIFRS"])]
debt_equity = [debt / equity for debt, equity in zip(balance["bankBorrowingsTotal"], balance["totalEquity"])]
sbc_ni = [pct(sbc, ni) for sbc, ni in zip(income["shareBasedCompensation"], income["netProfitIFRS"])]
sbc_buybacks = [pct(sbc, buybacks) for sbc, buybacks in zip(income["shareBasedCompensation"], cash["shareBuybacks"])]
forensics = [
    check("fcf_cash_quality", B("自由现金流含金量（FCF / 净利润）", "Free Cash Flow Conversion (FCF / Net Income)"), "(Operating Cash Flow - CapEx) / GAAP Net Income", "higher", "x", fcf_ratio, {"green": 0.95, "yellow": 0.80}, {"operatingCashFlow_IFRS": cash["operatingCashFlow_IFRS"], "capexPPE": cash["capexPPE"], "freeCashFlow": cash["freeCashFlow"], "netProfitIFRS": income["netProfitIFRS"]}, B("FY2025：（经营现金流 111,482.0 − 资本开支 12,715.0）÷ GAAP 净利润 112,010.0 = 98,767.0 ÷ 112,010.0 = 0.88x。", "FY2025: (OCF 111,482.0 - CapEx 12,715.0) / GAAP net income 112,010.0 = 98,767.0 / 112,010.0 = 0.88x."), B("FY2025 降至 0.88x，触发黄灯：资本开支回升且营运资金变动使经营现金流下降。FCF 仍高达 98,767.0 百万美元，但利润增长并未等比例转化为当年现金；压力测试应同时下调 OCF、上调 CapEx，而非只看净利润。ASC 842 经营租赁付款本就在经营现金流内，不重复扣除。", "FY2025 fell to 0.88x, triggering Yellow: capital expenditure increased and working-capital movements reduced OCF. FCF remained USD 98,767.0 million, but earnings growth did not convert one-for-one into current-year cash. Downside work should stress OCF and CapEx together rather than focus on net income alone. ASC 842 operating-lease payments already sit within OCF and must not be deducted twice."), B("FY2023–FY2025：FY2025 Form 10-K，Item 8，合并经营表 p.29、合并现金流量表 p.33；租赁口径见 Note 8 pp.41–42。", "FY2023-FY2025: FY2025 Form 10-K, Item 8, Consolidated Statements of Operations p.29 and Cash Flows p.33; lease basis in Note 8, pp.41-42.")),
    check("negative_working_capital_ccc", B("负现金转换周期与供应链融资", "Negative Cash Conversion Cycle & Supplier Financing"), "DIO + DSO - DPO; DIO and DPO use Products cost of sales, DSO uses trade AR and total revenue", "lower", "days", ccc, {"green": 0, "yellow": 15}, {"averageInventory": [r1(v) for v in average_inventory], "averageTradeReceivables": [r1(v) for v in average_ar], "averageTradePayables": [r1(v) for v in average_ap], "productsCostOfSales": income["productsCostOfSales"], "revenueTotal": income["revenueTotal"], "dioDays": [r1(v) for v in dio], "dsoDays": [r1(v) for v in dso], "dpoDays": [r1(v) for v in dpo], "tradeReceivables": balance["tradeReceivables"], "vendorNonTradeReceivables": balance["vendorNonTradeReceivables"], "inventoryNet": balance["inventoryNet"], "tradePayables": balance["tradePayables"]}, B("FY2025：DIO = ((7,286.0 + 5,718.0) ÷ 2) ÷ Products 销售成本 194,116.0 × 365 = 12.2 天；DSO = ((33,410.0 + 39,777.0) ÷ 2) ÷ 总收入 416,161.0 × 365 = 32.1 天；DPO = ((68,960.0 + 69,860.0) ÷ 2) ÷ 194,116.0 × 365 = 130.5 天；CCC = 12.2 + 32.1 − 130.5 = −86.2 天。", "FY2025: DIO = ((7,286.0 + 5,718.0) / 2) / Products cost of sales 194,116.0 x 365 = 12.2 days; DSO = ((33,410.0 + 39,777.0) / 2) / total revenue 416,161.0 x 365 = 32.1 days; DPO = ((68,960.0 + 69,860.0) / 2) / 194,116.0 x 365 = 130.5 days; CCC = 12.2 + 32.1 - 130.5 = -86.2 days."), B("三年 CCC 均显著为负，供应链实际上为经营提供融资。DSO 只用 trade accounts receivable，绝不含供应商非贸易应收款；DIO/DPO 用 Products 销售成本，避免服务成本扭曲硬件周转。该指标采用 365 天近似，且应付账款未必全部对应存货采购。压力测试应缩短 DPO、延长 DSO 并提高库存，观察现金释放是否逆转。", "CCC was deeply negative in all three years, allowing the supply chain to finance operations. DSO uses trade accounts receivable only and excludes vendor non-trade receivables; DIO/DPO use Products cost of sales to avoid distorting hardware turnover with Services costs. The 365-day convention is an approximation, and not every payable relates to inventory. Downside work should compress DPO, extend DSO and raise inventory to test a reversal of working-capital release."), B("FY2025 Form 10-K，Item 8，pp.29、31；FY2023 Form 10-K，Item 8，p.30（FY2022 平均余额基数）；FY2025 Note 1 信用风险说明区分 trade 与 vendor non-trade receivables。", "FY2025 Form 10-K, Item 8, pp.29,31; FY2023 Form 10-K, Item 8, p.30 for FY2022 average-balance baselines; FY2025 Note 1 distinguishes trade and vendor non-trade receivables.")),
    check("capital_return_equity_leverage", B("资本回报后的账面财务杠杆", "Balance-Sheet Leverage After Capital Returns"), "Total Debt / Total Shareholders' Equity", "lower", "x", debt_equity, {"green": 1.5, "yellow": 3.0}, {"commercialPaper": balance["commercialPaper"], "currentTermDebt": balance["currentTermDebt"], "noncurrentTermDebt": balance["noncurrentTermDebt"], "bankBorrowingsTotal": balance["bankBorrowingsTotal"], "totalEquity": balance["totalEquity"]}, B("FY2025：（商业票据 7,979.0 + 流动定期债务 12,350.0 + 非流动定期债务 78,328.0）÷ 股东权益 73,733.0 = 98,657.0 ÷ 73,733.0 = 1.34x。", "FY2025: (Commercial paper 7,979.0 + current term debt 12,350.0 + non-current term debt 78,328.0) / shareholders' equity 73,733.0 = 98,657.0 / 73,733.0 = 1.34x."), B("FY2023–FY2024 分别为 1.79x、1.87x，均处黄灯；FY2025 利润留存与债务下降使其回到 1.34x 绿灯。这里用账面总债务、不扣现金，也不含经营租赁，不能把高 ROE 直接解释为经营风险上升。期末广义净现金仍为 33,763.0 百万美元，但持续回购会压缩安全边际。", "FY2023-FY2024 were 1.79x and 1.87x (Yellow); FY2025 returned to 1.34x (Green) as retained earnings rose and debt declined. This is gross book debt before cash and excludes operating leases, so high ROE must not be read as equivalent operating risk. Broad net cash remained USD 33,763.0 million, although sustained repurchases can erode that buffer."), B("FY2025 Form 10-K，Item 8，合并资产负债表 p.31、Note 9 – Debt pp.43–44；FY2023 Form 10-K p.30、Note 9 pp.42–43。", "FY2025 Form 10-K, Item 8, Consolidated Balance Sheets p.31 and Note 9 - Debt pp.43-44; FY2023 Form 10-K p.30 and Note 9 pp.42-43.")),
    check("sbc_buyback_dilution_offset", B("股份支付与回购抵摊薄压力", "SBC Burden & Buyback Dilution Offset"), "Share-Based Compensation / GAAP Net Income x 100; SBC / Share Buybacks shown separately", "lower", "pct", sbc_ni, {"green": 12, "yellow": 25}, {"shareBasedCompensation": income["shareBasedCompensation"], "netProfitIFRS": income["netProfitIFRS"], "shareBuybacks": cash["shareBuybacks"], "sbcToNetIncomePct": [r1(v) for v in sbc_ni], "sbcToBuybacksPct": [r1(v) for v in sbc_buybacks]}, B("FY2025：SBC 12,863.0 ÷ GAAP 净利润 112,010.0 = 11.5%；辅助比率：SBC 12,863.0 ÷ 现金流量表回购支出 90,711.0 = 14.2%。", "FY2025: SBC 12,863.0 / GAAP net income 112,010.0 = 11.5%; auxiliary ratio: SBC 12,863.0 / cash-flow share repurchases 90,711.0 = 14.2%."), B("FY2024 的 12.5% 触发黄灯，FY2025 回落至 11.5%。三年回购现金支出远高于 SBC，且加权平均摊薄股数由 15,812.5 降至 15,004.7 百万股，说明回购并非只填股权激励的坑。但 SBC 是非现金费用、回购是真实现金流出，两者跨口径比较仅用于观察相对规模，不能当成精确摊薄对冲率。", "FY2024 triggered Yellow at 12.5%, before FY2025 eased to 11.5%. Repurchase cash outflows substantially exceeded SBC, while weighted-average diluted shares fell from 15,812.5 to 15,004.7 million, showing buybacks did more than offset equity awards. SBC is non-cash expense whereas repurchases are cash outflows, so the auxiliary ratio measures relative scale rather than a precise dilution hedge."), B("FY2025 Form 10-K，Item 8，合并经营表及 Note 3 pp.29、36，合并现金流量表 p.33，Note 11 – Share-Based Compensation pp.44–45。", "FY2025 Form 10-K, Item 8, Statements of Operations and Note 3 pp.29,36, Cash Flows p.33, and Note 11 - Share-Based Compensation pp.44-45.")),
    check("greater_china_geo_risk", B("大中华区收入与地缘竞争风险", "Greater China Revenue & Geopolitical Exposure"), "Greater China Revenue / Total Revenue x 100", "lower", "pct", china_share, {"green": 15, "yellow": 25}, {"revenueGreaterChina": income["revenueGreaterChina"], "revenueTotal": income["revenueTotal"], "greaterChinaRevenueSharePct": [r1(v) for v in china_share]}, B("FY2025：大中华区收入 64,377.0 ÷ 总收入 416,161.0 = 15.5%；FY2023 为 72,559.0 ÷ 383,285.0 = 18.9%。", "FY2025: Greater China revenue 64,377.0 / total revenue 416,161.0 = 15.5%; FY2023 was 72,559.0 / 383,285.0 = 18.9%."), B("占比下降并未解除黄灯：FY2025 仍高于 15% 审慎线，且大中华区收入连续两年下滑，FY2025 10-K 将当年下降主要归因于 iPhone、部分由 Mac 抵消。压力测试应同时考虑本地竞争、需求、汇率与供应链限制；区域收入占比不是完整的供应链风险敞口。", "A falling share does not clear Yellow: FY2025 remained above the 15% watch line and Greater China revenue declined for a second year. The FY2025 10-K attributes the latest decline primarily to iPhone, partly offset by Mac. Stress cases should combine local competition, demand, FX and supply-chain restrictions; revenue share alone is not the full supply-chain exposure."), B("FY2025 Form 10-K，Item 7 大中华区讨论 pp.21–22；Item 8，Note 13 pp.46–48。", "FY2025 Form 10-K, Item 7 Greater China discussion pp.21-22; Item 8, Note 13 pp.46-48.")),
    check("services_profit_concentration", B("Services 毛利集中度与监管冲击", "Services Gross-Profit Concentration & Regulatory Exposure"), "Services Gross Profit / Total Gross Profit x 100", "lower", "pct", services_gp_share, {"green": 35, "yellow": 50}, {"revenueServices": income["revenueServices"], "servicesGrossProfit": income["servicesGrossProfit"], "productsGrossProfit": income["productsGrossProfit"], "grossProfit": income["grossProfit"], "servicesGrossMarginPct": income["grossMarginServicesPct"], "servicesGrossProfitSharePct": [r1(v) for v in services_gp_share]}, B("FY2025：Services 毛利 82,314.0 ÷ 总毛利 195,201.0 = 42.2%；Services 收入 109,158.0、毛利率 75.4%。", "FY2025: Services gross profit 82,314.0 / total gross profit 195,201.0 = 42.2%; Services revenue was 109,158.0 with a 75.4% gross margin."), B("Services 以 26.2% 收入贡献 42.2% 毛利，是估值中枢上移的核心，也构成集中度黄灯。欧盟 DMA 可能改变平台 economics；Google 搜索分发案若在上诉后转向 DOJ 最初救济并禁止商业条款，可能重大冲击授权收入。Apple 未披露 Google 具体付款额，压力测试只能按 Services 收入／毛利情景，不应把媒体估算冒充公司数据。", "Services generated 42.2% of gross profit from 26.2% of revenue, powering the valuation rerating while creating concentration risk (Yellow). The EU DMA may alter platform economics. If appellate proceedings displaced the current Google search remedy with DOJ's original proposal to prohibit commercial distribution terms, licensing revenue could be materially affected. Apple does not disclose Google's payment, so downside scenarios must use Services revenue/margin sensitivities rather than media estimates presented as company data."), B("FY2025 Form 10-K，Item 1A pp.13–14；Item 7 Gross Margin pp.23–24；Item 8，合并经营表 p.29、Note 2 pp.35–36。", "FY2025 Form 10-K, Item 1A pp.13-14; Item 7 Gross Margin pp.23-24; Item 8, Consolidated Statements of Operations p.29 and Note 2 pp.35-36.")),
]


def promise(pid, date_zh, date_en, executive_zh, executive_en, category_zh, category_en, statement_zh, statement_en, period_zh, period_en, target_zh, target_en, actual_zh, actual_en, status, source_promise_zh, source_promise_en, source_actual_zh, source_actual_en, tier, note_zh, note_en, scoring_zh, scoring_en):
    return {"id": pid, "dateOrReportMade": B(date_zh, date_en), "executive": B(executive_zh, executive_en), "category": B(category_zh, category_en), "promiseStatement": B(statement_zh, statement_en), "targetPeriod": B(period_zh, period_en), "targetMetric": B(target_zh, target_en), "actualResult": B(actual_zh, actual_en), "achievementRatioPct": None, "status": status, "sourcePromise": B(source_promise_zh, source_promise_en), "sourceActual": B(source_actual_zh, source_actual_en), "evidenceTier": tier, "verificationNote": B(note_zh, note_en), "scoringMethod": B(scoring_zh, scoring_en)}

CALL = "T1 Apple 官方业绩会入口 https://www.apple.com/investor/earnings-call/ ；T2 文字转录："
CALL_EN = "T1 Apple official earnings-call portal https://www.apple.com/investor/earnings-call/ ; T2 transcript: "
promises = [
    promise("FY2024_Q1_GUIDANCE", "2023-11-02", "2023-11-02", "Luca Maestri（首席财务官）", "Luca Maestri (CFO)", "季度业绩指引", "Quarterly Guidance", "FY2024 Q1 总营收与上年同期相近（且少一周），公司毛利率 45%–46%。", "FY2024 Q1 total revenue similar to the prior year despite one fewer week, with company gross margin of 45%-46%.", "FY2024 Q1（13 周）", "FY2024 Q1 (13 weeks)", "收入同比相近；毛利率 45.0%–46.0%", "Revenue approximately flat YoY; gross margin 45.0%-46.0%", "收入 119,575.0 百万美元，同比 +2.1%；毛利率 54,855.0 ÷ 119,575.0 = 45.9%。", "Revenue was USD 119,575.0 million, +2.1% YoY; gross margin was 54,855.0 / 119,575.0 = 45.9%.", "met", CALL + "https://finance.yahoo.com/news/apple-inc-nasdaq-aapl-q4-164911077.html", CALL_EN + "https://finance.yahoo.com/news/apple-inc-nasdaq-aapl-q4-164911077.html", "T1 Apple Q1 FY2024 业绩稿及财务报表 p.1：https://www.apple.com/newsroom/2024/02/apple-reports-first-quarter-results/", "T1 Apple Q1 FY2024 release and financial statements, p.1: https://www.apple.com/newsroom/2024/02/apple-reports-first-quarter-results/", "T1_official_webcast_T2_transcript", "“Similar”不是精确零增长；本期 13 周、上年同期 14 周，不能外推为年度营收指引。", "'Similar' is not a precise zero-growth target; the quarter had 13 weeks versus 14, and it is not annual revenue guidance.", "收入与毛利率均符合定性／区间指引，判为 met，不计算机械兑现率。", "Both revenue and gross margin met the qualitative/range guidance; scored met with no mechanical achievement ratio."),
    promise("FY2024_Q3_GUIDANCE", "2024-05-02", "2024-05-02", "Luca Maestri（首席财务官）", "Luca Maestri (CFO)", "季度业绩指引", "Quarterly Guidance", "FY2024 Q3 总营收低个位数增长；Services 与 iPad 双位数增长；毛利率 45.5%–46.5%。", "FY2024 Q3 total revenue to grow low single digits, Services and iPad double digits, and gross margin of 45.5%-46.5%.", "FY2024 Q3", "FY2024 Q3", "收入低个位数增长；Services、iPad 双位数增长；毛利率 45.5%–46.5%", "Low-single-digit revenue growth; double-digit Services and iPad growth; gross margin 45.5%-46.5%", "收入 +4.9%，高于低个位数指引；Services +14.1%、iPad +23.7%；毛利率 46.3%。", "Revenue grew 4.9%, above low-single-digit guidance; Services +14.1%, iPad +23.7%; gross margin 46.3%.", "exceeded", CALL + "https://in.investing.com/news/earnings-call-apple-reports-solid-growth-with-services-hitting-record-revenue-93CH-4167093", CALL_EN + "https://in.investing.com/news/earnings-call-apple-reports-solid-growth-with-services-hitting-record-revenue-93CH-4167093", "T1 Apple Q3 FY2024 业绩稿及财务报表 pp.1、6：https://www.apple.com/newsroom/2024/08/apple-reports-third-quarter-results/", "T1 Apple Q3 FY2024 release and financial statements, pp.1,6: https://www.apple.com/newsroom/2024/08/apple-reports-third-quarter-results/", "T1_official_webcast_T2_transcript", "汇率约 2.5 个百分点逆风是指引语境，不再次加回实际增速。", "The roughly 2.5-point FX headwind framed guidance and is not mechanically added back to actual growth.", "总收入超出定性区间，其余指标达标，承诺包判为 exceeded。", "Total revenue exceeded its qualitative range while other metrics were met; the package is scored exceeded."),
    promise("FY2024_Q4_GUIDANCE", "2024-08-01", "2024-08-01", "Luca Maestri（首席财务官）", "Luca Maestri (CFO)", "季度业绩指引", "Quarterly Guidance", "FY2024 Q4 总营收增速与六月季度约 5% 相似；Services 双位数增长；毛利率 45.5%–46.5%。", "FY2024 Q4 revenue growth similar to approximately 5% in June; double-digit Services growth; gross margin of 45.5%-46.5%.", "FY2024 Q4", "FY2024 Q4", "收入增速约 5%；Services 双位数增长；毛利率 45.5%–46.5%", "Revenue growth around 5%; double-digit Services growth; gross margin 45.5%-46.5%", "收入 +6.1%；Services +11.9%；毛利率 46.2%。", "Revenue +6.1%; Services +11.9%; gross margin 46.2%.", "met", CALL + "https://www.earningslabs.com/stock/AAPL/2024/Q3", CALL_EN + "https://www.earningslabs.com/stock/AAPL/2024/Q3", "T1 Apple Q4 FY2024 业绩稿及财务报表 p.1：https://www.apple.com/newsroom/2024/10/apple-reports-fourth-quarter-results/", "T1 Apple Q4 FY2024 release and financial statements, p.1: https://www.apple.com/newsroom/2024/10/apple-reports-fourth-quarter-results/", "T1_official_webcast_T2_transcript", "约 5% 是参照点而非硬上限；6.1% 保守记为符合，不夸大超预期。", "Approximately 5% was a reference point rather than a hard ceiling; 6.1% is conservatively scored met rather than materially ahead.", "三项均符合指引，判为 met。", "All three components were consistent with guidance; scored met."),
    promise("FY2025_Q1_GUIDANCE", "2024-10-31", "2024-10-31", "Luca Maestri（首席财务官）", "Luca Maestri (CFO)", "季度业绩指引", "Quarterly Guidance", "FY2025 Q1 总营收低至中个位数增长；Services 双位数增长；毛利率 46%–47%。", "FY2025 Q1 total revenue to grow low-to-mid single digits, Services double digits, and gross margin of 46%-47%.", "FY2025 Q1", "FY2025 Q1", "收入低至中个位数增长；Services 双位数增长；毛利率 46.0%–47.0%", "Low-to-mid-single-digit revenue growth; double-digit Services growth; gross margin 46.0%-47.0%", "收入 124,300.0 百万美元、+4.0%；Services +13.9%；毛利率 46.9%。", "Revenue was USD 124,300.0 million, +4.0%; Services +13.9%; gross margin 46.9%.", "met", CALL + "https://www.investing.com/news/stock-market-news/earnings-call-apple-highlights-record-revenue-in-q4-optimistic-despite-headwinds-93CH-3697843", CALL_EN + "https://www.investing.com/news/stock-market-news/earnings-call-apple-highlights-record-revenue-in-q4-optimistic-despite-headwinds-93CH-3697843", "T1 Apple Q1 FY2025 业绩稿及 Q1 10-Q pp.1、14–15：https://www.apple.com/newsroom/2025/01/apple-reports-first-quarter-results/", "T1 Apple Q1 FY2025 release and Q1 Form 10-Q, pp.1,14-15: https://www.apple.com/newsroom/2025/01/apple-reports-first-quarter-results/", "T1_official_webcast_T2_transcript", "季度实际值不得外推为 FY2025 全年承诺。", "Quarterly actuals must not be extrapolated into an FY2025 annual commitment.", "三项均落在指引范围，判为 met。", "All three components met their ranges; scored met."),
    promise("FY2025_Q2_GUIDANCE", "2025-01-30", "2025-01-30", "Kevan Parekh（首席财务官）", "Kevan Parekh (CFO)", "季度业绩指引", "Quarterly Guidance", "FY2025 Q2 总营收低至中个位数增长；Services 低双位数增长；毛利率 46.5%–47.5%。", "FY2025 Q2 total revenue to grow low-to-mid single digits, Services low double digits, and gross margin of 46.5%-47.5%.", "FY2025 Q2", "FY2025 Q2", "收入低至中个位数增长；Services 低双位数增长；毛利率 46.5%–47.5%", "Low-to-mid-single-digit revenue growth; low-double-digit Services growth; gross margin 46.5%-47.5%", "收入 +5.1%；Services +11.6%；毛利率 47.1%。", "Revenue +5.1%; Services +11.6%; gross margin 47.1%.", "met", CALL + "https://www.nasdaq.com/articles/apple-aapl-q1-2025-earnings-call-transcript", CALL_EN + "https://www.nasdaq.com/articles/apple-aapl-q1-2025-earnings-call-transcript", "T1 Apple Q2 FY2025 业绩稿及财务报表 pp.1、6：https://www.apple.com/newsroom/2025/05/apple-reports-second-quarter-results/", "T1 Apple Q2 FY2025 release and financial statements, pp.1,6: https://www.apple.com/newsroom/2025/05/apple-reports-second-quarter-results/", "T1_official_webcast_T2_transcript", "5.1% 位于定性区间上沿，保守判为 met；2.5 个百分点汇率逆风不重复调整。", "5.1% sits at the upper edge of the qualitative range and is conservatively met; the 2.5-point FX headwind is not adjusted twice.", "实际结果符合指引，判为 met。", "Actual results were consistent with guidance; scored met."),
    promise("FY2025_Q3_GUIDANCE", "2025-05-01", "2025-05-01", "Kevan Parekh（首席财务官）", "Kevan Parekh (CFO)", "季度业绩指引", "Quarterly Guidance", "FY2025 Q3 总营收低至中个位数增长；毛利率 45.5%–46.5%，已含估计 900.0 百万美元关税成本。", "FY2025 Q3 total revenue to grow low-to-mid single digits and gross margin of 45.5%-46.5%, including an estimated USD 900.0 million tariff cost.", "FY2025 Q3", "FY2025 Q3", "收入低至中个位数增长；毛利率 45.5%–46.5%；关税假设 900.0 百万美元", "Low-to-mid-single-digit revenue growth; gross margin 45.5%-46.5%; tariff assumption USD 900.0 million", "收入 +9.6%，明显超出；毛利率 46.5% 位于上限；实际关税成本约 800.0 百万美元。", "Revenue grew 9.6%, clearly ahead; gross margin was 46.5% at the upper bound; actual tariff cost was about USD 800.0 million.", "exceeded", CALL + "https://tickertrends.io/transcripts/AAPL.NE/Q2-earnings-transcript-2025", CALL_EN + "https://tickertrends.io/transcripts/AAPL.NE/Q2-earnings-transcript-2025", "T1 Apple Q3 FY2025 业绩稿及财务报表 p.1：https://www.apple.com/newsroom/2025/07/apple-reports-third-quarter-results/", "T1 Apple Q3 FY2025 release and financial statements, p.1: https://www.apple.com/newsroom/2025/07/apple-reports-third-quarter-results/", "T1_official_webcast_T2_transcript", "900.0 百万美元是 Q3 关税假设，不与 Q4 的 1,100.0 百万美元混用。", "The USD 900.0 million tariff assumption belongs to Q3 and is not confused with Q4's USD 1,100.0 million.", "总收入显著超出定性指引，毛利率达标，承诺包判为 exceeded。", "Revenue materially exceeded its qualitative guidance and gross margin was met; the package is scored exceeded."),
    promise("FY2025_Q4_GUIDANCE", "2025-07-31", "2025-07-31", "Kevan Parekh（首席财务官）", "Kevan Parekh (CFO)", "季度业绩指引", "Quarterly Guidance", "FY2025 Q4 总营收中至高个位数增长；Services 增速与约 13.3% 相似；毛利率 46%–47%，含 1,100.0 百万美元关税假设。", "FY2025 Q4 revenue to grow mid-to-high single digits, Services growth similar to roughly 13.3%, and gross margin of 46%-47% including a USD 1,100.0 million tariff assumption.", "FY2025 Q4", "FY2025 Q4", "收入中至高个位数增长；Services 约 13.3%；毛利率 46.0%–47.0%", "Mid-to-high-single-digit revenue growth; Services around 13.3%; gross margin 46.0%-47.0%", "收入 +7.9%；Services +15.1%；毛利率 47.2%。", "Revenue +7.9%; Services +15.1%; gross margin 47.2%.", "exceeded", CALL + "https://www.investing.com/news/transcripts/earnings-call-transcript-apple-beats-q4-2025-forecasts-stock-rises-93CH-4322156", CALL_EN + "https://www.investing.com/news/transcripts/earnings-call-transcript-apple-beats-q4-2025-forecasts-stock-rises-93CH-4322156", "T1 Apple Q4 FY2025 业绩稿及财务报表 p.1：https://www.apple.com/newsroom/2025/10/apple-reports-fourth-quarter-results/", "T1 Apple Q4 FY2025 release and financial statements, p.1: https://www.apple.com/newsroom/2025/10/apple-reports-fourth-quarter-results/", "T1_official_webcast_T2_transcript", "13.3% 是“similar to”参照点，不是硬上限；收入本身符合指引。", "13.3% was a 'similar to' reference, not a hard ceiling; revenue itself met guidance.", "Services 与毛利率高于参照／上限，承诺包判为 exceeded。", "Services and gross margin exceeded their reference/upper bound; the package is scored exceeded."),
    promise("BUYBACK_2024_110B", "2024-05-02", "2024-05-02", "Apple 董事会", "Apple Board of Directors", "资本回报", "Capital Return", "新增最高 110,000.0 百万美元普通股回购授权。", "Authorized an additional program to repurchase up to USD 110,000.0 million of common stock.", "无固定截止日；FY2025 Q4 已执行完毕", "No fixed deadline; fully utilized by FY2025 Q4", "新增授权上限 110,000.0 百万美元", "Additional authorization of up to USD 110,000.0 million", "FY2025 Q4 使用该计划最后 19,800.0 百万美元，110,000.0 百万美元授权已用尽。", "The final USD 19,800.0 million was used in FY2025 Q4, fully utilizing the USD 110,000.0 million authorization.", "met", "T1 Apple Q2 FY2024 业绩稿，股息与回购段：https://www.apple.com/newsroom/2024/05/apple-reports-second-quarter-results/", "T1 Apple Q2 FY2024 release, dividend and repurchase section: https://www.apple.com/newsroom/2024/05/apple-reports-second-quarter-results/", "T1 FY2025 Form 10-K，Item 5，Share Repurchase Program，p.19：https://www.sec.gov/Archives/edgar/data/320193/000032019325000079/aapl-20250927.htm", "T1 FY2025 Form 10-K, Item 5, Share Repurchase Program, p.19: https://www.sec.gov/Archives/edgar/data/320193/000032019325000079/aapl-20250927.htm", "T1_company_official_disclosure", "“Up to”是授权上限，计划不强制最低回购量；met 仅因实际额度已用尽。", "'Up to' is an authorization ceiling with no minimum purchase obligation; met reflects full utilization, not a legal guarantee.", "授权全部使用，判为 met；不把授权额当现金流出。", "The authorization was fully utilized and is scored met; authorization is not treated as cash outflow."),
    promise("DIVIDEND_2024_4PCT", "2024-05-02", "2024-05-02", "Apple 董事会", "Apple Board of Directors", "资本回报", "Capital Return", "季度现金股息由 0.24 提至 0.25 美元／股，增幅 4%，于 2024-05-16 支付。", "Quarterly cash dividend increased from USD 0.24 to USD 0.25 per share, or 4%, payable on 2024-05-16.", "2024 年 5 月季度股息", "May 2024 quarterly dividend", "0.25 美元／股；同比提高 4.0%", "USD 0.25 per share; a 4.0% increase", "公司随后确认 0.25 美元季度股息并完成宣派、支付。", "Apple subsequently confirmed and paid the USD 0.25 quarterly dividend.", "met", "T1 Apple Q2 FY2024 业绩稿，股息段：https://www.apple.com/newsroom/2024/05/apple-reports-second-quarter-results/", "T1 Apple Q2 FY2024 release, dividend section: https://www.apple.com/newsroom/2024/05/apple-reports-second-quarter-results/", "T1 FY2025 Form 10-K，Item 7 Capital Return Program p.25、Item 8 现金流量表 p.33。", "T1 FY2025 Form 10-K, Item 7 Capital Return Program p.25 and Item 8 Cash Flows p.33.", "T1_company_official_disclosure", "单次 4% 提升不等于承诺未来每年固定增长 4%。", "A single 4% increase is not a promise of fixed 4% annual growth thereafter.", "股息率及付款节点兑现，判为 met。", "The dividend rate and payment event were delivered; scored met."),
    promise("BUYBACK_2025_100B", "2025-05-01", "2025-05-01", "Apple 董事会", "Apple Board of Directors", "资本回报", "Capital Return", "新增最高 100,000.0 百万美元普通股回购授权。", "Authorized an additional program to repurchase up to USD 100,000.0 million of common stock.", "无固定截止日", "No fixed deadline", "新增授权上限 100,000.0 百万美元", "Additional authorization of up to USD 100,000.0 million", "截至 FY2025 年末仅使用 221.0 百万美元，计划仍在执行。", "Only USD 221.0 million had been utilized by FY2025 year-end; the program remains open.", "ongoing", "T1 Apple Q2 FY2025 业绩稿，股息与回购段：https://www.apple.com/newsroom/2025/05/apple-reports-second-quarter-results/", "T1 Apple Q2 FY2025 release, dividend and repurchase section: https://www.apple.com/newsroom/2025/05/apple-reports-second-quarter-results/", "T1 FY2025 Form 10-K，Item 5，p.19；Note 10，p.44。", "T1 FY2025 Form 10-K, Item 5, p.19 and Note 10, p.44.", "T1_company_official_disclosure", "FY2025 全公司 89.3 billion 回购绝大部分属于旧计划，不能全归入新授权。", "Most of Apple's USD 89.3 billion FY2025 repurchases belonged to prior authorizations and cannot all be assigned to the new plan.", "无到期日且仅部分使用，列 ongoing，不纳入评分。", "With no deadline and only partial utilization, this is ongoing and excluded from scoring."),
    promise("DIVIDEND_2025_4PCT", "2025-05-01", "2025-05-01", "Apple 董事会", "Apple Board of Directors", "资本回报", "Capital Return", "季度现金股息由 0.25 提至 0.26 美元／股，增幅 4%，于 2025-05-15 支付。", "Quarterly cash dividend increased from USD 0.25 to USD 0.26 per share, or 4%, payable on 2025-05-15.", "2025 年 5 月季度股息", "May 2025 quarterly dividend", "0.26 美元／股；同比提高 4.0%", "USD 0.26 per share; a 4.0% increase", "FY2025 10-K 确认季度股息 0.26 美元；全年支付股息及等价物 15,421.0 百万美元。", "FY2025 Form 10-K confirms the USD 0.26 quarterly dividend; annual dividends and equivalents paid were USD 15,421.0 million.", "met", "T1 Apple Q2 FY2025 业绩稿，股息段：https://www.apple.com/newsroom/2025/05/apple-reports-second-quarter-results/", "T1 Apple Q2 FY2025 release, dividend section: https://www.apple.com/newsroom/2025/05/apple-reports-second-quarter-results/", "T1 FY2025 Form 10-K，Item 7 p.25、Item 8 p.33。", "T1 FY2025 Form 10-K, Item 7 p.25 and Item 8 p.33.", "T1_company_official_disclosure", "15,421.0 百万美元是全年股息及等价物现金支出，不是单次普通股股息。", "USD 15,421.0 million is full-year dividends and equivalents paid, not the single common-stock dividend.", "股息率及支付节点兑现，判为 met。", "The dividend rate and payment event were delivered; scored met."),
    promise("NET_CASH_NEUTRAL", "2024-05-02；2025-05-01 重申", "2024-05-02; reiterated 2025-05-01", "Luca Maestri／Kevan Parekh", "Luca Maestri / Kevan Parekh", "长期资本配置", "Long-Term Capital Allocation", "继续维持“随着时间推进达到净现金中性”的目标。", "Maintain the goal of reaching net cash neutral over time.", "Over time；无截止日", "Over time; no deadline", "广义净现金逐步趋近零；未设分年度目标", "Broad net cash to approach zero over time; no annual milestones", "净现金由 FY2024 的 50,021.0 降至 FY2025 的 33,763.0 百万美元：现金及有价证券 132,420.0 − 总债务 98,657.0。方向明确但尚未归零。", "Broad net cash fell from USD 50,021.0 million in FY2024 to USD 33,763.0 million in FY2025: cash and marketable securities 132,420.0 less total debt 98,657.0. Clear progress, but not zero.", "ongoing", "T1 官方业绩会；T2 文字转录：https://tickertrends.io/transcripts/AAPL/Q2-earnings-transcript-2024 及 https://tickertrends.io/transcripts/AAPL.NE/Q2-earnings-transcript-2025", "T1 official earnings calls; T2 transcripts: https://tickertrends.io/transcripts/AAPL/Q2-earnings-transcript-2024 and https://tickertrends.io/transcripts/AAPL.NE/Q2-earnings-transcript-2025", "T1 FY2025 Form 10-K，Item 8 合并资产负债表 p.31、Note 4 pp.36–37、Note 9 pp.43–44。", "T1 FY2025 Form 10-K, Item 8 Consolidated Balance Sheets p.31, Note 4 pp.36-37 and Note 9 pp.43-44.", "T1_official_webcast_T2_transcript", "净现金下降是进展而非目标完成；不能自行添加截止期限，也不记 missed。", "Lower net cash is progress, not completion; no deadline may be invented and it is not missed.", "目标仍在进行，列 ongoing，不纳入兑现率。", "The goal remains in progress and is excluded from the achievement score."),
    promise("APPLE_2030_CARBON_NEUTRAL", "2020-07-21；2023-09-12 产品节点重申", "2020-07-21; product milestone reiterated 2023-09-12", "Apple／Lisa Jackson", "Apple / Lisa Jackson", "长期环境目标", "Long-Term Environmental Target", "到 2030 年全价值链及每件产品碳中和；先较 2015 年减排 75%，再以高质量碳信用处理剩余排放。", "Carbon neutrality across the value chain and for every product by 2030, cutting emissions 75% from 2015 before applying high-quality credits to residuals.", "2030 年末", "By 2030", "2030 碳中和；较 2015 年减排 75.0%", "Carbon neutral by 2030; 75.0% emissions reduction versus 2015", "截至 2025-04-16，全球温室气体排放较 2015 年已减少超过 60%，尚未达到 75% 路径目标或全产品碳中和。", "As of 2025-04-16, global greenhouse-gas emissions were down more than 60% from 2015, short of both the 75% pathway target and full product carbon neutrality.", "ongoing", "T1 Apple 2030 承诺：https://www.apple.com/newsroom/2020/07/apple-commits-to-be-100-percent-carbon-neutral-for-its-supply-chain-and-products-by-2030/ ；2023 产品公告：https://www.apple.com/newsroom/2023/09/apple-unveils-its-first-carbon-neutral-products/", "T1 Apple 2030 commitment: https://www.apple.com/newsroom/2020/07/apple-commits-to-be-100-percent-carbon-neutral-for-its-supply-chain-and-products-by-2030/ ; 2023 product announcement: https://www.apple.com/newsroom/2023/09/apple-unveils-its-first-carbon-neutral-products/", "T1 Apple 2025-04-16 环境进展：https://www.apple.com/newsroom/2025/04/apple-surpasses-60-percent-reduction-in-global-greenhouse-gas-emissions/", "T1 Apple environmental progress dated 2025-04-16: https://www.apple.com/newsroom/2025/04/apple-surpasses-60-percent-reduction-in-global-greenhouse-gas-emissions/", "T1_company_official_disclosure", "减排超过 60% 不等于已经碳中和；个别产品碳中和也不等于全产品目标完成。", "A reduction above 60% is not carbon neutrality; selected carbon-neutral products do not complete the all-product goal.", "2030 尚未到期，列 ongoing，不纳入评分。", "The 2030 target is not yet due and is excluded from scoring."),
    promise("PERSONALIZED_SIRI_DELAY", "2024-06-10", "2024-06-10", "Apple", "Apple", "AI 产品节点", "AI Product Milestone", "Apple Intelligence 于 2024 年秋季 beta 推出，个性化 Siri 的 personal context、onscreen awareness 与跨 App 操作在随后一年陆续提供。", "Apple Intelligence to launch in beta in fall 2024, with personalized Siri features including personal context, onscreen awareness and cross-app actions rolling out over the following year.", "2024 年秋季起及随后一年", "Fall 2024 and the following year", "特定个性化 Siri 功能在随后一年上线", "Specified personalized Siri features during the following year", "2025-03-07 公司承认需要比预期更长时间；2025-12-01 官方稿仍称更个性化 Siri 将于下一年推出，节点延期。", "On 2025-03-07 Apple acknowledged it would take longer than expected; a 2025-12-01 official release still placed the more personalized Siri in the following year, confirming delay.", "delayed", "T1 Apple Intelligence 官方公告：https://www.apple.com/newsroom/2024/06/introducing-apple-intelligence-for-iphone-ipad-and-mac/ ；T2 延期声明记录：http://kb.daringfireball.net/", "T1 Apple Intelligence announcement: https://www.apple.com/newsroom/2024/06/introducing-apple-intelligence-for-iphone-ipad-and-mac/ ; T2 delay statement record: http://kb.daringfireball.net/", "T1 Apple 2025-12-01 官方公告，Tim Cook 引述段：https://www.apple.com/newsroom/2025/12/john-giannandrea-to-retire-from-apple/", "T1 Apple official announcement dated 2025-12-01, Tim Cook quotation: https://www.apple.com/newsroom/2025/12/john-giannandrea-to-retire-from-apple/", "T1_official_announcement_T2_delay_report", "延期只针对特定个性化 Siri 功能，不能写成整个 Apple Intelligence 未发布。", "The delay applies to specified personalized Siri features, not the entire Apple Intelligence rollout.", "原定节奏未兑现且公司确认延期，计 0 分。", "The original cadence was not met and Apple confirmed delay; scored zero."),
    promise("APPLE_INTELLIGENCE_LANGUAGE_EXPANSION", "2025-02-21", "2025-02-21", "Apple", "Apple", "AI 产品节点", "AI Product Milestone", "2025 年 4 月随指定系统版本增加 8 种语言及新加坡／印度本地化英语，首次向欧盟 iPhone／iPad 开放，并扩展至 Vision Pro。", "In April 2025, add eight languages plus localized English for Singapore and India through specified OS releases, launch on EU iPhone/iPad and expand to Vision Pro.", "2025 年 4 月", "April 2025", "8 种新增语言、2 个本地化英语市场、欧盟及 Vision Pro 节点", "Eight new languages, two localized-English markets, EU and Vision Pro availability", "2025-03-31 已正式可用，覆盖承诺语言、欧盟及 Vision Pro，按期且略提前。", "Availability began on 2025-03-31 across the promised languages, EU and Vision Pro, on time and slightly early.", "met", "T1 Apple 2025-02-21 官方公告：https://www.apple.com/newsroom/2025/02/apple-intelligence-expands-to-more-languages-and-regions-in-april/", "T1 Apple official announcement dated 2025-02-21: https://www.apple.com/newsroom/2025/02/apple-intelligence-expands-to-more-languages-and-regions-in-april/", "T1 Apple 2025-03-31 官方公告：https://www.apple.com/newsroom/2025/03/apple-intelligence-features-expand-to-new-languages-and-regions-today/", "T1 Apple official announcement dated 2025-03-31: https://www.apple.com/newsroom/2025/03/apple-intelligence-features-expand-to-new-languages-and-regions-today/", "T1_company_official_disclosure", "该已兑现节点与个性化 Siri 延期是不同功能包，必须分开评分。", "This delivered milestone and the personalized-Siri delay are separate feature packages and must be scored separately.", "节点与覆盖范围兑现，判为 met。", "The timing and coverage were delivered; scored met."),
]
scored = [p for p in promises if p["status"] not in {"ongoing", "pending"}]
score = r1(sum(0 if p["status"] in {"missed", "delayed"} else 100 for p in scored) / len(scored)) if scored else None


def evidence(title_zh, title_en, url, scope_zh, scope_en):
    return {"title": B(title_zh, title_en), "url": url, "scope": B(scope_zh, scope_en)}

sources = [
    evidence("Apple FY2025 Form 10-K", "Apple FY2025 Form 10-K", "https://www.sec.gov/Archives/edgar/data/320193/000032019325000079/aapl-20250927.htm", "FY2023–FY2025 三年经营表及现金流量表，FY2024–FY2025 资产负债表、附注与风险；审计意见 pp.49–50。", "Three-year FY2023-FY2025 operations and cash flows, FY2024-FY2025 balance sheets, notes and risks; audit opinion pp.49-50."),
    evidence("Apple FY2023 Form 10-K", "Apple FY2023 Form 10-K", "https://www.sec.gov/Archives/edgar/data/320193/000032019323000106/aapl-20230930.htm", "FY2023 与 FY2022 比较资产负债表 p.30，为 FY2023 平均余额提供期初基数。", "FY2023 and FY2022 comparative balance sheet p.30, supplying opening balances for FY2023 averages."),
    evidence("Apple Q1 FY2024 业绩与活跃设备", "Apple Q1 FY2024 Results & Installed Base", "https://www.apple.com/newsroom/2024/02/apple-reports-first-quarter-results/", "官方活跃设备超过 22 亿节点及季度实际结果。", "Official installed base above 2.2 billion and quarterly actual results."),
    evidence("Apple Q2 FY2024 业绩与资本回报", "Apple Q2 FY2024 Results & Capital Return", "https://www.apple.com/newsroom/2024/05/apple-reports-second-quarter-results/", "110,000.0 百万美元回购授权、0.25 美元季度股息及季度实际结果。", "USD 110,000.0 million repurchase authorization, USD 0.25 quarterly dividend and quarterly actuals."),
    evidence("Apple Q3 FY2024 业绩", "Apple Q3 FY2024 Results", "https://www.apple.com/newsroom/2024/08/apple-reports-third-quarter-results/", "季度实际收入、Services、iPad 与毛利。", "Quarterly actual revenue, Services, iPad and gross profit."),
    evidence("Apple Q4 FY2024 业绩", "Apple Q4 FY2024 Results", "https://www.apple.com/newsroom/2024/10/apple-reports-fourth-quarter-results/", "季度实际结果及毛利率。", "Quarterly actual results and gross margin."),
    evidence("Apple Q1 FY2025 业绩", "Apple Q1 FY2025 Results", "https://www.apple.com/newsroom/2025/01/apple-reports-first-quarter-results/", "季度实际结果及大中华区压力。", "Quarterly actual results and Greater China pressure."),
    evidence("Apple Q2 FY2025 业绩与资本回报", "Apple Q2 FY2025 Results & Capital Return", "https://www.apple.com/newsroom/2025/05/apple-reports-second-quarter-results/", "100,000.0 百万美元回购授权、0.26 美元季度股息及季度实际结果。", "USD 100,000.0 million repurchase authorization, USD 0.26 quarterly dividend and quarterly actuals."),
    evidence("Apple Q3 FY2025 业绩", "Apple Q3 FY2025 Results", "https://www.apple.com/newsroom/2025/07/apple-reports-third-quarter-results/", "季度实际收入、毛利率及关税成本。", "Quarterly actual revenue, gross margin and tariff cost."),
    evidence("Apple Q4 FY2025 业绩", "Apple Q4 FY2025 Results", "https://www.apple.com/newsroom/2025/10/apple-reports-fourth-quarter-results/", "FY2025 Q4 实际收入、Services 与毛利率。", "FY2025 Q4 actual revenue, Services and gross margin."),
    evidence("Apple 2030 碳中和承诺", "Apple 2030 Carbon-Neutral Commitment", "https://www.apple.com/newsroom/2020/07/apple-commits-to-be-100-percent-carbon-neutral-for-its-supply-chain-and-products-by-2030/", "2030 全价值链碳中和与较 2015 年减排 75% 的长期路径。", "2030 value-chain carbon neutrality and 75% reduction pathway from 2015."),
    evidence("Apple 2025 环境进展", "Apple 2025 Environmental Progress", "https://www.apple.com/newsroom/2025/04/apple-surpasses-60-percent-reduction-in-global-greenhouse-gas-emissions/", "截至 2025-04-16 较 2015 年减排超过 60% 的实际进度。", "Actual emissions reduction above 60% from 2015 as of 2025-04-16."),
    evidence("Apple Intelligence 初始发布", "Apple Intelligence Introduction", "https://www.apple.com/newsroom/2024/06/introducing-apple-intelligence-for-iphone-ipad-and-mac/", "2024 年秋季 beta 与个性化 Siri 功能后续 rollout 节点。", "Fall 2024 beta and subsequent personalized-Siri rollout milestones."),
    evidence("Apple Intelligence 语言扩展承诺", "Apple Intelligence Language-Expansion Plan", "https://www.apple.com/newsroom/2025/02/apple-intelligence-expands-to-more-languages-and-regions-in-april/", "2025 年 4 月语言、欧盟与 Vision Pro 覆盖承诺。", "April 2025 language, EU and Vision Pro coverage commitments."),
    evidence("Apple Intelligence 语言扩展实际发布", "Apple Intelligence Language-Expansion Delivery", "https://www.apple.com/newsroom/2025/03/apple-intelligence-features-expand-to-new-languages-and-regions-today/", "2025-03-31 实际可用范围。", "Actual availability on 2025-03-31."),
    evidence("Apple 2025-12-01 Siri 最新节点", "Apple 2025-12-01 Siri Update", "https://www.apple.com/newsroom/2025/12/john-giannandrea-to-retire-from-apple/", "Tim Cook 对更个性化 Siri 下一年推出的最新官方表述。", "Tim Cook's latest official statement placing the more personalized Siri in the following year."),
    evidence("Yahoo Finance AAPL 历史行情", "Yahoo Finance AAPL Historical Prices", "https://finance.yahoo.com/quote/AAPL/history/", "参考股价为 2026-12-11 美元收盘价 338.65；仅作估值快照，不属于 10-K 财务数据。", "USD 338.65 closing-price snapshot dated 2026-12-11; valuation reference only, not Form 10-K financial data."),
]

data = {
    "meta": {
        "schemaVersion": "1.1",
        "ticker": "AAPL.US",
        "name": B("苹果公司", "Apple Inc."),
        "sector": B("消费科技 · 硬件生态与软件服务", "Consumer Technology · Hardware Ecosystem & Services"),
        "tagline": B("全球 22 亿台以上活跃设备筑起的封闭生态：以 75.4% 服务毛利率、负现金周期与巨额回购驱动每股复利", "A 2.2B+ active-device ecosystem pairing 75.4% Services gross margin, a negative cash cycle and relentless per-share compounding"),
        "moatSection": {"nav": B("生态与资本飞轮", "Ecosystem & Capital"), "title": B("封闭生态与资本配置如何映射至财务报表", "How Apple's Ecosystem & Capital Allocation Map Into Financials"), "note": B("拆解苹果从硬件入口到高毛利服务变现、负现金周期与巨额回购的底层财务机器，并用六项原数复算检验风险边界。", "Tracing how Apple turns hardware scale into high-margin Services, a negative cash cycle and per-share compounding, with six filing-based forensic tests.")},
        "accountingStandard": "US GAAP",
        "reportingCurrency": "USD",
        "tradingCurrency": "USD",
        "fxRateRmbToHkd": 1.0,
        "unit": "USD_Million",
        "unitLabel": B("百万美元", "USD Million"),
        "fiscalYears": YEARS,
        "latestMarketSnapshot": {"dilutedSharesMillion": diluted_shares[-1], "referenceSharePriceHkd": 338.65, "source": B("摊薄股数为 FY2025 Form 10-K，Item 8，Note 3，p.36 的加权平均摊薄股数 15,004.7 百万股，并非期末流通股数；参考股价为 Yahoo Finance 2026-12-11 美元收盘价 338.65。字段名沿用工作台兼容键，实际币种为 USD，换算乘数 1.0。", "Diluted shares are FY2025 weighted-average diluted shares of 15,004.7 million (Form 10-K, Item 8, Note 3, p.36), not period-end shares outstanding. The 338.65 reference price is Yahoo Finance's USD close on 2026-12-11. The legacy field name is retained for workbench compatibility; the actual currency is USD and the conversion multiplier is 1.0.")},
    },
    "behavioralMoat": [
        {"id": "ecosystem_services_flywheel", "title": B("封闭生态锁定 × 高毛利 Services 飞轮", "Closed-Ecosystem Lock-In x High-Margin Services Flywheel"), "psychologyLogic": B("硬件、操作系统、应用与支付的一体化降低跨设备摩擦，并提高迁移成本。超过 22 亿台活跃设备形成分发入口，App Store、iCloud、Apple Pay、AppleCare 与第三方授权在同一账户和支付关系中反复变现；用户购买的已不只是单台设备，而是可持续扩展的使用体验。", "Integrated hardware, operating systems, apps and payments reduce cross-device friction and raise switching costs. More than 2.2 billion active devices form a distribution gateway for the App Store, iCloud, Apple Pay, AppleCare and third-party licensing within one account and payment relationship. Customers buy an extensible experience rather than a stand-alone device."), "financialImpact": B("FY2025 Services 收入 109,158.0 百万美元，占集团 26.2%；毛利率 75.4%，毛利 82,314.0 百万美元，占集团毛利 42.2%。FY2023–FY2025 Services 毛利占比由 35.7% 升至 42.2%，显示利润结构持续向服务迁移，但监管集中度风险同步上升。", "FY2025 Services revenue was USD 109,158.0 million, or 26.2% of the group; its 75.4% gross margin generated USD 82,314.0 million, or 42.2% of group gross profit. The Services contribution rose from 35.7% in FY2023, confirming a profit-mix shift while increasing regulatory concentration risk."), "source": B("活跃设备：Apple Q1 FY2024 官方业绩稿第二段（2024-02-01）；财务：FY2025 Form 10-K，Item 7 pp.23–24、Item 8 p.29。", "Installed base: Apple Q1 FY2024 official release, second paragraph (2024-02-01); financials: FY2025 Form 10-K, Item 7 pp.23-24 and Item 8 p.29.")},
        {"id": "negative_ccc_supply_chain", "title": B("极致供应链议价权 × 负现金转换周期", "Supply-Chain Bargaining Power x Negative CCC"), "psychologyLogic": B("全球采购规模、标准化产品节奏与强渠道动销，使 Apple 能把库存压得很低，同时获得远长于自身收款周期的供应商账期。消费者与渠道先提供现金，供应商后收到货款，增长未必需要同比例垫付营运资金。", "Global procurement scale, standardized launch cadence and strong sell-through keep inventory lean while supplier payment terms extend well beyond customer collection. Cash arrives before suppliers are paid, so growth does not necessarily require proportionate working-capital funding."), "financialImpact": B("FY2025 DIO 12.2 天、DSO 32.1 天、DPO 130.5 天，CCC 为 −86.2 天；资本开支仅占收入 3.1%，自由现金流 98,767.0 百万美元。三年 CCC 均为负，但 DSO 从 27.5 天升至 32.1 天，是需要跟踪的边际变化。", "FY2025 DIO was 12.2 days, DSO 32.1 days and DPO 130.5 days, producing CCC of -86.2 days. CapEx was 3.1% of revenue and FCF USD 98,767.0 million. CCC was negative throughout, although DSO rising from 27.5 to 32.1 days warrants monitoring."), "source": B("FY2025 Form 10-K，Item 8 pp.29、31、33；FY2023 Form 10-K p.30；按平均余额及 Products 销售成本复算。", "FY2025 Form 10-K, Item 8 pp.29,31,33; FY2023 Form 10-K p.30; recomputed using average balances and Products cost of sales.")},
        {"id": "buyback_per_share_compounding", "title": B("Net Cash Neutral × 回购缩股机器", "Net Cash Neutral x the Repurchase Engine"), "psychologyLogic": B("轻资产供应链产生远超内部再投资需求的现金，管理层把多余资本持续返还股东。回购在盈利不变时减少分母，长期提升每股经济权益；其代价是账面权益与安全边际下降，因此必须与现金池和债务同步评估。", "An asset-light supply chain generates cash far beyond internal reinvestment needs, which management returns persistently. Repurchases reduce the share count and increase per-share economic ownership even without earnings growth. The trade-off is lower book equity and a thinner capital buffer, requiring joint analysis of cash and debt."), "financialImpact": B("FY2023–FY2025 回购现金支出合计 263,210.0 百万美元，加权平均摊薄股数由 15,812.5 降至 15,004.7 百万股，累计减少 5.1%。FY2025 平均权益 ROE 171.4%，部分来自回购压低权益分母；期末广义净现金仍有 33,763.0 百万美元，不能只看高 ROE 就断言偿债风险。", "FY2023-FY2025 repurchase cash outflows totaled USD 263,210.0 million, while weighted-average diluted shares fell 5.1% from 15,812.5 to 15,004.7 million. FY2025 average-equity ROE was 171.4%, partly because buybacks compressed the denominator. Broad net cash remained USD 33,763.0 million, so high ROE alone does not establish solvency risk."), "source": B("FY2025 Form 10-K，Item 5 p.19、Item 7 p.25、Item 8 pp.29、31、33、36、43–44、Note 10 p.44。", "FY2025 Form 10-K, Item 5 p.19, Item 7 p.25, Item 8 pp.29,31,33,36,43-44 and Note 10 p.44.")},
    ],
    "historicalFinancials": {
        "revenueMix": [{"label": B("硬件产品（Products）", "Products"), "value": income["revenueProducts"][-1]}, {"label": B("高毛利服务（Services）", "Services"), "value": income["revenueServices"][-1]}],
        "incomeStatement": income,
        "balanceSheet": balance,
        "cashFlow": cash,
        "operationalKPIs": kpis,
        "citations": {
            "incomeStatement": B("FY2025 Form 10-K，Item 8，合并经营表 p.29；Item 7 Gross Margin pp.23–24；Note 13 pp.46–48。金额为百万美元，费用以正数列示。", "FY2025 Form 10-K, Item 8, Consolidated Statements of Operations p.29; Item 7 Gross Margin pp.23-24; Note 13 pp.46-48. USD million; expenses shown as positive amounts."),
            "balanceSheetAndNotes": B("FY2025 Form 10-K，Item 8，合并资产负债表 p.31，Note 2 p.35、Note 4 pp.36–39、Note 8 pp.41–42、Note 9 pp.43–44；FY2023 Form 10-K p.30。广义投资字段为流动＋非流动有价证券；租赁字段仅含 ASC 842 经营租赁，FY2025 另有融资租赁负债 1,230.0 及融资租赁 ROU 资产 1,033.0，不混入。", "FY2025 Form 10-K, Item 8, Consolidated Balance Sheets p.31, Note 2 p.35, Note 4 pp.36-39, Note 8 pp.41-42 and Note 9 pp.43-44; FY2023 Form 10-K p.30. Investments combine current and non-current marketable securities. Lease fields contain ASC 842 operating leases only; FY2025 finance-lease liabilities of 1,230.0 and finance ROU assets of 1,033.0 are disclosed separately and excluded."),
            "cashFlowAndLeaseOutflow": B("FY2025 Form 10-K，Item 8，合并现金流量表 p.33。CapEx、股息与回购按正数绝对值存储；ASC 842 经营租赁固定现金付款已含在 OCF，不另作 IFRS 16 式重复扣减。", "FY2025 Form 10-K, Item 8, Consolidated Statements of Cash Flows p.33. CapEx, dividends and repurchases are positive absolute values. Fixed ASC 842 operating-lease cash payments already sit in OCF and are not deducted again in an IFRS 16-style adjustment."),
            "operationalKPIs": B("CCC 使用平均存货、平均 trade AR、平均 AP 与 365 天；DIO/DPO 分母为 Products 销售成本，DSO 分母为总收入。ROE 使用期初、期末平均权益。FY2022 基数见 FY2023 Form 10-K p.30。", "CCC uses average inventory, average trade AR, average AP and 365 days. DIO/DPO use Products cost of sales; DSO uses total revenue. ROE uses average opening and closing equity. FY2022 baselines come from FY2023 Form 10-K, p.30."),
        },
    },
    "fieldSources": field_sources,
    "calculationBaselines": {"FY2022": baseline},
    "forensicChecks": forensics,
    "managementCredibility": {
        "overallScorePct": score,
        "verdict": B("15 个公开承诺包中，12 个已到期并可评分：8 个 met、3 个 exceeded、1 个 delayed，平均分 91.7；1000 亿美元新回购、Net Cash Neutral 与 2030 碳中和仍在进行，不纳入分母。季度指引均保留 T1 官方业绩会与 T2 文字转录的双层证据，实际结果由 T1 官方披露核验；未虚构年度总营收指引。", "Of 15 public commitment packages, 12 are due and scored: eight met, three exceeded and one delayed, averaging 91.7. The new USD 100 billion authorization, Net Cash Neutral and Apple 2030 remain ongoing and are excluded. Quarterly guidance retains T1 official-call and T2 transcript evidence, with T1 actuals; no annual total-revenue guidance is invented."),
        "promises": promises,
    },
    "dcfAssumptionsBase": {
        "projectionYears": 5,
        "revenueCagr5YrBasePct": 6.0,
        "grossMarginTargetPct": 47.0,
        "ebitMarginTargetPct": 32.0,
        "effectiveTaxRatePct": 16.5,
        "capexPctOfRevenue": 3.0,
        "daPctOfRevenue": 2.8,
        "nwcChangePctOfRevenueDelta": 0.0,
        "waccBasePct": 8.5,
        "terminalGrowthPct": 3.0,
        "comparableMultiples": {"peers": ["Microsoft (MSFT)", "Alphabet (GOOGL)", "Meta (META)", "Samsung (005930.KS)"], "targetPERange": [24, 32], "targetEvEbitdaRange": [18, 24]},
        "rationale": B("以上均为研究者基准情景，不是公司指引或一致预期。6.0% 收入 CAGR 反映服务渗透与硬件成熟并存；47.0% 毛利率、32.0% EBIT 率接近 FY2025 实际；16.5% 税率略高于 FY2025 的 15.6%，不把 FY2024 欧盟 State Aid 一次性税项常态化。尽管 CCC 为负，增量营运资金投资设为收入的 0.0%，避免把供应商融资释放永久资本化。WACC 8.5%、永续增长 3.0% 对成熟平台采用中性假设。参考价 338.65 对 FY2025 摊薄 EPS 7.46 约 45.4x，明显高于 24–32x 情景区间，估值已隐含很强的持续性，不能仅凭高 ROE 推断便宜。", "These are researcher assumptions, not company guidance or consensus. The 6.0% revenue CAGR balances Services penetration with hardware maturity; 47.0% gross and 32.0% EBIT margins are near FY2025 actuals. The 16.5% tax rate sits above FY2025's 15.6% and does not normalize FY2024's one-off EU State Aid charge. Despite negative CCC, incremental NWC investment is set to 0.0% of the revenue delta to avoid capitalizing perpetual supplier-financing release. WACC of 8.5% and terminal growth of 3.0% are neutral mature-platform assumptions. At USD 338.65, the reference price is about 45.4x FY2025 diluted EPS of 7.46, well above the 24-32x scenario range and already embedding substantial durability; high ROE alone does not imply cheapness."),
    },
    "evidenceSources": sources,
}

# Fail fast on accidental non-finite numbers before serializing.
def assert_finite(value, path="$"):
    if isinstance(value, dict):
        for key, child in value.items():
            assert_finite(child, f"{path}.{key}")
    elif isinstance(value, list):
        for index, child in enumerate(value):
            assert_finite(child, f"{path}[{index}]")
    elif isinstance(value, float):
        assert math.isfinite(value), path

assert_finite(data)
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(f"Wrote {OUT}")
print(f"Fiscal years: {', '.join(YEARS)}; forensic checks: {len(forensics)}; promises: {len(promises)}; score: {score}")
