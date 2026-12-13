"""Build the bilingual Pop Mart data package from audited annual-report extraction notes.
Only standard-library modules are used. Values are never filled with estimates.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "research" / "raw-notes"
OUT = ROOT / "data" / "companies" / "9992.HK.json"
YEARS = ["FY2022", "FY2023", "FY2024"]
DOCS = [json.loads((RAW / f"fy{year}_extraction.json").read_text(encoding="utf-8")) for year in (2022, 2023, 2024)]
MGMT = json.loads((RAW / "management_and_behavior_evidence.json").read_text(encoding="utf-8"))
QUOTE = json.loads((RAW / "quote_9992.json").read_text(encoding="utf-8"))


def node(doc, path):
    current = doc
    for part in path.split("."):
        current = current[part]
    return current


def value(doc, path):
    current = node(doc, path)
    return current.get("value") if isinstance(current, dict) else current


def source(doc, path, topic):
    current = node(doc, path)
    evidence = current.get("source", current) if isinstance(current, dict) else {}
    pages = evidence.get("printedPage", evidence.get("printedPages"))
    if pages is None:
        page_text = "page not stated"
    elif isinstance(pages, list):
        page_text = "pp." + ", ".join(str(page) for page in pages)
    else:
        page_text = f"p.{pages}"
    year = "FY2022" if doc is DOCS[0] else "FY2023" if doc is DOCS[1] else "FY2024"
    return {
        "zh": f"{year} 年报 {page_text}，{topic['zh']}。",
        "en": f"{year} Annual Report, {page_text}, {topic['en']}."
    }


data = {
    "meta": {
        "schemaVersion": "1.0", "ticker": "9992.HK",
        "name": {"zh": "泡泡玛特", "en": "Pop Mart International Group"},
        "sector": {"zh": "可选消费 · IP 潮玩零售", "en": "Consumer Discretionary · IP Toy Retail"},
        "tagline": {
            "zh": "情绪消费定价权与全球直营扩张驱动的高毛利 IP 平台，以租赁还原现金流与附注证据检验增长成色",
            "en": "High-margin global IP retail driven by emotional pricing power and DTC expansion, audited through lease-adjusted cash flows and note-level evidence"
        },
        "moatSection": {
            "nav": {"zh": "商业与心理驱动", "en": "Drivers & Moat"},
            "title": {"zh": "消费心理机制如何映射至财务报表", "en": "How Consumer Psychology Maps Into Financial Statements"},
            "note": {
                "zh": "以行为经济学拆解盲盒与 IP 定价逻辑，并用三年经审计经营与利润率数据交叉验证。",
                "en": "Framing blind-box and IP pricing mechanics through behavioral economics, cross-checked against audited operating and margin metrics."
            }
        },
        "accountingStandard": "IFRS", "reportingCurrency": "RMB", "tradingCurrency": "HKD",
        "fxRateRmbToHkd": 1.08, "unit": "RMB_Million",
        "unitLabel": {"zh": "百万元人民币", "en": "RMB Million"}, "fiscalYears": YEARS,
        "latestMarketSnapshot": {
            "dilutedSharesMillion": value(DOCS[2], "shareData.weightedAverageDilutedShares"),
            "referenceSharePriceHkd": QUOTE["data"]["price"],
            "source": {
                "zh": "摊薄股数为 FY2024 年报附注13(b) p.263 的加权平均摊薄股数 1,332.1 百万股，并非期末法定股本；参考价 134.5 来自 Wind 2026-12-12 最新成交价快照，数据源 currency 字段为 null，港元解释依 HKEX 交易口径。人民币兑港元 1.08 仅为估值情景假设。",
                "en": "Diluted shares are FY2024 weighted-average diluted shares of 1,332.1 million (Annual Report Note 13(b), p.263), not period-end issued capital. The 134.5 reference quote is Wind's latest-price snapshot dated 2026-12-12; its currency field is null, so the HKD interpretation follows HKEX trading convention. RMB/HKD 1.08 is a valuation scenario assumption only."
            }
        }
    },
    "behavioralMoat": [
        {
            "id": "skinner_box",
            "title": {"zh": "间歇性随机奖励与高频会员触达", "en": "Variable-Ratio Reward Loop & Member Engagement"},
            "psychologyLogic": {
                "zh": "统一外包装与拆盒前未知的款式分布构成了经典的间歇性随机强化机制。以常规 12 款与 1/144 隐藏款概率做条件测算，单次端盒（12 抽）命中隐藏款概率仅约 8.0%，累计 144 抽命中概率约 63.3%。这种低门槛、不确定性的开盒体验有效提升了门店与抽盒机的互动频次（具体隐藏款概率因系列而异）。",
                "en": "Uniform packaging paired with undisclosed item allocation creates an intermittent variable-reward loop. Under a conditional 1/144 benchmark, 12 independent draws yield an ~8.0% probability of hitting a secret edition (63.3% across 144 draws), sustaining high engagement across retail stores and digital box-draw machines (actual odds vary by series)."
            },
            "financialImpact": {
                "zh": "中国内地累计注册会员由 FY2022 的 26.0 百万人扩张至 FY2024 的 46.1 百万人（会员贡献销售额达 92.7%），同期销售及分销费用率由 31.9% 下降至 28.0%，体现显著渠道经营杠杆。值得注意的是，新客涌入背景下年度会员复购率由 50.7% 微降至 49.4%，后续需持续跟踪老客留存与单客频次。",
                "en": "Mainland registered members expanded from 26.0M in FY2022 to 46.1M in FY2024 (contributing 92.7% of sales), while selling and distribution expenses fell from 31.9% to 28.0% of revenue on strong operating leverage. Notably, annual member repeat-purchase rate edged down from 50.7% to 49.4% amid rapid user acquisition, making cohort retention a key metric to monitor."
            },
            "source": {
                "zh": "FY2022 年报 p.12、p.178；FY2023 年报 p.13、p.180；FY2024 年报 p.16、p.188；2020 招股书 p.219。",
                "en": "FY2022 Annual Report pp.12, 178; FY2023 pp.13, 180; FY2024 pp.16, 188; 2020 Prospectus p.219."
            }
        },
        {
            "id": "emotional_luxury",
            "title": {"zh": "情绪轻奢定价权与全球毛利率跃迁", "en": "Emotional Pricing Power & Global Margin Expansion"},
            "psychologyLogic": {
                "zh": "潮玩手办与毛绒包挂在年轻消费群体中兼具即时情绪慰藉与社交识别属性（“可负担的情绪轻奢”），使产品定价脱离传统制造业的原材料成本加成逻辑，转而由 IP 情感溢价与海外本地化零售溢价主导。",
                "en": "Collectible figures and vinyl-plush bag charms function as both instant emotional gratification and social currency ('affordable emotional luxury'), detaching retail pricing from raw BOM manufacturing cost in favor of IP affinity and direct-to-consumer international pricing power."
            },
            "financialImpact": {
                "zh": "集团整体毛利率由 FY2022 的 57.5% 跃升至 FY2024 的 66.8%（内地毛利率升至 63.9%，港澳台及海外高达 71.3%）。定量拆解 FY2024 毛利率 +5.5pp 的涨幅：高毛利海外收入占比由 16.9% 升至 38.9% 带来约 +0.9pp 的区域结构贡献，其余约 +4.6pp 核心源自各区域内部的供应链优化与定价毛利提升。",
                "en": "Group gross margin expanded from 57.5% in FY2022 to 66.8% in FY2024 (Mainland 63.9%; HKMT & Overseas 71.3%). Decomposing FY2024's +5.5pp gross-margin gain: geographic mix shift (overseas revenue share rising from 16.9% to 38.9%) contributed ~+0.9pp, while within-region pricing and supply-chain gains drove the remaining ~+4.6pp."
            },
            "source": {
                "zh": "FY2022 年报 p.14；FY2023 年报 p.16；FY2024 年报 p.20（区域组合与区内改善按披露分部收入与毛利率复算）。",
                "en": "FY2022 Annual Report p.14; FY2023 p.16; FY2024 p.20 (geographic mix bridge recomputed from disclosed segment revenues and margins)."
            }
        },
        {
            "id": "collection_lifecycle",
            "title": {"zh": "系列收集机制、品类破圈与 IP 周期延展", "en": "Set-Completion Drive, Category Expansion & IP Lifecycle"},
            "psychologyLogic": {
                "zh": "12 款成套的系列化设计激发收藏者的补齐动机（如整盒端购与社群换娃），而从静态 PVC 手办向搪胶毛绒挂件、MEGA 珍藏系列及主题乐园的跨品类延展，将单一桌面摆件拓展至高频日常穿搭场景，显著拉长了头部 IP 的商业变现半径。",
                "en": "Serialized 12-design sets incentivize full-box purchases and community trading, while category expansion from static PVC figures into wearable vinyl-plush charms, MEGA collectibles, and theme-park experiences shifts IP consumption into high-visibility daily lifestyle scenarios."
            },
            "financialImpact": {
                "zh": "毛绒品类收入在 FY2024 爆发式增长 1,289.0% 至 2,832.1 百万元，直接带动 THE MONSTERS（Labubu）收入由 FY2022 的 263.0 百万元跃升至 3,040.7 百万元。硬币的另一面是头部效应再度集中：Top 1 IP 收入占比由 16.3% 升至 23.3%，Top 5 升至 65.3%，构成核心排雷关注点。",
                "en": "Plush revenue surged 1,289.0% YoY to RMB 2,832.1M in FY2024, propelling THE MONSTERS (Labubu) from RMB 263.0M in FY2022 to RMB 3,040.7M. Conversely, breakout success re-concentrated the portfolio: Top 1 IP share climbed from 16.3% to 23.3% and Top 5 reached 65.3%, establishing a primary forensic watchpoint."
            },
            "source": {
                "zh": "FY2022 年报 p.20；FY2023 年报 p.22；FY2024 年报 pp.11、26–27；2020 招股书 pp.150、219、238。",
                "en": "FY2022 Annual Report p.20; FY2023 p.22; FY2024 pp.11, 26–27; 2020 Prospectus pp.150, 219, 238."
            }
        }
    ],
    "historicalFinancials": {
        "incomeStatement": {}, "balanceSheet": {}, "cashFlow": {}, "operationalKPIs": {},
        "citations": {
            "incomeStatement": {
                "zh": "FY2022 年报 pp.14、20、25、178、244、290；FY2023 年报 pp.16、22、27、180、245、296；FY2024 年报 pp.20、26、31、188、256、263。金额为人民币百万元，费用由正数列示。",
                "en": "FY2022 Annual Report pp.14,20,25,178,244,290; FY2023 pp.16,22,27,180,245,296; FY2024 pp.20,26,31,188,256,263. RMB million; expenses shown as positive amounts."
            },
            "balanceSheetAndNotes": {
                "zh": "FY2022 年报 pp.180–181、257、277、280、282–283、291、294；FY2023 年报 pp.182–183、255、257、276、281–284、292、295、299–300；FY2024 年报 pp.190–191、267、269、289、294、297、313。",
                "en": "FY2022 Annual Report pp.180–181,257,277,280,282–283,291,294; FY2023 pp.182–183,255,257,276,281–284,292,295,299–300; FY2024 pp.190–191,267,269,289,294,297,313."
            },
            "cashFlowAndLeaseOutflow": {
                "zh": "FY2022 年报 pp.185–186、259；FY2023 年报 pp.187–188、259；FY2024 年报 pp.195–196、271、314。租赁字段为融资现金流总额，不把利息费用冒充现金利息。",
                "en": "FY2022 Annual Report pp.185–186,259; FY2023 pp.187–188,259; FY2024 pp.195–196,271,314. Lease figures are total financing cash outflows; interest expense is not treated as cash interest paid."
            },
            "operationalKPIs": {
                "zh": "FY2022 年报 pp.12、20；FY2023 年报 pp.13–14、22；FY2024 年报 pp.14、16、26。会员为中国内地口径；海外门店含合营，FY2022 另含加盟。自主及独家 IP 在 FY2023 采用 Artist IPs 合并口径，FY2024 未按该精确名称披露，故为 null。",
                "en": "FY2022 Annual Report pp.12,20; FY2023 pp.13–14,22; FY2024 pp.14,16,26. Members are Mainland China only. Overseas stores include JVs and, in FY2022, franchises. FY2023 uses the combined Artist IPs basis; FY2024 has no exact proprietary-and-exclusive IP measure and is therefore null."
            }
        }
    },
    "fieldSources": {"incomeStatement": {}, "balanceSheet": {}, "cashFlow": {}, "operationalKPIs": {}}
}

TOPICS = {
    "incomeStatement": {"zh": "综合损益表及管理层讨论", "en": "consolidated income statement and MD&A"},
    "balanceSheet": {"zh": "综合资产负债表及附注", "en": "consolidated balance sheet and notes"},
    "cashFlow": {"zh": "综合现金流量表及附注", "en": "consolidated cash flow statement and notes"},
    "operationalKPIs": {"zh": "管理层讨论与分析—经营指标", "en": "MD&A operating metrics"}
}


def add(section, field, paths, topic=None, transforms=None):
    values, citations = [], []
    for index, doc in enumerate(DOCS):
        values.append(value(doc, paths[index]) if paths[index] else None)
        citations.append(source(doc, paths[index], topic or TOPICS[section]) if paths[index] else {"zh": "未披露。", "en": "Not disclosed."})
    if transforms:
        values = [transforms[index](values[index]) if values[index] is not None else None for index in range(3)]
    data["historicalFinancials"][section][field] = values
    data["fieldSources"][section][field] = citations


add("incomeStatement", "revenueTotal", ["incomeStatement.revenueTotal", "incomeStatement.totalRevenue", "incomeStatement.revenueTotal"])
add("incomeStatement", "revenueMainland", ["incomeStatement.revenueMainlandChina", "incomeStatement.mainlandChinaRevenue", "incomeStatement.mainlandChinaRevenue"])
add("incomeStatement", "revenueOverseasAndHKMT", ["incomeStatement.revenueHongKongMacaoTaiwanOverseas", "incomeStatement.hkMacaoTaiwanOverseasRevenue", "incomeStatement.hongKongMacaoTaiwanAndOverseasRevenue"])
add("incomeStatement", "costOfSales", ["incomeStatement.costOfSales"] * 3)
add("incomeStatement", "grossProfit", ["incomeStatement.grossProfit"] * 3)
add("incomeStatement", "grossMarginPct", ["incomeStatement.grossMarginOverall", "incomeStatement.grossProfitMargins.overallPercent", "incomeStatement.overallGrossMargin"])
add("incomeStatement", "grossMarginMainlandPct", ["incomeStatement.grossMarginMainlandChina", "incomeStatement.grossProfitMargins.mainlandChinaPercent", "incomeStatement.mainlandChinaGrossMargin"])
add("incomeStatement", "grossMarginOverseasPct", ["incomeStatement.grossMarginHongKongMacaoTaiwanOverseas", "incomeStatement.grossProfitMargins.hkMacaoTaiwanOverseasPercent", "incomeStatement.hongKongMacaoTaiwanAndOverseasGrossMargin"])
add("incomeStatement", "sellingAndDistributionExp", ["incomeStatement.distributionAndSellingExpenses"] * 3)
add("incomeStatement", "adminExp", ["incomeStatement.generalAndAdministrativeExpenses"] * 3)
add("incomeStatement", "operatingProfitEBIT", ["incomeStatement.operatingProfitOrEBIT", "incomeStatement.operatingProfitEBIT", "incomeStatement.operatingProfitEbit"])
add("incomeStatement", "netProfitIFRS", ["incomeStatement.ifrsNetProfit"] * 3)
add("incomeStatement", "netProfitNonIFRS", ["incomeStatement.nonIfrsAdjustedNetProfit"] * 3)
add("incomeStatement", "shareBasedCompensation", ["incomeStatement.shareBasedPaymentExpense", "incomeStatement.shareBasedCompensationSBC", "incomeStatement.shareBasedCompensation"])
add("incomeStatement", "depreciationPPE", ["incomeStatement.depreciationPpe", "incomeStatement.depreciationAndAmortisation.ppeDepreciation", "incomeStatement.depreciationOfPropertyPlantAndEquipment"])
add("incomeStatement", "depreciationROUAssets_IFRS16", ["incomeStatement.depreciationRouExpense", "incomeStatement.depreciationAndAmortisation.rouDepreciation", "incomeStatement.depreciationOfRightOfUseAssets"])
add("incomeStatement", "amortizationIntangibles", ["incomeStatement.amortisationIntangibleAssets", "incomeStatement.depreciationAndAmortisation.intangibleAssetsAmortisation", "incomeStatement.amortisationOfIntangibleAssets"])

income = data["historicalFinancials"]["incomeStatement"]
income["operatingMarginPct"] = [round(income["operatingProfitEBIT"][i] / income["revenueTotal"][i] * 100, 1) for i in range(3)]
data["fieldSources"]["incomeStatement"]["operatingMarginPct"] = [{"zh": f"{year} 经营利润 ÷ 总收入复算。", "en": f"Recomputed as {year} operating profit divided by total revenue."} for year in YEARS]

add("balanceSheet", "cashAndEquivalents", ["balanceSheet.cashAndCashEquivalents", "balanceSheet.cashTermDepositsAndShortTermInvestments.cashAndCashEquivalents", "balanceSheet.cashAndCashEquivalents"])
term_paths = ["balanceSheet.termDepositsOverThreeMonthsWithinOneYear", "balanceSheet.cashTermDepositsAndShortTermInvestments.termDepositsOverThreeMonthsWithinOneYear", "balanceSheet.termDepositsOverThreeMonthsAndWithinOneYear"]
invest_paths = ["balanceSheet.shortTermInvestments", "balanceSheet.cashTermDepositsAndShortTermInvestments.shortTermInvestments", "balanceSheet.shortTermInvestments"]
data["historicalFinancials"]["balanceSheet"]["termDepositsAndShortTermInvestments"] = [round(value(DOCS[i], term_paths[i]) + value(DOCS[i], invest_paths[i]), 1) for i in range(3)]
data["fieldSources"]["balanceSheet"]["termDepositsAndShortTermInvestments"] = [source(DOCS[i], term_paths[i], TOPICS["balanceSheet"]) for i in range(3)]
add("balanceSheet", "tradeReceivables", ["balanceSheet.tradeReceivablesNet", "balanceSheet.tradeReceivables.netValue", "balanceSheet.tradeReceivablesNet"])
add("balanceSheet", "inventoryGross", ["balanceSheet.inventoryGross", "balanceSheet.inventories.grossValue", "balanceSheet.inventoryGross"])
add("balanceSheet", "inventoryProvision", ["balanceSheet.inventoryImpairmentAllowance", "balanceSheet.inventories.impairmentProvisionBalance", "balanceSheet.inventoryImpairmentAllowance"])
add("balanceSheet", "inventoryNet", ["balanceSheet.inventoryNet", "balanceSheet.inventories.netValue", "balanceSheet.inventoryNet"])
add("balanceSheet", "rightOfUseAssets_IFRS16", ["balanceSheet.rightOfUseAssets"] * 3)
add("balanceSheet", "intangibleAssets", ["balanceSheet.intangibleAssets"] * 3)
add("balanceSheet", "tradePayables", ["balanceSheet.tradePayables"] * 3)
add("balanceSheet", "contractLiabilities", ["balanceSheet.contractLiabilities"] * 3)
add("balanceSheet", "bankBorrowingsTotal", ["balanceSheet.bankBorrowings"] * 3)
add("balanceSheet", "leaseLiabilitiesTotal_IFRS16", ["balanceSheet.leaseLiabilitiesTotal", "balanceSheet.leaseLiabilities.total", "balanceSheet.leaseLiabilitiesTotal"])
add("balanceSheet", "totalEquity", ["balanceSheet.totalEquity"] * 3)

add("cashFlow", "operatingCashFlow_IFRS", ["cashFlow.netCashGeneratedFromOperatingActivities", "cashFlow.netCashGeneratedFromOperatingActivitiesOCF", "cashFlow.netCashGeneratedFromOperatingActivities"])
add("cashFlow", "capexPPE", ["cashFlow.capexPpe", "cashFlow.capitalExpenditures.ppePurchases", "cashFlow.purchasesOfPropertyPlantAndEquipment"])
add("cashFlow", "capexIntangibles", ["cashFlow.capexIntangibleAssets", "cashFlow.capitalExpenditures.intangibleAssetPurchases", "cashFlow.purchasesOfIntangibleAssets"])
add("cashFlow", "leasePrincipalAndInterestPaid_IFRS16", ["cashFlow.ifrs16LeasePayments.combinedFinancingCashOutflow", "cashFlow.ifrs16LeasePayments.totalFinancingCashOutflow", "cashFlow.totalLeaseLiabilityCashPayment"])
add("cashFlow", "dividendsPaid", ["cashFlow.dividendsPaid", "cashFlow.dividends.cashPaidPerCashFlowStatement", "cashFlow.dividendsPaidCashFlow"])
add("cashFlow", "shareBuybacks", ["cashFlow.shareRepurchaseCashPaid", "cashFlow.shareRepurchases.cashPaid", "cashFlow.purchaseOfOwnShares"])
cf = data["historicalFinancials"]["cashFlow"]
cf["leaseAdjustedOCF"] = [round(cf["operatingCashFlow_IFRS"][i] - cf["leasePrincipalAndInterestPaid_IFRS16"][i], 1) for i in range(3)]
cf["freeCashFlow_LeaseAdjusted"] = [round(cf["leaseAdjustedOCF"][i] - cf["capexPPE"][i] - cf["capexIntangibles"][i], 1) for i in range(3)]
for field in ("leaseAdjustedOCF", "freeCashFlow_LeaseAdjusted"):
    data["fieldSources"]["cashFlow"][field] = [{"zh": f"{year} 经营现金流、租赁付款及资本开支复算。", "en": f"Recomputed from {year} OCF, lease payments and capital expenditure."} for year in YEARS]

add("operationalKPIs", "registeredMembersMillion", ["operatingKpis.registeredMembers", "operatingMetrics.registeredMembers", "operatingKpis.registeredMembersMainlandChina"])
add("operationalKPIs", "memberRepeatPurchaseRatePct", ["operatingKpis.memberRepeatPurchaseRate", "operatingMetrics.memberRepeatPurchaseRatePercent", "operatingKpis.memberRepeatPurchaseRate"])
add("operationalKPIs", "proprietaryAndExclusiveIPRevenuePct", ["ipConcentration.proprietaryAndExclusiveLicensedIpRevenueShare", "operatingMetrics.proprietaryAndExclusiveIpRevenueSharePercent", "operatingKpis.proprietaryAndExclusiveIpRevenueShare"])
add("operationalKPIs", "top1IPRevenuePct", ["ipConcentration.top1IpShare", "operatingMetrics.top1IpRevenueSharePercent", "operatingKpis.top1IpRevenueShare"])
add("operationalKPIs", "top5IPsRevenuePct", ["ipConcentration.top5IpShare", "operatingMetrics.top5IpRevenueSharePercent", "operatingKpis.top5IpRevenueShare"])
add("operationalKPIs", "mainlandRetailStores", ["operatingKpis.mainlandChinaStores", "operatingMetrics.storeCounts.mainlandChinaPhysicalStores", "operatingKpis.mainlandChinaStoreCount"])
add("operationalKPIs", "overseasRetailStores", ["operatingKpis.hongKongMacaoTaiwanOverseasStoresIncludingJvFranchise", "operatingMetrics.storeCounts.hkMacaoTaiwanOverseasPhysicalStoresIncludingJointVentures", "operatingKpis.hongKongMacaoTaiwanAndOverseasStoreCount"])

ip_paths = ["ipConcentration.top5Ip", "operatingMetrics.topFiveIpDetails", "topFiveIps.items"]
data["ipPortfolio"] = []
for i, year in enumerate(YEARS):
    items = []
    for item in node(DOCS[i], ip_paths[i]):
        evidence = item.get("source", item)
        page = evidence.get("printedPage", "not stated")
        items.append({
            "name": item.get("name", item.get("ipName", item.get("ip"))),
            "revenue": item.get("revenueRmbMillion", item.get("revenue")),
            "revenueSharePct": item.get("revenueSharePercent", item.get("revenueShare")),
            "source": {
                "zh": f"{year} 年报 p.{page}，按 IP 划分的收入。",
                "en": f"{year} Annual Report, p.{page}, revenue by IP."
            }
        })
    data["ipPortfolio"].append({"year": year, "items": items})

data["calculationBaselines"] = {
    "FY2021": {
        "revenueTotal": 4490.7, "inventoryNet": 788.8, "tradeReceivables": 171.3,
        "source": {"zh": "FY2022 年报比较列：收入 p.178、贸易应收 p.277、存货 p.280。", "en": "FY2022 Annual Report comparative columns: revenue p.178, trade receivables p.277, inventories p.280."}
    }
}

bs = data["historicalFinancials"]["balanceSheet"]
kpi = data["historicalFinancials"]["operationalKPIs"]
prev_revenue = [data["calculationBaselines"]["FY2021"]["revenueTotal"]] + income["revenueTotal"][:-1]
prev_inventory = [data["calculationBaselines"]["FY2021"]["inventoryNet"]] + bs["inventoryNet"][:-1]
prev_ar = [data["calculationBaselines"]["FY2021"]["tradeReceivables"]] + bs["tradeReceivables"][:-1]
prev_overseas = [None] + income["revenueOverseasAndHKMT"][:-1]
growth = lambda current, prior: round((current / prior - 1) * 100, 1) if current is not None and prior else None
metrics = {
    "inventoryGrowthPct": [growth(bs["inventoryNet"][i], prev_inventory[i]) for i in range(3)],
    "revenueGrowthPct": [growth(income["revenueTotal"][i], prev_revenue[i]) for i in range(3)],
    "dioDays": [round((prev_inventory[i] + bs["inventoryNet"][i]) / 2 / income["costOfSales"][i] * 365, 1) for i in range(3)],
    "provisionRatePct": [round(bs["inventoryProvision"][i] / bs["inventoryGross"][i] * 100, 1) for i in range(3)],
    "nonIfrsGapPct": [round((income["netProfitNonIFRS"][i] / income["netProfitIFRS"][i] - 1) * 100, 1) for i in range(3)],
    "sbcToNetIfsPct": [round(income["shareBasedCompensation"][i] / income["netProfitIFRS"][i] * 100, 1) for i in range(3)],
    "receivablesGrowthPct": [growth(bs["tradeReceivables"][i], prev_ar[i]) for i in range(3)],
    "overseasRevenueGrowthPct": [growth(income["revenueOverseasAndHKMT"][i], prev_overseas[i]) if prev_overseas[i] else None for i in range(3)],
    "dsoDays": [round((prev_ar[i] + bs["tradeReceivables"][i]) / 2 / income["revenueTotal"][i] * 365, 1) for i in range(3)],
    "leaseLiabilitiesToEbitX": [round(bs["leaseLiabilitiesTotal_IFRS16"][i] / income["operatingProfitEBIT"][i], 2) for i in range(3)]
}
series = {
    "cashQuality": [round(cf["leaseAdjustedOCF"][i] / income["netProfitIFRS"][i], 2) for i in range(3)],
    "inventoryDivergence": [round(metrics["inventoryGrowthPct"][i] - metrics["revenueGrowthPct"][i], 1) for i in range(3)]
}


def status(values, high_good=False):
    result = []
    for value in values:
        if high_good:
            result.append("green" if value >= 1 else "yellow" if value >= .7 else "red")
        else:
            result.append("green" if value <= 1 else "yellow" if value <= 2 else "red")
    return result[-1]


def generic_status(value, green_max, yellow_max):
    return "green" if value <= green_max else "yellow" if value <= yellow_max else "red"


data["forensicChecks"] = [
    {
        "id": "ifrs16_cash_quality", "name": {"zh": "经租赁还原后的现金流含金量", "en": "Lease-Adjusted OCF / Net Income"},
        "formula": "(Operating Cash Flow - IFRS 16 Lease Principal & Interest Paid) / IFRS Net Profit", "unit": "x",
        "valuesByYear": series["cashQuality"], "latestValue": series["cashQuality"][-1], "thresholds": {"green": 1.0, "yellow": 0.7}, "status": status(series["cashQuality"], True),
        "metrics": {
            "operatingCashFlow_IFRS": cf["operatingCashFlow_IFRS"],
            "leasePrincipalAndInterestPaid_IFRS16": cf["leasePrincipalAndInterestPaid_IFRS16"],
            "leaseAdjustedOCF": cf["leaseAdjustedOCF"],
            "netProfitIFRS": income["netProfitIFRS"]
        },
        "calculation": {
            "zh": f"FY2024：(经营现金流 {cf['operatingCashFlow_IFRS'][-1]:,.1f} − 租赁本息付款 {cf['leasePrincipalAndInterestPaid_IFRS16'][-1]:,.1f}) ÷ IFRS 净利润 {income['netProfitIFRS'][-1]:,.1f} = {cf['leaseAdjustedOCF'][-1]:,.1f} ÷ {income['netProfitIFRS'][-1]:,.1f} = {series['cashQuality'][-1]:.2f}x",
            "en": f"FY2024: (OCF {cf['operatingCashFlow_IFRS'][-1]:,.1f} − Lease Outflows {cf['leasePrincipalAndInterestPaid_IFRS16'][-1]:,.1f}) ÷ IFRS Net Profit {income['netProfitIFRS'][-1]:,.1f} = {cf['leaseAdjustedOCF'][-1]:,.1f} ÷ {income['netProfitIFRS'][-1]:,.1f} = {series['cashQuality'][-1]:.2f}x"
        },
        "cpaCommentary": {
            "zh": f"IFRS 16 将大部分门店租赁本金付款列入融资活动，单看 OCF 会高估零售连锁可自由支配现金。扣除租赁付款后，FY2024 现金含金量为 {series['cashQuality'][-1]:.2f}x；FY2022–FY2024 均高于 1.0x，但这不等于剔除全部短租及可变租金后的经济自由现金流。",
            "en": f"IFRS 16 classifies most store lease principal payments as financing, so unadjusted OCF overstates discretionary cash for a retail chain. After deducting total lease payments, FY2024 cash conversion is {series['cashQuality'][-1]:.2f}x; all three years exceed 1.0x. This still does not remove every short-term or variable lease outflow."
        },
        "source": {"zh": "FY2022 pp.178、185–186、259；FY2023 pp.180、187–188、259；FY2024 pp.188、195–196。", "en": "FY2022 pp.178,185–186,259; FY2023 pp.180,187–188,259; FY2024 pp.188,195–196."}
    },
    {
        "id": "inventory_divergence_and_provision", "name": {"zh": "存货增长背离、DIO 与跌价拨备", "en": "Inventory Divergence, DIO and Provision"},
        "formula": "Inventory net growth - revenue growth; average net inventory / cost of sales × 365; provision / gross inventory", "unit": "pp",
        "valuesByYear": series["inventoryDivergence"], "latestValue": series["inventoryDivergence"][-1], "thresholds": {"green": 10, "yellow": 25}, "status": generic_status(series["inventoryDivergence"][-1], 10, 25),
        "metrics": {key: metrics[key] for key in ("inventoryGrowthPct", "revenueGrowthPct", "dioDays", "provisionRatePct")},
        "calculation": {
            "zh": f"FY2024 背离度：{metrics['inventoryGrowthPct'][-1]:.1f}% − {metrics['revenueGrowthPct'][-1]:.1f}% = {series['inventoryDivergence'][-1]:.1f} pp｜DIO：(({bs['inventoryNet'][-2]:,.1f} + {bs['inventoryNet'][-1]:,.1f}) ÷ 2) ÷ {income['costOfSales'][-1]:,.1f} × 365 = {metrics['dioDays'][-1]:.1f} 天｜拨备率：{bs['inventoryProvision'][-1]:,.1f} ÷ {bs['inventoryGross'][-1]:,.1f} = {metrics['provisionRatePct'][-1]:.1f}%",
            "en": f"FY2024 Divergence: {metrics['inventoryGrowthPct'][-1]:.1f}% − {metrics['revenueGrowthPct'][-1]:.1f}% = {series['inventoryDivergence'][-1]:.1f} pp | DIO: (({bs['inventoryNet'][-2]:,.1f} + {bs['inventoryNet'][-1]:,.1f}) ÷ 2) ÷ {income['costOfSales'][-1]:,.1f} × 365 = {metrics['dioDays'][-1]:.1f}d | Provision: {bs['inventoryProvision'][-1]:,.1f} ÷ {bs['inventoryGross'][-1]:,.1f} = {metrics['provisionRatePct'][-1]:.1f}%"
        },
        "cpaCommentary": {
            "zh": f"FY2024 存货净值增长 {metrics['inventoryGrowthPct'][-1]:.1f}%，低于收入增速 {metrics['revenueGrowthPct'][-1]:.1f}%，背离度 {series['inventoryDivergence'][-1]:.1f}pp；DIO 由 FY2023 的 {metrics['dioDays'][-2]:.1f} 天降至 {metrics['dioDays'][-1]:.1f} 天。但期末拨备率由 {metrics['provisionRatePct'][-2]:.1f}% 升至 {metrics['provisionRatePct'][-1]:.1f}%，仍需按 IP 与账龄检查是否充分，而不能只看总量。",
            "en": f"FY2024 net inventory grew {metrics['inventoryGrowthPct'][-1]:.1f}%, below revenue growth of {metrics['revenueGrowthPct'][-1]:.1f}%, a {series['inventoryDivergence'][-1]:.1f}pp divergence. DIO fell from {metrics['dioDays'][-2]:.1f} to {metrics['dioDays'][-1]:.1f} days. However, the closing provision rate rose from {metrics['provisionRatePct'][-2]:.1f}% to {metrics['provisionRatePct'][-1]:.1f}%; IP-level aging and adequacy still require review."
        },
        "source": {"zh": "FY2022 年报 p.280；FY2023 年报 p.281；FY2024 年报 p.294；FY2021 比较数据来自 FY2022 年报 p.280。", "en": "FY2022 Annual Report p.280; FY2023 p.281; FY2024 p.294; FY2021 comparatives from FY2022 p.280."}
    },
    {
        "id": "ip_concentration_risk", "name": {"zh": "爆款 IP 与 Top 5 集中度", "en": "Top IP and Top 5 Concentration"},
        "formula": "Largest IP revenue / total revenue; sum of five largest IP revenues / total revenue", "unit": "pct",
        "valuesByYear": kpi["top1IPRevenuePct"], "latestValue": kpi["top1IPRevenuePct"][-1], "thresholds": {"green": 20, "yellow": 35}, "status": generic_status(kpi["top1IPRevenuePct"][-1], 20, 35),
        "metrics": {"top1IPRevenuePct": kpi["top1IPRevenuePct"], "top5IPsRevenuePct": kpi["top5IPsRevenuePct"]},
        "calculation": {
            "zh": f"FY2024 Top 1 (THE MONSTERS)：3,040.7 ÷ {income['revenueTotal'][-1]:,.1f} = {kpi['top1IPRevenuePct'][-1]:.1f}%｜Top 5 IP 合计：8,516.7 ÷ {income['revenueTotal'][-1]:,.1f} = {kpi['top5IPsRevenuePct'][-1]:.1f}%",
            "en": f"FY2024 Top 1 (THE MONSTERS): 3,040.7 ÷ {income['revenueTotal'][-1]:,.1f} = {kpi['top1IPRevenuePct'][-1]:.1f}% | Top 5 Sum: 8,516.7 ÷ {income['revenueTotal'][-1]:,.1f} = {kpi['top5IPsRevenuePct'][-1]:.1f}%"
        },
        "cpaCommentary": {
            "zh": "FY2024 第一大 IP（THE MONSTERS）单年收入暴增 726.6%，占总营收比重由 16.3% 跳升至 23.3%，突破 20% 单一爆款审慎线并触发黄灯关注；前五大 IP 集中度同步升至 65.3%。超级爆款拉动业绩跳升的同时，也放大了后续潮流周期波动对补货备货、存货可变现净值及单店坪效的敏感度，估值下行测试应对头部 IP 单独折价。",
            "en": "In FY2024, Top 1 IP (THE MONSTERS) surged 726.6% YoY, lifting its revenue share from 16.3% to 23.3%—crossing the 20% single-IP watch threshold (Yellow)—while Top 5 concentration rose to 65.3%. Breakout IP momentum accelerates operating leverage, but heightens sensitivity to trend cyclicality, inventory NRV provisioning, and store productivity in downside scenarios."
        },
        "source": {"zh": "FY2022 年报 p.20；FY2023 年报 p.22；FY2024 年报 p.26。", "en": "FY2022 Annual Report p.20; FY2023 p.22; FY2024 p.26."}
    },
    {
        "id": "non_ifrs_sbc_gap", "name": {"zh": "Non-IFRS 利润差异与股份支付", "en": "Non-IFRS Profit Gap and SBC"},
        "formula": "(Non-IFRS net profit / IFRS net profit - 1) × 100; SBC / IFRS net profit × 100", "unit": "pct",
        "valuesByYear": metrics["nonIfrsGapPct"], "latestValue": metrics["nonIfrsGapPct"][-1], "thresholds": {"green": 10, "yellow": 25}, "status": generic_status(metrics["nonIfrsGapPct"][-1], 10, 25),
        "metrics": {"nonIfrsGapPct": metrics["nonIfrsGapPct"], "sbcToNetIfsPct": metrics["sbcToNetIfsPct"]},
        "calculation": {
            "zh": f"FY2024 差异率：({income['netProfitNonIFRS'][-1]:,.1f} ÷ {income['netProfitIFRS'][-1]:,.1f} − 1) × 100% = {metrics['nonIfrsGapPct'][-1]:.1f}%｜SBC 占比：{income['shareBasedCompensation'][-1]:,.1f} ÷ {income['netProfitIFRS'][-1]:,.1f} = {metrics['sbcToNetIfsPct'][-1]:.1f}%",
            "en": f"FY2024 Gap: ({income['netProfitNonIFRS'][-1]:,.1f} ÷ {income['netProfitIFRS'][-1]:,.1f} − 1) × 100% = {metrics['nonIfrsGapPct'][-1]:.1f}% | SBC / IFRS NP: {income['shareBasedCompensation'][-1]:,.1f} ÷ {income['netProfitIFRS'][-1]:,.1f} = {metrics['sbcToNetIfsPct'][-1]:.1f}%"
        },
        "cpaCommentary": {
            "zh": f"三年 Non-IFRS 调整均仅加回股份支付。FY2024 差异率降至 {metrics['nonIfrsGapPct'][-1]:.1f}%，SBC 为 94.8 百万元；差异不大，但股份支付仍是真实股东摊薄成本，估值时不应把 Non-IFRS 利润直接当作可分配现金利润。",
            "en": f"Across all three years, the only Non-IFRS adjustment is share-based compensation. The FY2024 gap narrowed to {metrics['nonIfrsGapPct'][-1]:.1f}% with SBC of RMB 94.8 million. Although modest, SBC remains a real dilution cost; Non-IFRS profit should not be treated as distributable cash earnings."
        },
        "source": {"zh": "FY2022 年报 pp.25、290；FY2023 年报 pp.27、296；FY2024 年报 p.31。", "en": "FY2022 Annual Report pp.25,290; FY2023 pp.27,296; FY2024 p.31."}
    },
    {
        "id": "ar_channel_stuffing_check", "name": {"zh": "应收款、海外渠道压货与 DSO", "en": "Receivables, Channel-Stuffing Risk and DSO"},
        "formula": "Trade receivables growth vs overseas revenue growth; average trade receivables / total revenue × 365", "unit": "days",
        "valuesByYear": metrics["dsoDays"], "latestValue": metrics["dsoDays"][-1], "thresholds": {"green": 30, "yellow": 45}, "status": generic_status(metrics["dsoDays"][-1], 30, 45),
        "metrics": {key: metrics[key] for key in ("receivablesGrowthPct", "overseasRevenueGrowthPct", "dsoDays")},
        "calculation": {
            "zh": f"FY2024 DSO：(({bs['tradeReceivables'][-2]:,.1f} + {bs['tradeReceivables'][-1]:,.1f}) ÷ 2) ÷ {income['revenueTotal'][-1]:,.1f} × 365 = {metrics['dsoDays'][-1]:.1f} 天｜应收增速 {metrics['receivablesGrowthPct'][-1]:.1f}% vs. 海外收入增速 {metrics['overseasRevenueGrowthPct'][-1]:.1f}%",
            "en": f"FY2024 DSO: (({bs['tradeReceivables'][-2]:,.1f} + {bs['tradeReceivables'][-1]:,.1f}) ÷ 2) ÷ {income['revenueTotal'][-1]:,.1f} × 365 = {metrics['dsoDays'][-1]:.1f}d | AR Growth {metrics['receivablesGrowthPct'][-1]:.1f}% vs. Overseas Rev {metrics['overseasRevenueGrowthPct'][-1]:.1f}%"
        },
        "cpaCommentary": {
            "zh": f"FY2024 应收款增长 {metrics['receivablesGrowthPct'][-1]:.1f}%，远低于海外收入增速 {metrics['overseasRevenueGrowthPct'][-1]:.1f}%，DSO 为 {metrics['dsoDays'][-1]:.1f} 天，未见总量压货信号。但 DSO 以集团总收入为分母，可能受 DTC 占比高而稀释，批发渠道账龄、期后回款和退货仍需单查。",
            "en": f"FY2024 receivables grew {metrics['receivablesGrowthPct'][-1]:.1f}%, far below overseas revenue growth of {metrics['overseasRevenueGrowthPct'][-1]:.1f}%, and DSO was {metrics['dsoDays'][-1]:.1f} days. No aggregate stuffing signal is visible. However, group-revenue DSO is diluted by high DTC mix; wholesale aging, subsequent cash collection and returns still require separate testing."
        },
        "source": {"zh": "FY2022 年报 pp.178、277；FY2023 年报 pp.180、243、276；FY2024 年报 pp.188、253、289。", "en": "FY2022 Annual Report pp.178,277; FY2023 pp.180,243,276; FY2024 pp.188,253,289."}
    },
    {
        "id": "lease_leverage_rigidity", "name": {"zh": "全球门店租赁刚性杠杆", "en": "Lease Leverage Rigidity"},
        "formula": "Total IFRS 16 lease liabilities / operating profit (EBIT)", "unit": "x",
        "valuesByYear": metrics["leaseLiabilitiesToEbitX"], "latestValue": metrics["leaseLiabilitiesToEbitX"][-1], "thresholds": {"green": 1, "yellow": 2}, "status": status(metrics["leaseLiabilitiesToEbitX"]),
        "metrics": {"leaseLiabilitiesToEbitX": metrics["leaseLiabilitiesToEbitX"]},
        "calculation": {
            "zh": f"FY2024：期末租赁负债总额 {bs['leaseLiabilitiesTotal_IFRS16'][-1]:,.1f} ÷ 当年经营利润 EBIT {income['operatingProfitEBIT'][-1]:,.1f} = {metrics['leaseLiabilitiesToEbitX'][-1]:.2f}x",
            "en": f"FY2024: Total Lease Liabilities {bs['leaseLiabilitiesTotal_IFRS16'][-1]:,.1f} ÷ Operating Profit (EBIT) {income['operatingProfitEBIT'][-1]:,.1f} = {metrics['leaseLiabilitiesToEbitX'][-1]:.2f}x"
        },
        "cpaCommentary": {
            "zh": f"FY2024 租赁负债为 964.6 百万元，仅为 EBIT 的 {metrics['leaseLiabilitiesToEbitX'][-1]:.2f}x，低于 1.0x 绿灯阈值。比例改善部分源于 EBIT 高增长，并不代表核心商圈租约可灵活退出；仍需关注租期、续租租金、闭店减值和海外固定成本承诺。",
            "en": f"FY2024 lease liabilities were RMB 964.6 million, or {metrics['leaseLiabilitiesToEbitX'][-1]:.2f}x EBIT, below the 1.0x green threshold. The improvement partly reflects rapid EBIT growth and does not imply flexible exits from prime-location leases. Tenor, renewal rents, closure impairment and overseas fixed commitments remain relevant."
        },
        "source": {"zh": "FY2022 年报 pp.178、257；FY2023 年报 pp.180、257；FY2024 年报 pp.188、269。", "en": "FY2022 Annual Report pp.178,257; FY2023 pp.180,257; FY2024 pp.188,269."}
    }
]

UNIT_LABELS = {
    "percent": {"zh": "%", "en": "%"}, "percentage_points": {"zh": " 个百分点", "en": " pp"},
    "stores": {"zh": " 家", "en": " stores"}, "roboshops": {"zh": " 台", "en": " roboshops"},
    "RMB_million": {"zh": " 百万元人民币", "en": " RMB million"}
}


def target_text(promise, lang):
    target = promise["targetValue"]
    metric = promise["targetMetric"][lang]
    unit = UNIT_LABELS[target["unit"]][lang]
    if target["type"] in ("range", "approximate_range"):
        approx = "约 " if target["type"] == "approximate_range" and lang == "zh" else "Approximately " if target["type"] == "approximate_range" else ""
        return f"{metric}：{approx}{target['min']:.1f}–{target['max']:.1f}{unit}" if lang == "zh" else f"{metric}: {approx}{target['min']:.1f}–{target['max']:.1f}{unit}"
    comparator = ">" if promise["id"] in ("P2024_01_OVERSEAS_EXCEEDS_FY2019_GROUP", "P2024_04_REVENUE_EXCEEDS_RMB10BN") else "≥"
    target_value = target["value"]
    return f"{metric} {comparator} {target_value:,.1f}{unit}"


def management_source(item, key, lang):
    source_item = item[key]
    if key == "sourceActual":
        tier = "T1 官方披露" if lang == "zh" else "T1 official disclosure"
    elif lang == "en":
        tier = "T1 official announcement" if item["promiseEvidenceTier"].startswith("T1") else "T2 authoritative-media earnings-call report"
    else:
        tier = "T1 官方公告" if item["promiseEvidenceTier"].startswith("T1") else "T2 权威媒体业绩会报道"
    page = source_item.get("printedPage")
    page_text = f"p.{page}，" if page and lang == "zh" else f"p.{page}, " if page else ""
    clean_url = source_item['url'].replace("?originReferrer=kimi", "")
    return f"{tier}；{source_item['documentDate']}，{page_text}{source_item['locator'][lang]} {clean_url}"


promises = []
for item in MGMT["managementPromises"]:
    metric_lower = item["targetMetric"]["en"].lower()
    category = {"zh": "盈利质量", "en": "Profitability"} if "margin" in metric_lower else {"zh": "海外扩张", "en": "Overseas Expansion"} if ("store" in metric_lower or "overseas" in metric_lower) else {"zh": "增长指引", "en": "Growth Guidance"}
    promises.append({
        "id": item["id"],
        "dateOrReportMade": {"zh": f"{item['promiseDate']}（{item['promiseEvent']['zh']}）", "en": f"{item['promiseDate']} ({item['promiseEvent']['en']})"},
        "executive": {"zh": f"{item['executive']['name']['zh']}（{item['executive']['role']['zh']}）", "en": f"{item['executive']['name']['en']} ({item['executive']['role']['en']})"},
        "category": category, "promiseStatement": item["promiseQuote"], "targetPeriod": item["targetPeriod"],
        "targetMetric": {lang: target_text(item, lang) for lang in ("zh", "en")}, "actualResult": item["actualResult"]["display"],
        "achievementRatioPct": item["achievementRatioPct"], "status": item["status"],
        "sourcePromise": {lang: management_source(item, "sourcePromise", lang) for lang in ("zh", "en")},
        "sourceActual": {lang: management_source(item, "sourceActual", lang) for lang in ("zh", "en")},
        "evidenceTier": item["promiseEvidenceTier"], "verificationNote": item["verificationNote"], "scoringMethod": item["scoringMethod"]
    })
# Score is stored on a 0–100 scale, not a decimal fraction.
score_pct = round(sum(0 if item["status"] == "missed" else 100 for item in promises) / len(promises), 1)
data["managementCredibility"] = {
    "overallScorePct": score_pct,
    "verdict": {
        "zh": "过去两年 12 项公开量化指引中 9 项超额兑现、2 项如期达成、仅 1 项未达标（FY2023 海外机器人商店实际 159 台 vs. 目标 200 台），展现出典型的“审慎指引、超额交付”特征。注：样本同时保留了年初指引与年中上调指引的历史轨迹；11 项业绩会指引引自权威财经媒体一手报道（T2），全部实际业绩均经官方年报/公告（T1）核验。",
        "en": "Across 12 public quantitative targets over FY2023–FY2024, management exceeded nine, met two, and missed only one (FY2023 overseas roboshops at 159 vs. 200 target), demonstrating a consistent 'under-promise, over-deliver' execution track record. Note: both initial annual guidance and mid-year upward revisions are preserved for audit completeness; all delivered outcomes are verified against primary HKEX filings (T1)."
    },
    "promises": promises
}

data["dcfAssumptionsBase"] = {
    "projectionYears": 5, "revenueCagr5YrBasePct": 25.0, "mainlandGrowthBasePct": 12.0, "overseasGrowthBasePct": 35.0,
    "grossMarginTargetPct": 68.0, "ebitMarginTargetPct": 30.0, "effectiveTaxRatePct": 25.0,
    "capexPctOfRevenue": 4.0, "daPctOfRevenue": 6.5, "nwcChangePctOfRevenueDelta": 8.0,
    "waccBasePct": 10.5, "terminalGrowthPct": 3.0,
    "comparableMultiples": {"peers": ["Sanrio (8136.T)", "Bandai Namco (7832.T)", "Mattel (MAT)", "Hasbro (HAS)"], "targetPERange": [20, 30], "targetEvEbitdaRange": [12, 18]},
    "rationale": {
        "zh": "以上均为研究者基准情景，不是公司指引或市场一致预期。25% 收入 CAGR 低于 FY2024 的 106.9%，反映高基数正常化；30% EBIT 目标接近 FY2024 的 31.9%；折旧摊销、资本开支与营运资金为显式建模假设。租赁负债在 EV 到股权价值桥中视同债务，人民币兑港元 1.08 为固定情景汇率。",
        "en": "These are researcher base-case assumptions, not company guidance or consensus. The 25% revenue CAGR is below FY2024's 106.9% to reflect normalization from a high base; the 30% EBIT target is near FY2024's 31.9%. D&A, capex and working capital are explicit modeling inputs. Lease liabilities are treated as debt in the EV-to-equity bridge, and RMB/HKD 1.08 is a fixed scenario rate."
    }
}

data["evidenceSources"] = [
    {"title": {"zh": "泡泡玛特 FY2022 官方年报", "en": "Pop Mart FY2022 Official Annual Report"}, "url": DOCS[0]["sourceUrl"], "scope": {"zh": "FY2022 财务报表、附注、会员、门店及 IP 数据；含 FY2021 比较列。", "en": "FY2022 statements, notes, members, stores and IP data, including FY2021 comparatives."}},
    {"title": {"zh": "泡泡玛特 FY2023 官方年报", "en": "Pop Mart FY2023 Official Annual Report"}, "url": DOCS[1]["sourceUrl"], "scope": {"zh": "FY2023 财务报表、附注、经营指标及 IP 分类变更。", "en": "FY2023 statements, notes, operating metrics and the IP classification change."}},
    {"title": {"zh": "泡泡玛特 FY2024 官方年报", "en": "Pop Mart FY2024 Official Annual Report"}, "url": DOCS[2]["sourceUrl"], "scope": {"zh": "FY2024 财务报表、附注、经营指标、品类与 IP 数据。", "en": "FY2024 statements, notes, operating metrics, category and IP data."}},
    {"title": {"zh": "泡泡玛特 2020 招股书", "en": "Pop Mart 2020 Prospectus"}, "url": "https://www1.hkexnews.hk/listedco/listconews/sehk/2020/1201/2020120100099.pdf", "scope": {"zh": "盲盒产品结构、不可预测性、社群与收集机制的公司披露，pp.150、219、238。", "en": "Company disclosure on blind-box design, unpredictability, community and collection, pp.150,219,238."}},
    {"title": {"zh": "FY2024 上半年正面盈利预告", "en": "FY2024 Interim Positive Profit Alert"}, "url": "https://www1.hkexnews.hk/listedco/listconews/sehk/2024/0718/2024071800309.pdf", "scope": {"zh": "T1 管理层收入指引，p.1；实际结果对照 2024 年 8 月 20 日中期业绩公告。", "en": "T1 management revenue guidance, p.1; outcome checked against the 20 August 2024 interim results announcement."}}
]

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(f"Wrote {OUT}")
print(f"Promises: {len(promises)}; credibility score: {score_pct:.1f}/100")
