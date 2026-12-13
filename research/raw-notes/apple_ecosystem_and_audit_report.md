# Apple Inc.（AAPL.US）：生态护城河、现金流机器与资本回报审计底稿

**核心命题：一家卖硬件的消费电子巨头，凭什么享有接近软件公司的估值倍数与 140%+ 畸高 ROE？**

- 研究区间：FY2023、FY2024、FY2025 三个完整经审计财年；FY2025 截止 2025-09-27。
- 会计准则与单位：US GAAP；除每股数据、股数、天数及百分比外，金额均为 **百万美元**，保留 1 位小数。
- 核心报表来源：Apple FY2025 Form 10-K，Item 8，pp.29–33；FY2022 平均余额基数来自 FY2023 Form 10-K，Item 8，p.30。
- 页码口径：Apple 文件页脚的印刷页码，不是浏览器或 PDF 阅读器物理页序号。
- 市场快照：USD 338.65，2026-12-11 收盘；只用于估值参照，不混入历史财务序列。

---

## Executive Summary

Apple's apparent transformation from a hardware manufacturer into a software-like compounder is visible in **gross-profit mix rather than revenue mix alone**. In FY2025, Services represented only 26.2% of revenue but generated 42.2% of group gross profit at a 75.4% gross margin. The installed base exceeded 2.2 billion active devices at Apple's official February 2024 disclosure, creating a distribution asset for digital content, cloud, payments, care and third-party licensing. This supports a valuation premium, but also concentrates regulatory exposure in the highest-margin profit pool.

The second engine is an exceptionally negative cash conversion cycle. Using average balance-sheet accounts, Products cost of sales for inventory and payables, trade receivables only for DSO, and a 365-day convention, FY2025 CCC was **-86.2 days**. Apple collected cash long before paying suppliers, while capital expenditure absorbed only 3.1% of revenue. The result was USD 98,767.0 million of free cash flow despite a year in which cash conversion fell to 0.88x net income.

The third engine is capital allocation. FY2023-FY2025 repurchase cash outflows totaled USD 263,210.0 million. Weighted-average diluted shares declined 5.1%, allowing diluted EPS to compound faster than net income. FY2025 ROE reached 171.4% on average shareholders' equity, but this is partly a **denominator effect**: sustained repurchases compress book equity. It is not evidence, by itself, of either operating leverage or financial distress. Apple still ended FY2025 with USD 33,763.0 million of broad net cash.

The forensic picture is deliberately mixed. FY2025 free-cash-flow conversion was Yellow at 0.88x; Greater China remained Yellow at 15.5% of revenue; Services gross-profit concentration rose to 42.2% and remains Yellow; FY2024 SBC/net income was Yellow at 12.5%; FY2023-FY2024 debt/equity was Yellow. Negative CCC was Green, while FY2025 leverage improved to Green. These are monitoring signals, not mechanical buy or sell ratings.

Management's quantifiable record is strong but not spotless. Of 15 preserved commitment packages, 12 were due for scoring: eight were met, three exceeded and one—the specified personalized-Siri rollout—was delayed, producing a 91.7% score. The new USD 100 billion repurchase authorization, Net Cash Neutral and Apple 2030 remain ongoing and are excluded from the denominator.

The central valuation caveat is price. At USD 338.65, Apple trades at approximately **45.4x FY2025 diluted EPS of USD 7.46**, above this report's 24–32x research scenario range. The operating franchise can be exceptional while the expected return at a given price remains unattractive. Quality and valuation must be underwritten separately.

---

# 一、三大商业驱动与财务映射

## 驱动 01：封闭生态锁定 × 高毛利 Services 飞轮

### 1. 商业机制：硬件不是终点，而是分发入口

Apple 同时设计硬件、操作系统、核心应用与支付关系。用户在多台设备之间获得一致体验，开发者和内容提供商则获得规模化分发渠道。由此形成三种锁定：

1. **体验锁定**：设备、账号、内容、云端资料与配件协同，迁移不是简单换一台手机，而是重建整套数字生活。
2. **支付锁定**：App Store、订阅、iCloud、AppleCare 与支付服务复用同一账户和支付关系，降低每次购买的摩擦。
3. **双边网络效应**：庞大且具支付能力的用户群吸引开发者，丰富的应用与服务又提高设备价值。

Apple 于 2024-02-01 在 FY2024 Q1 官方业绩稿第二段明确披露：活跃设备安装基数已 **超过 22 亿台**，且所有产品和地理分部均创历史新高。本报告不采用媒体后续估算替代该官方节点。

