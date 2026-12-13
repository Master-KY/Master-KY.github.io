# Kimi 3.1 Pro 作战指令 #05：海底捞国际控股 Haidilao (`6862.HK`) 连锁餐饮研究数据包与 CPA 审计底稿

> **工作区与项目目录**：`g:\我的雲端硬碟\Cool Stuff\cool01`
> **你的角色**：消费与连锁餐饮投研分析官 + CPA 财务审计专家 + JSON/Python 数据工程师。
> **任务核心目标**：为系列 01《看懂一家公司》**v2.0 正式发布版** 交付第 4 家（也是收官拼图）公司——**海底捞国际控股有限公司（Haidilao International Holding Ltd., `6862.HK`）** 的全套双语审计底稿、标准化数据包 `6862.HK.json` 与独立 Python 勾稽校验脚本，与已上线的 **泡泡玛特（IP 潮玩零售）+ Apple（消费科技）+ 汇丰控股（商业银行）** 共同组成四大行业全覆盖矩阵！

---

## 一、绝对物理隔离红线（严禁触碰！）

本次任务 **只允许创建/写入以下 4 个海底捞专属文件**，**绝对不要修改**任何现有前端、引擎、索引、行情或部署文件（由 Antigravity 总架构师终审后统一接入上线）：
1. `cool01/research/raw-notes/haidilao_dining_and_audit_report.md`（深度中文+英文摘要连锁餐饮研究与 CPA 排雷审计底稿）
2. `cool01/data/companies/6862.HK.json`（标准化 100% 双语数据包，完全适配工作台 v2.0 引擎）
3. `cool01/research/scripts/build_haidilao.py`（可选：如用脚本构建 `6862.HK.json`，保证口径透明可复现）
4. `cool01/research/scripts/validate_haidilao.py`（独立零外部依赖 Python 标准库校验脚本，**只从最终 `6862.HK.json` 报表原数独立复算**，不导入 `build_haidilao` 中间结果）

**目录卫生红线**：请勿在 `cool01/research/raw-notes/` 留下体积庞大的原始 PDF/HTML 转存文件（如需临时解析请放在系统临时目录并清理，最终仓库只保留上述 4 个干净文件）。
**严禁修改**：`index.html`、`workbench/*`、`tools/*`、`assets/js/*`、`assets/css/*`、`data/companies.json`、`data/market-pulse.json`、`scripts/fetch_market_pulse.py`、`.github/workflows/*`、`data/companies/9992.HK.json`、`data/companies/AAPL.US.json`、`data/companies/0005.HK.json`。

---

## 二、研究范围、会计准则与 3 大海底捞专属 CPA 防坑纪律

1. **研究财年**：以海底捞国际控股（`6862.HK`）港交所官方已发布的**最新 3 个完整经审计财年**为准（优先 **FY2023、FY2024、FY2025**；若 FY2025 经审计年报已发布则严格取 FY2023–FY2025，否则如实取 FY2022–FY2024 并明确说明；绝不编造未审计或预测数字冒充年报原数！）。
2. **三大海底捞 CPA 口径红线（务必严守！）**：
   - **① 持续经营口径一致性（分拆特海国际后）**：海底捞已于 2022 年末分拆海外业务（特海国际 `9658.HK`）上市。所有利润表、现金流与门店/翻台率序列必须严格统一在**持续经营业务（Continuing Operations，主要为大中华区）**口径下，严禁把分拆前含海外的旧数与分拆后混拼！
   - **② 港股年报“千元 → 百万元”精确换算**：海底捞港交所年报主表通常以 **人民币千元（RMB'000）** 披露！入库 `6862.HK.json` 必须**统一换算为百万元人民币（`RMB_Million`，除以 1,000 后保留 1 位小数）**，严禁把千元直接当百万元导致量级放大 1,000 倍，并在 `citations` 说明原表单位与换算规则。
   - **③ IFRS 16 门店租赁还原 + 原材料毛利口径澄清**：
     - 海底捞利润表通常按“自然性质（Nature of expense）”列示（`原材料及易耗品成本`、`员工成本`、`折旧及摊销`、`租金及相关开支`等），而非传统制造企业的 `Cost of Sales / Gross Profit`。
     - 请按连锁餐饮投研通例定义清晰可复算的 **`costOfSales = rawMaterialsAndConsumablesExp`**、`grossProfit = revenueTotal - costOfSales`、`grossMarginPct = grossProfit / revenueTotal * 100`（即食材毛利率，餐饮行业最核心的“餐厅食材毛利”），同时在 `incomeStatement` 如实单列 `employeeCosts`、`depreciationPPE`、`depreciationROUAssets_IFRS16`、`amortizationIntangibles`、`propertyRentalsAndRelatedExp`、`impairmentLossesPPEAndROU` 与 `operatingProfitEBIT`（并注明与年报“除税前利润”之间的财务费用/其他收益调节桥，绝不糊弄！）。
     - 现金流表必须像泡泡玛特一样严格做 **IFRS 16 门店租赁还原**：`leaseAdjustedOCF = operatingCashFlow_IFRS - leasePrincipalAndInterestPaid_IFRS16`、`freeCashFlow_LeaseAdjusted = leaseAdjustedOCF - capexPPE - capexIntangibles`！