### 2. 财务映射：真正改变估值中枢的是毛利结构

| 指标 | FY2023 | FY2024 | FY2025 |
|---|---:|---:|---:|
| Services 收入 | 85,200.0 | 96,169.0 | 109,158.0 |
| Services 收入占比 | 22.2% | 24.6% | 26.2% |
| Services 毛利率 | 70.8% | 73.9% | 75.4% |
| Services 毛利 | 60,345.0 | 71,050.0 | 82,314.0 |
| 集团总毛利 | 169,148.0 | 180,683.0 | 195,201.0 |
| **Services 毛利占集团毛利** | **35.7%** | **39.3%** | **42.2%** |
| Products 毛利率 | 36.5% | 37.2% | 36.8% |
| 集团毛利率 | 44.1% | 46.2% | 46.9% |

FY2025 原数复算：

- Services 收入占比：`109,158.0 ÷ 416,161.0 = 26.2%`。
- Services 毛利：`109,158.0 − 26,844.0 = 82,314.0`。
- Services 毛利占比：`82,314.0 ÷ 195,201.0 = 42.2%`。
- Services 毛利率按披露的 75.4% 复算，与 `82,314.0 ÷ 109,158.0 = 75.4%` 一致。

**投资含义**：服务收入增长不只是增加一条业务线，而是在集团利润池中提高高毛利现金流权重。这可以支持质量溢价和较低盈利波动预期，但不能把 Apple 整体直接当成纯软件公司：Products 仍贡献 FY2025 收入的 73.8%，硬件创新、换机周期和供应链执行依旧决定生态入口的规模。

**风险边界**：FY2025 Form 10-K 将第三方授权归入 Services 的 Advertising，并未单独披露 Google 付款额。欧盟 DMA 可能改变平台规则与 economics；Google 搜索分发案仍存在后续程序。若上诉后转向美国司法部最初提出的救济，包括禁止 Google 向 Apple 提供搜索分发商业条款，授权收入可能受到重大不利影响。媒体估算不得冒充 Apple 官方金额。

来源：FY2025 Form 10-K，Item 1 pp.1–3、Item 1A pp.13–14、Item 7 pp.23–24、Item 8 p.29、Note 2 pp.35–36；Apple Q1 FY2024 官方业绩稿。

---

## 驱动 02：极致供应链议价权 × 负现金转换周期

### 1. 现金周期不是“周转快”一句话，而是三段账期的组合

本报告采用固定、可复算口径：

- `DIO = 平均存货 ÷ Products 销售成本 × 365`
- `DSO = 平均 Trade Accounts Receivable, net ÷ 总收入 × 365`
- `DPO = 平均应付账款 ÷ Products 销售成本 × 365`
- `CCC = DIO + DSO − DPO`
- 平均余额均为 `(期初 + 期末) ÷ 2`。

**关键 CPA 口径**：DSO 只使用贸易应收账款净额，**不混入 Vendor Non-Trade Receivables**。后者主要来自外包伙伴和供应商采购组件形成的非贸易应收，与客户赊销不是同一经济性质。DIO/DPO 使用 Products 销售成本，而非集团总销售成本，避免服务成本扭曲硬件周转。

| 指标 | FY2023 | FY2024 | FY2025 |
|---|---:|---:|---:|
| 平均存货 | 5,638.5 | 6,808.5 | 6,502.0 |
| 平均贸易应收账款 | 28,846.0 | 31,459.0 | 36,593.5 |
| 平均应付账款 | 63,363.0 | 65,785.5 | 69,410.0 |
| Products 销售成本 | 189,282.0 | 185,233.0 | 194,116.0 |
| DIO | 10.9 天 | 13.4 天 | 12.2 天 |
| DSO | 27.5 天 | 29.4 天 | 32.1 天 |
| DPO | 122.2 天 | 129.6 天 | 130.5 天 |
| **CCC** | **−83.8 天** | **−86.8 天** | **−86.2 天** |

FY2025 完整代入：

- DIO：`((7,286.0 + 5,718.0) ÷ 2) ÷ 194,116.0 × 365 = 12.2 天`。
- DSO：`((33,410.0 + 39,777.0) ÷ 2) ÷ 416,161.0 × 365 = 32.1 天`。
- DPO：`((68,960.0 + 69,860.0) ÷ 2) ÷ 194,116.0 × 365 = 130.5 天`。
- CCC：`12.2 + 32.1 − 130.5 = −86.2 天`。

这意味着 Apple 的消费者与渠道现金回收远快于供应商付款，供应链实际上为经营提供融资。与约 100 天应付周期的直观命题相比，按 Products 成本复算的 DPO 更高，达到约 130 天；必须保留这一明确口径，不能将不同分母的结果混用。

### 2. 低资本开支强度把运营优势转成自由现金流

| 指标 | FY2023 | FY2024 | FY2025 |
|---|---:|---:|---:|
| 经营现金流 | 110,543.0 | 118,254.0 | 111,482.0 |
| 资本开支 | 10,959.0 | 9,447.0 | 12,715.0 |
| CapEx / 收入 | 2.9% | 2.4% | 3.1% |
| **自由现金流** | **99,584.0** | **108,807.0** | **98,767.0** |

Apple 将大量制造与组装交给外包伙伴，自身保留研发、设计、品牌、渠道与生态控制点。该模式降低重资产扩产需求，但并不代表供应链风险消失：单一或有限来源组件、制造集中度、关税与地缘限制仍可能通过缺货、成本和库存影响现金流。

### 3. 下行压力测试

- 若 DPO 缩短 10 天，CCC 向正向移动约 10 天；按 FY2025 Products 成本估算，相当于约 `194,116.0 ÷ 365 × 10 = 5,318.2` 的一次性营运资金占用。
- 若 DSO 延长 5 天，按 FY2025 收入估算，约增加 `416,161.0 ÷ 365 × 5 = 5,700.8` 的应收占用。
- 若 DIO 增加 5 天，按 FY2025 Products 成本估算，约增加 `194,116.0 ÷ 365 × 5 = 2,659.1` 的库存占用。
- 上述只是静态敏感度，不是预测；三者若同时发生，现金转化可能明显弱于净利润。

**局限**：统一使用 365 天，没有按 Apple 52/53 周财年分别采用 364/371 天；应付账款未必全部对应存货采购；DSO 使用应收净额而非总额；负 CCC 也不代表供应商关系可以无限承压。

来源：FY2025 Form 10-K，Item 8 pp.29、31、33，Note 1 信用风险说明；FY2023 Form 10-K，Item 8 p.30。

---

## 驱动 03：Net Cash Neutral × 回购缩股机器

### 1. 回购先作用于每股指标，再作用于 ROE 分母

| 指标 | FY2023 | FY2024 | FY2025 |
|---|---:|---:|---:|
| 现金流量表回购支出 | 77,550.0 | 94,949.0 | 90,711.0 |
| 股息及等价物支付 | 15,025.0 | 15,234.0 | 15,421.0 |
| 加权平均摊薄股数（百万股） | 15,812.5 | 15,408.1 | 15,004.7 |
| 摊薄 EPS（美元） | 6.13 | 6.08 | 7.46 |
| GAAP 净利润 | 96,995.0 | 93,736.0 | 112,010.0 |
| 期末股东权益 | 62,146.0 | 56,950.0 | 73,733.0 |
| **平均权益 ROE** | **171.9%** | **157.4%** | **171.4%** |

FY2023–FY2025：

- 回购现金支出合计：`77,550.0 + 94,949.0 + 90,711.0 = 263,210.0`。
- 加权平均摊薄股数累计减少：`1 − 15,004.7 ÷ 15,812.5 = 5.1%`。
- GAAP 净利润累计增长：`112,010.0 ÷ 96,995.0 − 1 = 15.5%`。
- 摊薄 EPS 累计增长：`7.46 ÷ 6.13 − 1 = 21.7%`。

因此，EPS 增长确实可以跑赢净利润增长。回购不是“创造经营利润”，而是通过减少股数重新分配每股经济权益。

### 2. 140%+ ROE 必须拆解成分母效应

FY2025：

`ROE = 112,010.0 ÷ ((56,950.0 + 73,733.0) ÷ 2) = 112,010.0 ÷ 65,341.5 = 171.4%`。

高 ROE 同时来自强盈利能力和长期回购压低账面权益。只看 ROE 会漏掉两点：

1. **净资产不是债务安全边际的完整画像**：还要同时看现金、有价证券与债务。
2. **极高 ROE 不可简单外推为增量资本回报率**：存量生态利润与持续回购造成的权益缩小，并不等于新投入 1 美元也能获得 1.7 美元年利润。

FY2025 广义净现金：

`现金及现金等价物 35,934.0 + 流动有价证券 18,763.0 + 非流动有价证券 77,723.0 − 商业票据 7,979.0 − 流动定期债务 12,350.0 − 非流动定期债务 78,328.0 = 33,763.0`。

FY2024 同口径净现金为 50,021.0，方向符合 Net Cash Neutral，但尚未归零。管理层使用 “over time”，没有披露截止日，不能自行添加 FY2025 或 FY2026 完成期限。