3. **跨币种与市场快照**：
   - **会计准则**：`IFRS`；**报表币种**：`RMB`，单位：`RMB_Million`；**港股交易币种**：`HKD`。
   - `meta.fxRateRmbToHkd`：采用官方近期 **RMB→HKD** 汇率（如 `1.08` 左右，须注明具体日期与权威来源如 HKMA / CFETS / Open FX），确保 `(equityValue_RMB / dilutedSharesMillion) * fxRateRmbToHkd = 每股港元价值`。
   - `meta.latestMarketSnapshot.referenceSharePriceHkd`：采用最新真实可查的 **`6862.HK` 港元收盘价**（注明真实日期与来源，仅作估值参照）。
4. **100% 双语与零水印铁律**：所有人类可读文字必须为 `{ "zh": "...", "en": "..." }` 非空双语对象；严禁残留 `originReferrer`、`项目任务书`、`作战指令`、`根据提示词` 等字样。

---

## 三、核心研究命题（写入 `behavioralMoat` 与深度底稿）

围绕核心问题：**“一家开在商场里、背着刚性房租和庞大员工团队的火锅巨头，如何在 2021 年盲目扩店暴雷后靠‘翻台率经营杠杆 + 啄木鸟止血 + 高分红现金牛’完成自救，又为何面临客单价承压与第二曲线考验？”**，拆解 3 大商业与财报映射驱动：
1. **单店经济铁三角（门店数 × 翻台率 × 客单价）× 极高经营杠杆**
   - 逻辑：火锅店不像软件或潮玩，每家店一开业就背上固定员工薪资、折旧与多年期商场租约。当翻台率跨越盈亏平衡线后，多翻出来的每一桌在扣掉约 38%–40% 食材成本后几乎直接落袋为利润；反之，一旦客单价下滑或翻台率跌落，经营杠杆也会反向吞噬利润。
   - 财报映射：用 3 年 `avgTableTurnoverRateX`（平均翻台率）、`avgSpendingPerGuestRmb`（顾客人均消费）、`totalHaidilaoStores`（门店总数）、员工成本率与经营利润率走势做定量交叉验证，给出“翻台率变动 ±0.2 次/天”的直观收入与利润敏感度。
2. **“啄木鸟 → 硬骨头 → 加盟与红石榴计划”：收缩止血后的第二曲线边界**
   - 逻辑：2021 年激进扩店引发巨额闭店减值后，管理层启动“啄木鸟计划”关停低效门店、提出“翻台率不达 4.0 次/天不规模扩店”的纪律，随后通过“硬骨头计划”择机重开、于 2024 年正式开放加盟模式，并推出“红石榴计划”（焰请烤肉铺子、小嗨火锅等副牌）探索多品牌孵化。
   - 财报映射与风险边界：用 3 年自营/加盟/副牌门店数、新开/关店数量、副牌（其他餐厅经营）收入占比及资产减值损失做冷峻核验——**不把早期副牌当成已验证的增长引擎，客观评估其体量占比与资本开支风险**。
3. **现款现货负营运资金 × 低扩店 CapEx 下的“高派息现金牛”**
   - 逻辑：餐厅到店消费即时收现（极低贸易应收账款）、食材高频周转、叠加供应商账期，使海底捞在放缓重资产扩店后变成一台充沛的现金机器；管理层顺势将派息率大幅提升（FY2023–FY2024 曾高达 90%–95% 区间）。
   - 财报映射：用 3 年 `leaseAdjustedOCF`、`capexPPE`、`freeCashFlow_LeaseAdjusted`、`dividendsPaid`、广义净现金与派息率轨迹验证，同时指出高派息背后的双刃剑——成长空间放缓与资本留存变薄。

---

## 四、连锁餐饮专属 CPA 六大排雷红绿灯（必须 100% 遵循 JSON 动态规则格式！）