### 3. 回购口径不能混写

FY2025 现金流量表回购现金支出为 **90,711.0**；Note 10 披露实际回购 **402 百万股、金额 89.3 billion**。前者是当期现金流出，后者是回购交易口径，两者不因结算时点与披露基础不同而被强行改成同一个数字。本报告的 SBC/回购辅助比率使用现金流量表 90,711.0。

来源：FY2025 Form 10-K，Item 5 p.19、Item 7 p.25、Item 8 pp.29、31、33、36、43–44，Note 10 p.44。

---

# 二、CPA 视角六大排雷与压力测试

## 01｜自由现金流含金量：FY2025 黄灯

**公式**：`(OCF − CapEx) ÷ GAAP Net Income`；方向 higher；绿灯 ≥0.95x，黄灯 ≥0.80x。

| 财年 | OCF | CapEx | FCF | GAAP 净利润 | FCF / NI | 信号 |
|---|---:|---:|---:|---:|---:|---|
| FY2023 | 110,543.0 | 10,959.0 | 99,584.0 | 96,995.0 | 1.03x | 绿 |
| FY2024 | 118,254.0 | 9,447.0 | 108,807.0 | 93,736.0 | 1.16x | 绿 |
| FY2025 | 111,482.0 | 12,715.0 | 98,767.0 | 112,010.0 | **0.88x** | **黄** |

最新原数：`(111,482.0 − 12,715.0) ÷ 112,010.0 = 0.88x`。

**CPA 解读**：FY2025 净利润同比增长，但 OCF 下滑且 CapEx 回升，现金转化率跌破绿灯线。现金流量表还显示，现金所得税由 26,102.0 升至 43,369.0，贸易应收增加带来 6,682.0 现金流出，其他经营负债由上年 15,552.0 正贡献转为 11,076.0 负贡献。不能简单把净利润增长等同于现金增长。

**压力方向**：同步下调 OCF、提高 CapEx，并对营运资金释放逆转单独建模。ASC 842 经营租赁付款已经包含在 OCF 内，不能像 IFRS 16 融资现金流分析那样再重复扣除。

来源：FY2025 Form 10-K，Item 8 pp.29、33；Note 8 pp.41–42。

## 02｜负现金转换周期：三年绿灯，但 DSO 上升值得跟踪

三年 CCC 分别为 **−83.8、−86.8、−86.2 天**，均低于 0 天绿灯线。最新完整算式见驱动 02。

**CPA 解读**：这是供应链议价权的硬数据映射，而不是把全部应付负债都包装成“免费融资”。FY2025 DSO 由 FY2023 的 27.5 天升至 32.1 天，虽然负 CCC 没有恶化，但客户与渠道收款边际变慢，需要结合渠道结构、期后回款和信用风险观察。

**压力方向**：DPO −10 天、DSO +5 天、DIO +5 天的静态组合，会把约 13,678.1 的现金占用敏感度叠加起来；该金额不是盈利预测，也未考虑管理层应对。

来源：FY2025 Form 10-K pp.29、31；FY2023 Form 10-K p.30。

## 03｜资本回报后的账面杠杆：前两年黄灯，FY2025 回绿

**公式**：`(Commercial Paper + Current Term Debt + Non-current Term Debt) ÷ Total Equity`；方向 lower；绿灯 ≤1.5x，黄灯 ≤3.0x。

| 财年 | 总债务 | 期末权益 | Debt / Equity | 信号 |
|---|---:|---:|---:|---|
| FY2023 | 111,088.0 | 62,146.0 | 1.79x | 黄 |
| FY2024 | 106,629.0 | 56,950.0 | 1.87x | 黄 |
| FY2025 | 98,657.0 | 73,733.0 | **1.34x** | **绿** |

最新原数：`(7,979.0 + 12,350.0 + 78,328.0) ÷ 73,733.0 = 1.34x`。

**CPA 解读**：FY2025 净利润留存提高权益、债务余额下降，杠杆改善。这里使用账面总债务，不扣现金、不含经营租赁；定期债务含折溢价、发行成本及套期会计调整。该指标与 33,763.0 广义净现金必须同时阅读。

**压力方向**：若回购继续快于利润留存，权益分母可能再次缩小；在净现金中性推进过程中，应提高对债务到期、利率与流动性储备的关注，而非只追求更低净现金。

来源：FY2025 Form 10-K p.31、Note 9 pp.43–44；FY2023 Form 10-K p.30、Note 9 pp.42–43。

## 04｜SBC 与回购抵摊薄：FY2024 黄灯，回购并非只填股权激励

**主指标**：`SBC ÷ GAAP Net Income`；方向 lower；绿灯 ≤12%，黄灯 ≤25%。

| 财年 | SBC | GAAP 净利润 | SBC / NI | 回购现金支出 | SBC / Buybacks | 信号 |
|---|---:|---:|---:|---:|---:|---|
| FY2023 | 10,833.0 | 96,995.0 | 11.2% | 77,550.0 | 14.0% | 绿 |
| FY2024 | 11,688.0 | 93,736.0 | **12.5%** | 94,949.0 | 12.3% | **黄** |
| FY2025 | 12,863.0 | 112,010.0 | 11.5% | 90,711.0 | 14.2% | 绿 |

最新原数：`12,863.0 ÷ 112,010.0 = 11.5%`；辅助比率：`12,863.0 ÷ 90,711.0 = 14.2%`。

**CPA 解读**：三年回购现金支出远大于 SBC，摊薄股数也持续下降，说明回购确实产生净缩股效果。但 SBC 是非现金费用，回购是真实现金流出，SBC/Buybacks 只衡量相对规模，不是精确摊薄对冲率。SBC 仍是真实股东成本，不能因非现金就在估值中忽略。

**压力方向**：提高 SBC 增速、降低回购规模或提高回购价格，检验每股增长对资本返还的依赖。

来源：FY2025 Form 10-K pp.29、33、36，Note 11 pp.44–45。

## 05｜大中华区收入风险：三年黄灯，占比下降不等于风险解除

| 财年 | 大中华区收入 | 总收入 | 占比 | 信号 |
|---|---:|---:|---:|---|
| FY2023 | 72,559.0 | 383,285.0 | 18.9% | 黄 |
| FY2024 | 66,952.0 | 391,035.0 | 17.1% | 黄 |
| FY2025 | 64,377.0 | 416,161.0 | **15.5%** | **黄** |

最新原数：`64,377.0 ÷ 416,161.0 = 15.5%`。

**CPA 解读**：FY2024 和 FY2025 大中华区收入连续下降，FY2025 10-K 将最新下降主要归因于 iPhone，Mac 部分抵消。占比下降部分源于其他区域增长，不应自动理解为经营改善。15.5% 仍高于本报告 15% 绿灯线。

**压力方向**：大中华区收入再下降 10% 对应 6,437.7 收入敏感度，约为集团 FY2025 收入的 1.5%；利润冲击不能机械按同一比例推算，因为产品组合、区域成本和经营杠杆不同。地缘与制造集中风险还需另做供应链情景。

来源：FY2025 Form 10-K，Item 7 pp.21–22、Item 8 Note 13 pp.46–48。

## 06｜Services 毛利集中度：三年黄灯，护城河与单点冲击并存

| 财年 | Services 毛利 | 集团毛利 | 占比 | 信号 |
|---|---:|---:|---:|---|
| FY2023 | 60,345.0 | 169,148.0 | 35.7% | 黄 |
| FY2024 | 71,050.0 | 180,683.0 | 39.3% | 黄 |
| FY2025 | 82,314.0 | 195,201.0 | **42.2%** | **黄** |

最新原数：`82,314.0 ÷ 195,201.0 = 42.2%`。

**CPA 解读**：较高服务占比对利润质量是正面因素，这里的“黄灯”不是否定商业模式，而是提醒最高毛利利润池对平台监管和授权安排更敏感。方向设为 lower，是风险监控口径，不应误读成希望服务占比下降。

**压力方向**：若 Services 毛利发生 10% 冲击且没有成本缓解，静态毛利影响为 `82,314.0 × 10% = 8,231.4`，相当于集团毛利的 4.2%。该敏感度不代表 Google 或 DMA 的实际损失率，只提供估值压力测试量级。

来源：FY2025 Form 10-K，Item 1A pp.13–14、Item 7 pp.23–24、Item 8 p.29、Note 2 pp.35–36。

---

# 三、管理层量化承诺与兑现度

## 评分纪律

- `met` 与 `exceeded` 计 100 分；`missed` 与 `delayed` 计 0 分；`ongoing` 不纳入分母。
- 定性区间保持保守，不把“约 5%”机械当成精确上限，也不把区间目标硬算兑现率。
- 承诺证据保留 T1/T2：官方业绩会为 T1，长期可检索的第三方文字转录为 T2；实际结果只采用 T1 官方披露。
- Apple 自 2020 年起不提供精确年度总营收指引。以下均为季度、资本回报、长期目标或明确产品节点，绝不改写成年度总营收承诺。