每项必须包含：`id`、`name`（双语）、`formula`、`direction`、`unit`、`valuesByYear`（3 年）、`latestValue`、`thresholds: { green, yellow }`、`status`（必须与 `direction`+`thresholds` 复算完全一致！）、`metrics`（底层逐年原数）、`calculation`（双语：代入最新财年年报原数的完整四则运算！）、`cpaCommentary`（双语：CPA 深度解读与压力测试方向）、`source`（双语：精确到年报页码与附注）：

| # | 建议 `id` | 排雷指标（大白话 + CPA 视角） | `direction` | `unit` | 建议阈值 (`green` / `yellow`) | 必查 CPA 重点 |
|---|---|---|---|---|---|---|
| 1 | `hdl_lease_adjusted_cash_quality` | **IFRS 16 租金还原后真实现金含金量** | `"higher"` | `"x"` | `green: 1.0, yellow: 0.75` | 公式：`(经营现金流 OCF − 租赁本金及利息付款) ÷ IFRS 净利润`。剔除 IFRS 16 把门店租金挪到融资活动造成的 OCF 虚增，检验盈利成色。 |
| 2 | `hdl_table_turnover_health` | **核心翻台率生死线（次/天）** | `"higher"` | `"x"` | `green: 3.8, yellow: 3.2` | 指标：海底捞餐厅平均翻台率（次/天）。`metrics` 同步列示同店翻台率（如有）、顾客人均消费（RMB）与门店总数，警惕“以价换量”（客单价持续下行换取翻台率）。 |
| 3 | `hdl_labor_and_rent_rigidity` | **员工成本 + 门店租金刚性费用率** | `"lower"` | `"pct"` | `green: 36.0, yellow: 42.0` | 公式：`(员工成本 + 使用权资产折旧 + 物业租金及相关开支) ÷ 总收入 × 100`。把 IFRS 16 折旧化的固定租金与变动租金加回合并，看透真实的“人效 + 房效”刚性压力！ |
| 4 | `hdl_store_impairment_ratio` | **闭店与单店资产减值侵蚀率** | `"lower"` | `"pct"` | `green: 3.0, yellow: 8.0` | 公式：`物业厂房设备及使用权资产减值损失净额 ÷ 经营利润 EBIT × 100`（取绝对值/净计提正数）。追踪闭店减值是否真正出清，或因副牌试错/老店老化再度抬头。 |
| 5 | `hdl_lease_leverage_rigidity` | **门店租约刚性杠杆（租赁负债 / EBIT）** | `"lower"` | `"x"` | `green: 1.2, yellow: 2.2` | 公式：`IFRS 16 租赁负债总额 ÷ 经营利润 EBIT`。评估多年期不可撤销商场租约相对于当前盈利的刚性包袱。 |
| 6 | `hdl_payout_sustainability` | **超高派息率与现金留存边界** | `"lower"` | `"pct"` | `green: 70.0, yellow: 90.0` | 公式：`年度宣派普通股股息总额 ÷ 归母净利润 × 100`（官方或复算宣派派息率；在 `metrics` 同步列示现金流实际派息 `dividendsPaid` 与 `freeCashFlow_LeaseAdjusted`）。超过 90% 标黄提醒关注再投资安全边际与自由现金流覆盖度。 |

> **CPA 纪律**：同样严禁为迎合叙事强行调成全绿！如客单价承压、超高派息率（>90%）或刚性费用率（>36%）客观触及黄灯或红灯，必须如实标色并写透压力测试！

---

## 五、核心 JSON 契约（必须 100% 适配工作台 v2.0 与 `market-pulse.js`！）

### 1. `meta` 区块
- `"schemaVersion": "2.0"`
- `"ticker": "6862.HK"`
- `"name": { "zh": "海底捞", "en": "Haidilao International" }`
- `"sector": { "zh": "可选消费 · 连锁餐饮零售", "en": "Consumer Discretionary · Chain Dining Retail" }`
- `"moatSection"`: 定制双语 `nav`（如 `单店经济与杠杆` / `Unit Economics`）、`title`、`note`。
- `"accountingStandard": "IFRS"`, `"reportingCurrency": "RMB"`, `"tradingCurrency": "HKD"`, `"fxRateRmbToHkd": <真实近期 RMB→HKD 汇率>`, `"unit": "RMB_Million"`, `"unitLabel": { "zh": "百万元人民币", "en": "RMB Million" }`。
- `"overviewKpis"`: 4 张精炼双语概览卡（1. 营业总收入 & YoY；2. 平均翻台率 & 客单价；3. IFRS 净利润 & 净利率；4. 租金还原后真实 OCF / FCF 或派息率）。
- `"latestMarketSnapshot"`: `dilutedSharesMillion`（最新财年加权平均摊薄股数，百万股，注明附注页码）+ `referenceSharePriceHkd`（最新真实 `6862.HK` 港元收盘价）+ 双语 `source`。
- `"auditTrail"`:
  ```json
  "auditTrail": {
    "reportPath": "../research/raw-notes/haidilao_dining_and_audit_report.md",
    "jsonPath": "../data/companies/6862.HK.json",
    "validatorPath": "../research/scripts/validate_haidilao.py"
  }
  ```