| 承诺包 | 目标与量化节点 | 实际结果 | 状态 |
|---|---|---|---|
| FY2024 Q1 | 收入与上年相近；毛利率 45%–46% | 收入 +2.1%；毛利率 45.9% | met |
| FY2024 Q3 | 收入低个位数；Services/iPad 双位数；毛利率 45.5%–46.5% | 收入 +4.9%；Services +14.1%；iPad +23.7%；毛利率 46.3% | exceeded |
| FY2024 Q4 | 收入增速约 5%；Services 双位数；毛利率 45.5%–46.5% | +6.1%；+11.9%；46.2% | met |
| FY2025 Q1 | 收入低至中个位数；Services 双位数；毛利率 46%–47% | +4.0%；+13.9%；46.9% | met |
| FY2025 Q2 | 收入低至中个位数；Services 低双位数；毛利率 46.5%–47.5% | +5.1%；+11.6%；47.1% | met |
| FY2025 Q3 | 收入低至中个位数；毛利率 45.5%–46.5%，含 900.0 关税假设 | 收入 +9.6%；毛利率 46.5%；实际关税约 800.0 | exceeded |
| FY2025 Q4 | 收入中至高个位数；Services 约 13.3%；毛利率 46%–47% | +7.9%；+15.1%；47.2% | exceeded |
| 2024 回购授权 | 新增最高 110,000.0 | FY2025 Q4 使用最后 19,800.0，额度用尽 | met |
| 2024 股息 | 0.24 → 0.25 美元／股，+4% | 已宣派并支付 | met |
| 2025 回购授权 | 新增最高 100,000.0，无固定截止日 | FY2025 年末仅使用 221.0 | ongoing |
| 2025 股息 | 0.25 → 0.26 美元／股，+4% | 已宣派并支付 | met |
| Net Cash Neutral | 随时间推进至净现金中性，无截止日 | 净现金 50,021.0 → 33,763.0 | ongoing |
| Apple 2030 | 2030 全价值链与产品碳中和；较 2015 减排 75% | 2025-04 已减排超过 60% | ongoing |
| 个性化 Siri | 2024 秋季起及随后一年提供特定功能 | 2025-03 承认需要更长时间；2025-12 仍指向下一年 | **delayed** |
| AI 语言与地区扩展 | 2025 年 4 月新增 8 种语言、2 个本地化英语市场、欧盟与 Vision Pro | 2025-03-31 已覆盖承诺范围 | met |

**结果**：12 个到期可评分承诺包中，8 个 met、3 个 exceeded、1 个 delayed，`11 ÷ 12 = 91.7%`。三项 ongoing 不进入分母。个性化 Siri 延期与 Apple Intelligence 其他功能按期上线是不同功能包，既不能把延期扩大成整个 AI 平台失败，也不能用其他节点上线抵销延期记录。

详细逐条承诺、执行者、原文含义、来源链接、证据分级和评分方法已写入 `AAPL.US.json` 的 `managementCredibility.promises`。

---

# 四、估值与下行压力测试框架

## 1. 研究者基准假设，不是公司指引或一致预期

| 假设 | 基准值 | 依据与边界 |
|---|---:|---|
| 显性预测期 | 5 年 | 成熟平台中期情景 |
| 收入 CAGR | 6.0% | Services 渗透与硬件成熟并存 |
| 毛利率 | 47.0% | 接近 FY2025 的 46.9% |
| EBIT 率 | 32.0% | 接近 FY2025 的 32.0% |
| 有效税率 | 16.5% | 略高于 FY2025 的 15.6%；不把 FY2024 State Aid 一次性税项常态化 |
| CapEx / 收入 | 3.0% | 接近三年区间，保留 AI 与基础设施投入空间 |
| D&A / 收入 | 2.8% | 接近 FY2025 的 2.8% |
| 增量营运资金投资 / 收入增量 | 0.0% | 不把负 CCC 的供应商融资释放永久资本化 |
| WACC | 8.5% | 成熟平台中性研究假设 |
| 永续增长率 | 3.0% | 不高于长期名义经济增长的中性假设 |
| 情景 PE | 24–32x | 研究情景区间，不是实时可比公司统计 |
| 情景 EV/EBITDA | 18–24x | 研究情景区间，不是实时可比公司统计 |

FY2024 有效税率 24.1%，包含欧盟 State Aid 一次性净税项约 10.2 billion；FY2023 与 FY2025 分别为 14.7%、15.6%。历史 ROE、SBC/NI 和 FCF/NI 全部保留 GAAP 净利润，没有为了美化趋势擅自调整 FY2024 净利润。