### 2. `historicalFinancials` 区块（注意 `customFieldLabels` 与 `market-pulse.js` 四键契约！）
- **`revenueMix`**（最新财年双语收入拆解，之和必须严格等于 `incomeStatement.revenueTotal[-1]`！）：
  - 例如：`海底捞餐厅经营` vs `外卖、调味品及多品牌其他业务`（按年报分部/收入明细精准加总）。
  - 配 `"revenueMixTitle": { "zh": "收入结构：主品牌餐厅 vs. 外卖与副牌", "en": "Revenue Mix: Core Restaurants vs. Delivery & New Brands" }`。
- **`incomeStatement`**（百万人民币，费用按正数存储并在 `citations` 标明）：
  - 必备核心键：`revenueTotal`、`revenueCoreRestaurants`、`revenueDeliveryAndOther`、`costOfSales`（注明即 `原材料及易耗品成本`）、`grossProfit`（`revenueTotal - costOfSales`）、`grossMarginPct`、`employeeCosts`、`propertyRentalsAndRelatedExp`、`depreciationPPE`、`depreciationROUAssets_IFRS16`、`amortizationIntangibles`、`impairmentLossesPPEAndROU`、`operatingProfitEBIT`、`operatingMarginPct`、`netProfitIFRS`、`attributableProfit`（归母净利润，如与集团净利略有少数股东差异请分列）。
  - **注意**：`computeLatestEbitda()` 会自动用 `operatingProfitEBIT + depreciationPPE + depreciationROUAssets_IFRS16 + amortizationIntangibles` 计算含使用权资产折旧的同口径 EBITDA（与 EV 扣除 IFRS 16 租赁负债口径完全对齐！），请确保这三项折旧摊销来自附注精确披露（若年报合并披露折旧摊销，请提供 `depreciationAndAmortization` 并在附注说明）。
- **`balanceSheet`**：
  - **【CRITICAL：`market-pulse.js` 零报错兼容四键（必须全为有限数字，禁止 `null`！）】**：
    - `cashAndEquivalents`
    - `termDepositsAndShortTermInvestments`（含定期存款、理财/结构性存款及金融资产投资，若某项为 0 填 `0.0`）
    - `bankBorrowingsTotal`（银行借款及其他计息借款总额）
    - `leaseLiabilitiesTotal_IFRS16`（流动 + 非流动租赁负债合计）
  - 其余餐饮核心资产负债表键：`tradeReceivables`、`inventoryNet`、`rightOfUseAssets_IFRS16`、`tradePayables`、`totalEquity` 等。
- **`cashFlow`**：
  - `operatingCashFlow_IFRS`、`capexPPE`、`capexIntangibles`（如无填 `0.0`）、`leasePrincipalAndInterestPaid_IFRS16`、`leaseAdjustedOCF`、`freeCashFlow_LeaseAdjusted`、`dividendsPaid`、`shareBuybacks`（如无填 `0.0`）。
- **`operationalKPIs`**：
  - `avgTableTurnoverRateX`（平均翻台率，次/天）、`avgSpendingPerGuestRmb`（顾客人均消费，元）、`totalHaidilaoStores`（海底捞餐厅总数，家）、`franchiseStores`（加盟餐厅数，家）、`otherBrandStores`（其他/红石榴品牌门店数，家）、`laborAndRentRatioPct`（人工+租金刚性费用率 %）、`payoutRatioPct`（宣派派息率 %）、`dilutedSharesMillion`。
- **`customFieldLabels`**（**必写！确保 100% 覆盖所有非内置新键，包括 `forensicChecks[*].metrics` 中的每个键，绝不在网页裸露英文变量名！**）：
  - 为 `revenueCoreRestaurants`、`revenueDeliveryAndOther`、`employeeCosts`、`propertyRentalsAndRelatedExp`、`impairmentLossesPPEAndROU`、`attributableProfit`、`avgTableTurnoverRateX`、`avgSpendingPerGuestRmb`、`totalHaidilaoStores`、`franchiseStores`、`otherBrandStores`、`laborAndRentRatioPct`、`declaredDividendsTotal` 等所有海底捞特色键提供中英双语标签！
- **`citations`**：在 `historicalFinancials.citations` 中提供 `incomeStatement`、`balanceSheetAndNotes`、`cashFlowAndLeaseOutflow`、`operationalKPIs` 四段双语出处。

### 3. `dcfAssumptionsBase` 区块（实体企业标准 FCFF DCF 模式）
- 必须包含全部 10 个核心 FCFF DCF 参数：
  - `projectionYears: 5`
  - `revenueCagr5YrBasePct`（研究者中性 5 年复合增速，例如 `4.0%–6.0%`，切忌拍脑袋给高增长）
  - `grossMarginTargetPct`（对应食材毛利率，接近最新实际）
  - `ebitMarginTargetPct`（研究者中性经营利润率，接近最新实际或审慎微调）
  - `effectiveTaxRatePct`（接近最新常态有效税率，例如 `25%–27%`）
  - `capexPctOfRevenue`（成熟期门店维护+适度新开/副牌 CapEx 占收比）
  - `daPctOfRevenue`（含 ROU 折旧在内的 D&A 占收比）
  - `nwcChangePctOfRevenueDelta`（保守设为 `0.0%`，不永久资本化供应商融资释放）
  - `waccBasePct`（港股成熟消费餐饮中性 WACC，例如 `9.0%–10.0%`）
  - `terminalGrowthPct`（永续增长率，例如 `2.0%–2.5%`）
- `comparableMultiples`：
  - `peers`: `["Yum China (9987.HK)", "Jiumaojiu (9922.HK)", "Super Hi (9658.HK)", "Darden Restaurants (DRI)"]`
  - `targetPERange`: 审慎研究情景区间（如 `[12, 18]`）
  - `targetEvEbitdaRange`: 审慎研究情景区间（如 `[6, 10]`）
- `rationale`（双语）：解释假设依据，独立复算基准 FCFF DCF 每股港元价值并与最新 `6862.HK` 港股价对比，不构成投资建议。

### 4. `managementCredibility` 区块（管理层言行核验）
- 收录 **至少 8 条** 可溯源量化/明确节点承诺（来自 2022–2025 年海底捞官方年报、业绩公告或 T1/T2 业绩会记录，如“啄木鸟计划”4.0 次/天扩店红线、硬骨头门店重开、2024 开放加盟战略、“红石榴计划”新品牌孵化进展、高派息政策、外卖/供应链效率目标等）。
- 状态仅允许：`exceeded`、`met`、`partial`、`missed`、`delayed`、`ongoing`、`pending`。
- **`ongoing` / `pending` 不计入 `overallScorePct` 分母**；状态法评分下 `achievementRatioPct` 建议保持 `null`（或在有明确精确量化比值时与 `credibility.js` 规则完全对齐）。

---

## 六、`validate_haidilao.py` 独立体检脚本验收标准

仅依赖 Python 标准库，从最终 `6862.HK.json` 独立复算并打印全量 PASS 报告：
1. 三表恒等式与单位量级检验：`revenueCoreRestaurants + revenueDeliveryAndOther = revenueTotal`、`revenueTotal - costOfSales = grossProfit`、`leaseAdjustedOCF = operatingCashFlow_IFRS - leasePrincipalAndInterestPaid_IFRS16`、`freeCashFlow_LeaseAdjusted = leaseAdjustedOCF - capexPPE - capexIntangibles`、`revenueMix` 之和等于最新财年 `revenueTotal`；
2. 4 个 `market-pulse.js` 净现金桥键全部为有限数字（禁止 `null`）；独立运行一次与 `dcf.js` 同公式的 5 年年末折现 FCFF DCF 复算，校验基准每股港元价值与 `referenceSharePriceHkd` 同量级（绝无千元/百万元 1,000 倍错位！）；
3. 六项餐饮排雷指标全部由报表原数独立复算并核对 `valuesByYear`、`latestValue` 与 `status`；
4. 所有财务表与排雷 `metrics` 键均具备双语标签（内置或 `customFieldLabels`）；
5. 管理层承诺评分独立复算（剔除 `ongoing` / `pending`）；全文件双语完整性与禁用字样零命中扫描。

完成后请回复：
1. 4 个生成文件的路径清单；
2. `python cool01/research/scripts/validate_haidilao.py` 的完整运行输出；
3. 精炼的 CPA 审账摘要（3 年核心数据、6 项排雷灯色、基准 DCF 每股港元估值 vs. 当前 `6862.HK` 港股价对比）。