## 2. 当前价格已包含很强的持续性

参考价 `338.65 ÷ FY2025 摊薄 EPS 7.46 = 45.4x`。这意味着市场不只为现有硬件利润定价，还在为服务持续增长、监管冲击可控、资本回报延续和长期利润率稳定支付溢价。基准情景与 24–32x PE 区间的对照应作为估值纪律，而不是用高 ROE 为高倍数自证合理。

## 3. 建议在工作台分别测试的四组情景

1. **服务监管冲击**：下调 Services 增速与毛利率，不用媒体估计的 Google 付款额冒充官方基数。
2. **现金周期逆转**：缩短 DPO、延长 DSO、提高库存天数，并提高 CapEx/收入，观察 FCF 与估值的联动。
3. **大中华区承压**：同时下调区域收入和供应链效率，避免只做单一收入敏感度。
4. **资本回报减速**：降低回购并提高 SBC 假设，检验 EPS 增长中有多少依赖分母下降；同时考虑权益和净现金安全边际改善的反向作用。

---

# 五、核心报表原数与来源索引

## 1. 利润表与现金流

| 指标 | FY2023 | FY2024 | FY2025 | 官方定位 |
|---|---:|---:|---:|---|
| Products 收入 | 298,085.0 | 294,866.0 | 307,003.0 | FY2025 10-K，Item 8，p.29 |
| Services 收入 | 85,200.0 | 96,169.0 | 109,158.0 | 同上 |
| 总收入 | 383,285.0 | 391,035.0 | 416,161.0 | 同上 |
| 销售成本 | 214,137.0 | 210,352.0 | 220,960.0 | 同上 |
| 总毛利 | 169,148.0 | 180,683.0 | 195,201.0 | 同上 |
| R&D | 29,915.0 | 31,370.0 | 34,550.0 | 同上 |
| SG&A | 24,932.0 | 26,097.0 | 27,601.0 | 同上 |
| EBIT | 114,301.0 | 123,216.0 | 133,050.0 | 同上 |
| GAAP 净利润 | 96,995.0 | 93,736.0 | 112,010.0 | 同上 |
| OCF | 110,543.0 | 118,254.0 | 111,482.0 | Item 8，p.33 |
| CapEx | 10,959.0 | 9,447.0 | 12,715.0 | 同上 |
| 股息及等价物 | 15,025.0 | 15,234.0 | 15,421.0 | 同上 |
| 回购现金支出 | 77,550.0 | 94,949.0 | 90,711.0 | 同上 |
| SBC | 10,833.0 | 11,688.0 | 12,863.0 | p.33；Note 11 pp.44–45 |
| D&A | 11,519.0 | 11,445.0 | 11,698.0 | p.33 |

勾稽：Products + Services = 总收入；总收入 − 销售成本 = 总毛利；总毛利 − R&D − SG&A = EBIT；OCF − CapEx = FCF。

## 2. 资产负债表与附注

| 指标 | FY2023 | FY2024 | FY2025 | 官方定位 |
|---|---:|---:|---:|---|
| 现金及现金等价物 | 29,965.0 | 29,943.0 | 35,934.0 | FY2023 p.30；FY2025 p.31 |
| 流动有价证券 | 31,590.0 | 35,228.0 | 18,763.0 | 同上及 Note 4 |
| 非流动有价证券 | 100,544.0 | 91,479.0 | 77,723.0 | 同上及 Note 4 |
| 贸易应收账款净额 | 29,508.0 | 33,410.0 | 39,777.0 | FY2023 p.30；FY2025 p.31 |
| Vendor non-trade receivables | 31,477.0 | 32,833.0 | 33,180.0 | 同上 |
| 存货 | 6,331.0 | 7,286.0 | 5,718.0 | 同上 |
| 应付账款 | 62,611.0 | 68,960.0 | 69,860.0 | 同上 |
| 总递延收入 | 12,100.0 | 12,800.0 | 13,700.0 | Note 2；披露精度 0.1 billion |
| 经营租赁 ROU 资产 | 10,661.0 | 10,234.0 | 11,205.0 | Note 8 pp.41–42 |
| 经营租赁负债总额 | 11,818.0 | 11,534.0 | 12,490.0 | Note 8 pp.41–42 |
| 商业票据 | 5,985.0 | 9,967.0 | 7,979.0 | p.30/p.31；Note 9 |
| 流动定期债务 | 9,822.0 | 10,912.0 | 12,350.0 | 同上 |
| 非流动定期债务 | 95,281.0 | 85,750.0 | 78,328.0 | 同上 |
| 股东权益 | 62,146.0 | 56,950.0 | 73,733.0 | FY2023 p.30；FY2025 p.31 |

FY2022 期初基数：贸易应收 28,184.0、存货 4,946.0、应付账款 64,115.0、股东权益 50,672.0，均来自 FY2023 Form 10-K，Item 8，p.30。

**递延收入精度**：Apple 直接披露总额为 12.1、12.8、13.7 billion。流动部分有百万美元精确值，非流动部分只能由总额近似推算，因此本数据包不伪造非流动递延收入的精确百万美元值。

**租赁口径**：`leaseLiabilitiesTotal_IFRS16` 是为工作台兼容保留的字段名，Apple 实际按 ASC 842 披露；本数据包只存经营租赁负债。FY2025 经营租赁为 12,490.0，融资租赁另为 1,230.0，合计 13,720.0；融资租赁 ROU 资产 1,033.0 也不混入经营租赁字段。

## 3. 官方申报与公开材料

- [Apple FY2025 Form 10-K](https://www.sec.gov/Archives/edgar/data/320193/000032019325000079/aapl-20250927.htm)：Accession `0000320193-25-000079`，2025-10-31 申报。
- [Apple FY2023 Form 10-K](https://www.sec.gov/Archives/edgar/data/320193/000032019323000106/aapl-20230930.htm)：Accession `0000320193-23-000106`，2023-11-03 申报。
- [Apple Q1 FY2024 业绩与 22 亿活跃设备](https://www.apple.com/newsroom/2024/02/apple-reports-first-quarter-results/)。
- [Apple Q2 FY2024 业绩、110B 回购与股息](https://www.apple.com/newsroom/2024/05/apple-reports-second-quarter-results/)。
- [Apple Q3 FY2024 业绩](https://www.apple.com/newsroom/2024/08/apple-reports-third-quarter-results/)。
- [Apple Q4 FY2024 业绩](https://www.apple.com/newsroom/2024/10/apple-reports-fourth-quarter-results/)。
- [Apple Q1 FY2025 业绩](https://www.apple.com/newsroom/2025/01/apple-reports-first-quarter-results/)。
- [Apple Q2 FY2025 业绩、100B 回购与股息](https://www.apple.com/newsroom/2025/05/apple-reports-second-quarter-results/)。
- [Apple Q3 FY2025 业绩](https://www.apple.com/newsroom/2025/07/apple-reports-third-quarter-results/)。
- [Apple Q4 FY2025 业绩](https://www.apple.com/newsroom/2025/10/apple-reports-fourth-quarter-results/)。
- [Apple 2030 碳中和承诺](https://www.apple.com/newsroom/2020/07/apple-commits-to-be-100-percent-carbon-neutral-for-its-supply-chain-and-products-by-2030/)。
- [Apple 2025 年减排超过 60% 进展](https://www.apple.com/newsroom/2025/04/apple-surpasses-60-percent-reduction-in-global-greenhouse-gas-emissions/)。
- [Apple Intelligence 初始公告](https://www.apple.com/newsroom/2024/06/introducing-apple-intelligence-for-iphone-ipad-and-mac/)。
- [Apple Intelligence 语言与地区扩展承诺](https://www.apple.com/newsroom/2025/02/apple-intelligence-expands-to-more-languages-and-regions-in-april/) 及 [实际发布](https://www.apple.com/newsroom/2025/03/apple-intelligence-features-expand-to-new-languages-and-regions-today/)。
- [Apple 2025-12-01 官方 Siri 最新节点](https://www.apple.com/newsroom/2025/12/john-giannandrea-to-retire-from-apple/)。
- [Yahoo Finance AAPL 历史行情](https://finance.yahoo.com/quote/AAPL/history/)：USD 338.65，2026-12-11 收盘快照。

---

## 最终结论

Apple 的估值溢价有真实财务基础：生态入口把硬件规模转成高毛利服务利润，负 CCC 与低资本开支强度释放现金，回购再把现金转成每股复利。但同样真实的，是 FY2025 现金转化率下降、服务毛利集中、区域压力、SBC 成本与监管单点冲击。171.4% ROE 既不是“经营效率神话”的全部，也不是“财务杠杆危险”的充分证据；它是强盈利与长期缩股共同作用的会计结果。

最严谨的研究结论不是简单地说“Apple 值得软件估值”，而是：**先承认生态现金流的质量，再用服务监管、营运资金、区域与资本回报四组压力测试检验持续性，最后单独判断 45.4x 历史摊薄 PE 是否提供足够回报。**
