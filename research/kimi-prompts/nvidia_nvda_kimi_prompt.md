# Kimi Allegro 作战指令：英伟达 NVIDIA Corporation (`NVDA.US`) AI 算力全栈护城河与 US GAAP CPA 审计数据包

> **下发人**：Antigravity（总架构师 / 投研总监）
> **执行人**：Kimi Allegro（请务必在**全新独立聊天窗口**中执行本任务，严禁与其他公司混在同一上下文）
> **项目归属**：`Cool Stuff / cool01` 系列 01《看懂一家公司》v2.0 — **第 7 家暨系列 01 收官旗舰标的**（**AI 算力半导体 · CUDA 全栈锁定 × Data Center 70%+ 高毛利密码 × 近千亿美元表外供应链承诺 × 直接客户集中度与出口管制减值 × SBC 还原自由现金流与高周期估值校准**）
> **核心铁律**：CPA 级严谨、100% 官方 SEC Form 10-K 一手披露可溯源（精确到官方印刷页码 / Item & Note 编号）、零估算编造、100% 中英双语对称、绝不触碰任何共享前端代码。

---

## 一、任务目标与交付清单（仅产 3 个独立文件）

请精读 **英伟达公司（NVIDIA Corporation, `NVDA.US`）** 的官方 SEC Form 10-K 与业绩公告，严格锁定最新连续三个经审计完整财年——**FY2024（截至 2024-01-28）、FY2025（截至 2025-01-26）、FY2026（截至 2026-01-25）**，独立交付以下 **3 个文件**：

1. **深度研究与 CPA 审计底稿**：`cool01/research/raw-notes/nvidia_ai_compute_and_audit_report.md`
2. **双语标准化公司数据包**：`cool01/data/companies/NVDA.US.json`（严格遵循 Schema `v2.0`）
3. **零外部依赖 Python 勾稽校验脚本**：`cool01/research/scripts/validate_nvda.py`（仅用 Python 标准库 `json` / `math` / `re` / `unittest` / `pathlib`）

> ⚠️ **严格物理隔离禁令**：你**绝对不要修改** `cool01/data/companies.json`、`cool01/assets/js/engines/dcf.js`、`cool01/assets/js/ui/workbench.js`、`cool01/assets/js/ui/i18n.js`、`cool01/assets/js/ui/market-pulse.js`、`cool01/index.html`、`cool01/workbench/index.html`、`cool01/assets/js/ui/theme-scroll.js` 或任何其他已有文件。前端整合（含放宽 EBIT 滑块上限以适配半导体高利润率）、跨行业回归与全站上线将由 Antigravity 在完成 CPA 终审后统一执行。

---

## 二、官方信息源优先级（Tier-1 铁律）

所有财务、分部、客户集中度、供应链承诺、云算力租约、战略股权投资、SBC、回购与管理层承诺数据，**必须**取自以下官方一手文件，并在每项 `source` / `fieldSources` 中精确标注 **文件名 + Item / Note + 官方印刷页码（Printed Page Number，非 PDF 浏览器页码）**：

1. **T1 主源**：
   - `NVIDIA Corporation FY2026 Form 10-K`（财年截至 **2026-01-25**，2026 年 2 月提交 SEC：主取 FY2024–FY2026 合并利润表与合并现金流量表、FY2025–FY2026 合并资产负债表，以及全部关键附注——GAAP 分部与专业市场收入拆分、直接客户与应收账款集中度、按开票地分布的地区收入附注、有价证券与非上市股权投资、债务与商业票据、ASC 842 经营租赁、表外采购/供应链承诺与多年度云服务协议、存货与减值拨备、股份支付薪酬 SBC、股票回购与拆股后股本明细）。
   - `NVIDIA Corporation FY2025 Form 10-K`（财年截至 **2025-01-26**）与 `FY2024 Form 10-K`（财年截至 **2024-01-28**）：补齐 FY2024 期末资产负债表、FY2023 期末资产负债表基数（供 FY2024 平均权益 ROE 与 DIO/DSO/DPO 复算），以及 FY2024–FY2025 历史供应链承诺、云服务承诺与管理层指引原文。
   - `NVIDIA Q4 FY2026 / Q4 FY2025 / Q4 FY2024 Earnings Releases & CFO Commentary`（官方 GAAP → Non-GAAP 调节表与官方自由现金流 FCF 定义及年度汇总，必须与 Form 10-K 经审计现金流量表逐元勾稽）。
   - `NVIDIA Q1–Q3 FY2027 Form 10-Q & Earnings Releases (2026)`（**2026 年内发布的 FY2027 季报仅用于核验管理层承诺的兑现进度与未到期 `ongoing` 承诺——例如 Blackwell Ultra / Rubin 量产进度与 Q1 FY2027 起 Non-GAAP 纳入 SBC 的会计口径改革——绝不可混入 FY2024–FY2026 历史年度财务数组！**）。
2. **市场快照与货币口径**：
   - `accountingStandard`: `"US GAAP"`，`reportingCurrency`: `"USD"`，`tradingCurrency`: `"USD"`，`fxRateRmbToHkd`: `1.0`（沿用 `AAPL.US.json` 兼容字段名，实际币种为 USD，换算乘数 `1.0`），`unit`: `"USD_Million"`。
   - `referenceSharePriceHkd`：`NVDA`（NASDAQ）最近一个交易日美元收盘价（如 Yahoo Finance 官方报价，须写明精确日期与网址，并在 `source` 中说明字段名沿用工作台兼容键、实际为 USD）。

---

## 三、AI 算力半导体 CPA 审计 8 大必防雷区（逐条核验，绝不踩坑）

英伟达是全球资本市场估值分歧最大、**表外承诺与客户集中度陷阱最隐蔽**的半导体旗舰。提取与勾稽数据时，必须严格遵守以下 8 条铁律：

1. **严格锁定财年日历与 10 拆 1 拆股后全口径统一**：
   - 英伟达财年止于每年 1 月最后一个周日，**必须使用 `["FY2024", "FY2025", "FY2026"]`**（分别对应截至 2024-01-28、2025-01-26、2026-01-25 的三个最新经审计财年），严禁误用过时的 FY2023–FY2025！
   - 英伟达于 2024 年 6 月完成 **10-for-1 股票拆细**。请核验 FY2024–FY2026 所有加权平均摊薄股数、期末普通股数、每股收益（EPS）与每股股息（DPS）已 **100% 统一为拆股后口径**（约 24,000–25,000 百万股量级），绝不可混入拆股前的 ~2,490 百万股原数！
2. **双套收入分类体系完整勾稽（GAAP 报告分部 vs. 专业市场拆分）**：
   - 英伟达 Form 10-K 同时披露两套收入口径，**必须两套都提取并分别证明加总严格等于 `revenueTotal`**：
     - **GAAP 报告分部（含分部经营利润）**：`Compute & Networking` 与 `Graphics`（以及未分配总部及 SBC 费用 `All Other`）；
     - **专业市场拆分（华尔街核心追踪口径）**：`Data Center`（**并进一步拆出 `Data Center Compute` 与 `Data Center Networking`**！）、`Gaming`、`Professional Visualization`、`Automotive`、`OEM and Other`。
   - `historicalFinancials.revenueMix` 请采用 **FY2026 专业市场 5 项拆分**，直观呈现 Data Center 占比接近 90% 的真实结构。
3. **直面毛利率波动与出口管制减值（Blackwell 整机爬坡 + H20 US$4.5B 计提）**：
   - FY2026 英伟达 GAAP 毛利率由 FY2025 约 75.0% 回落至约 71.1%，背后叠加了两大关键会计事实：① 从 Hopper HGX 板卡向整机柜 Blackwell 系统迁移带来的初期成本结构变化；② 美国对 H20 出口许可管制突袭引发的 **约 US$4.5B 过剩存货与采购承诺计提**（全年存货及采购承诺减值准备总额飙升至约 US$7.2B）。
   - 请从 Form 10-K MD&A 与存货附注精确提取 **FY2024–FY2026 存货及采购承诺减值费用（`inventoryAndPurchaseObligationProvisions`）**，区分“结构性毛利率中枢”与“地缘政策突发减值”，绝不美化或略过！
4. **深挖表外“影子存货”：供应链采购承诺（~US$95B+）与多年度云服务协议（~US$27B）**：
   - 英伟达采用 Fabless（无晶圆厂）模式，资产负债表上的 `inventoryNet` 表面上很轻，但为了锁定台积电 CoWoS 先进封装与 SK 海力士/美光 HBM 产能，它在附注（Commitments & Contingencies / MD&A Contractual Obligations）中签下了巨额 **表外供应链采购承诺（Supply & Purchase Obligations，FY2026 期末近千亿美元级！）** 以及用于内部 AI 研发的 **多年度云服务协议承诺（Multi-Year Cloud Service Agreements，FY2026 期末约 US$27B）**。
   - **硬性要求**：必须从 FY2024、FY2025、FY2026 三年 Form 10-K 精确提取每一年的 `supplyAndPurchaseObligations` 与 `multiYearCloudServiceAgreements`（并区分账上已确认的 `prepaidSupplyAgreements` 预付供应款，注明是否已含于资产负债表以防重复计算），存入专属明细对象 `strategicInvestmentsAndCommitments`，直观暴露一旦云厂商 AI 资本开支放缓时表外承诺转化为减值损失的巨大杠杆！
5. **严辨直接客户 vs. 间接客户集中度，并拆穿“新加坡开票地”地理收入假象**：
   - 从 Form 10-K 集中度附注精确提取 FY2024–FY2026 **全部占比 ≥10% 的直接客户（Customer A / B / C / D）收入占比及合计值**，以及 **期末 ≥10% 大客户应收账款占比**；在底稿与排雷点评中清晰解释直接客户（ODM/OEM/分销商/CSP）与间接终端客户（超大规模云厂）的穿透关系。
   - 从地区收入附注提取按**客户开票地（Billing Location）**统计的美国、新加坡、中国台湾、中国内地（含香港）等地区收入占比，并**必须引用 Form 10-K 原文附注说明“新加坡高占比源于集中开票，实际物理交付至新加坡的比例极低”**——这是投行/买方尽调面试的高频真题！
6. **纯粹企业净现金桥（`market-pulse.js` 零报错契约）vs. 战略 AI 股权投资严格隔离**：
   - 本站只读引擎 `market-pulse.js` 与 `workbench.js` 计算净现金桥的固定公式为：
     `netCashUsdMillion = cashAndEquivalents + termDepositsAndShortTermInvestments - bankBorrowingsTotal - leaseLiabilitiesTotal_IFRS16`
   - 必须严格核验 FY2026 Form 10-K 资产负债表与公允价值/投资附注，确保四个字段全部为长度为 3 的有限数字数组（严禁 `null`/`NaN`）：
     - `cashAndEquivalents`：资产负债表 `Cash and cash equivalents`。
     - `termDepositsAndShortTermInvestments`：资产负债表 `Marketable securities`——**⚠️ 关键 CPA 核查**：请核对 Form 10-K 附注，确认资产负债表上的 `Marketable securities` 是纯流动债务有价证券，还是同时包含了公开上市的战略权益证券（Publicly-held equity securities）！若公开上市战略权益证券已并入 `Marketable securities`，请在 `fieldSources`、`citations` 与 `strategicInvestmentsAndCommitments` 中精确拆分披露其金额与占比；若公开/非上市战略权益证券列示在 `Other assets`（如 `Non-marketable equity securities`），则**绝不可将非上市私募 AI 股权混入现金桥**，必须单列审计！
     - `bankBorrowingsTotal`：`Short-term debt` + `Long-term debt`（含商业票据已提取余额如有；须核对资产负债表账面净值）。
     - `leaseLiabilitiesTotal_IFRS16`：**流动 + 非流动 ASC 842 经营租赁负债合计**（⚠️ 注意：英伟达资产负债表通常将流动经营租赁负债归入 `Accrued and other current liabilities`，务必从 **Leases 附注** 提取精确的流动 + 非流动经营租赁负债原数相加，不可偷懒填 `0` 或漏算流动部分！）。
7. **US GAAP ASC 842 现金流、官方 FCF 复算、诚实扣 SBC 与 FY2027 会计口径重大改革**：
   - 在 US GAAP（ASC 842）下，经营租赁现金流出**已计入经营现金流（OCF）**，绝不可像 IFRS 16 那样重复扣减租赁付款！
   - 必须严格按英伟达官方 Non-GAAP Free Cash Flow 定义复算并校验：
     `Official FCF = Net cash provided by operating activities − Purchases related to property and equipment and intangible assets − Principal payments on property and equipment and intangible assets`（请核对 FY2024–FY2026 现金流量表原数，验证精确勾稽至每百万美元！）。
   - 驱动 FCFF DCF 的 **`operatingProfitEBIT` 与 `operatingMarginPct` 严格采用官方 GAAP Operating Income 与 GAAP Operating Margin**（已诚实扣除全部 R&D 与 SBC 成本，绝不用剔除 SBC 的 Non-GAAP 利润虚增估值！）。
   - 同时在 `nonGaapReconciliation` 完整拆解 FY2024–FY2026 GAAP → Non-GAAP 净利润调节桥，计算 **SBC 还原后真实自由现金流（`sbcAdjustedFcf = freeCashFlow - shareBasedCompensation`）**，并在底稿与 `managementCredibility` 中重点记录英伟达宣布自 **Q1 FY2027 起不再从 Non-GAAP 指标中剔除 SBC** 这一标志性公司治理转向！
8. **高增长半导体周期的审慎 DCF 估值校准（防泡沫外推）与股数口径说明**：
   - `meta.latestMarketSnapshot.dilutedSharesMillion` 沿用 `AAPL.US.json` 的美股 Form 10-K 统一范式，采用 **FY2026 全年加权平均摊薄股数（Weighted-average diluted shares，百万股，自动覆盖 RSU 潜在稀释）**；同时在 `operationalKPIs.periodEndSharesMillion` 保留 FY2026 期末实际流通股数，并在 `source` 中清晰对比说明。
   - 面对英伟达过去三年 65%–126% 的爆发式增长与 ~60%+ 的巅峰 GAAP 经营利润率，DCF 基准假设必须体现**投行/买方周期审慎纪律**：前 5 年收入 CAGR 合理减速至可辩护区间（如 `14.0%–20.0%`），第 5 年目标 GAAP EBIT 率较巅峰适度回归（反映定制 ASIC / AMD 竞争与系统集成成本，例如 `50.0%–56.0%`），WACC 反映半导体高 Beta 与地缘出口风险（例如 `9.8%–11.2%`），永续增长率 `3.5%–4.0%`。
   - **前端滑块兼容性提示**：`dcf.js` 引擎原生支持 `ebitMarginTargetPct` 最高至 `100%`；若你经严谨推算认定的第 5 年合理 GAAP EBIT 目标率高于 `50%`（例如 `53.0%` 或 `55.0%`），请**如实填报该严谨经济参数，切勿为迎合旧滑块 `max="50"` 而人为压低**——Antigravity 将在前端整合阶段同步拓宽 `#ebit-slider` 上限！

---

## 四、`NVDA.US.json` 精确 Schema 规范（v2.0 · 适配新版 v3.0 展馆与麦肯锡速览工作台）

请严格按以下顶层结构输出 `cool01/data/companies/NVDA.US.json`：
- **双语键规范（适配全站 `简 | 繁 | ENG` 三语切换）**：JSON 中所有面向用户的文本**只写 `{ "zh": "...", "en": "..." }` 两键对称结构（严禁自行新增 `"tc"` 键！）**——全站前端会通过港式财经术语转换引擎 `zh-hk-converter.js` 自动把 `"zh"` 转为地道港繁。请确保 `"zh"` 全程使用规范简体中文财经术语，不混夹零散繁体字，无任何漏翻、AI 提示词痕迹或 URL 追踪参数（如 `utm_`）。
- **⚠️ 麦肯锡「高管速览」首句与数字胶囊写作规范（极其重要！）**：
  新版工作台的 `02 商业驱动`（`behavioralMoat[].psychologyLogic`、`financialImpact`）与 `04 CPA 排雷`（`forensicChecks[].cpaCommentary`）会自动做两件事：
  1. **提取第一句作大字号结论标题**：中文按第一个句号 `。` 切分，英文按第 32 字符后的第一个 `. ` 切分，其余内容收进可展开抽屉。因此每一条的**第一句必须是一句凝练、自洽的高管核心结论**（中文建议 `22–45` 字，英文 `15–28` 词，**首句内勿夹杂易误切分的缩写如 `U.S.`、`e.g.`、`vs.` 等**），第二句起再写深度会计推导、风险边界与数据明细。
  2. **自动抓取数字胶囊（Metric Pills）**：前端正则会自动抓取如 `75.0% 降至 71.1%`、`from 75.0% to 71.1%`、`US$215.9B`、`1.53x`、`36.0%` 等关键变动与数字展示为高亮胶囊，请在 `financialImpact` 与 `cpaCommentary` 中优先使用这类清晰紧凑的变动表达！

### 1. `meta`
- `schemaVersion`: `"2.0"`
- `ticker`: `"NVDA.US"`
- `name`: `{ "zh": "英伟达", "en": "NVIDIA Corp." }`
- `sector`: `{ "zh": "AI 算力半导体 · 加速计算与全栈生态", "en": "AI Semiconductors · Accelerated Computing & Full-Stack Platform" }`
- `tagline`: 一句话点出 CUDA 全栈生态护城河 × 数据中心高毛利引擎 × 近千亿表外供应链承诺与客户集中度审计（中英双语）
- `gallerySummary`（供新版首页 v3.0 六幕展馆 `00 巨幕` / `01 FT 卡片` / `02 排雷标本` 直接复用）：
  ```json
  "gallerySummary": {
    "heroMetric": "<如 71.1% 或 US$216B，<= 8 字符>",
    "heroMetricLabel": { "zh": "<= 10字核心指标名，如 FY26 GAAP 毛利率>", "en": "<= 24 chars label>" },
    "shortHook": { "zh": "<= 28字的一句话钩子，如：CUDA 全栈壁垒 × 千亿表外供应链承诺与客户集中度审计>", "en": "<= 68 chars hook>" },
    "specimenMetric": { "zh": "<= 12字反直觉标本大字，如：1.5x 表外供应承诺>", "en": "<= 24 chars specimen headline>" },
    "specimenSub": { "zh": "<= 22字标本副标题，含红绿灯数与核心看点>", "en": "<= 52 chars specimen subtitle>" }
  }
  ```
- `moatSection`: `{ "nav", "title", "note" }`（解释为什么看英伟达绝不能只看台面上爆发的营收与 70%+ 毛利率，必须同时穿透“近千亿美元表外采购承诺与云算力租约”、“前两大直接客户集中度与新加坡开票假象”以及“H20 出口管制减值与 SBC 真实现金转换”）
- `accountingStandard`: `"US GAAP"`
- `reportingCurrency`: `"USD"`
- `tradingCurrency`: `"USD"`
- `fxRateRmbToHkd`: `1.0`
- `unit`: `"USD_Million"`
- `unitLabel`: `{ "zh": "百万美元", "en": "USD Million" }`
- `fiscalYears`: `["FY2024", "FY2025", "FY2026"]`
- `overviewKpis`: 严格 4 张核心卡片（例如：`FY2026 营业总收入`、`GAAP 毛利率`、`GAAP 经营利润率 (EBIT)`、`FY2026 官方自由现金流`）；**每张卡的 `displayValue` 必须严格控制在 `<= 12` 字符**（如 `"US$215.9B"`、`"71.1%"`、`"60.X%"`、`"US$96.7B"`），确保前端大号粗体清晰美观！
- `latestMarketSnapshot`: `{ "dilutedSharesMillion": <FY2026 加权平均摊薄股数，百万股>, "referenceSharePriceHkd": <NVDA 最新美元收盘价>, "source": { "zh": "...", "en": "..." } }`
- `auditTrail`:
  ```json
  {
    "reportPath": "../research/raw-notes/nvidia_ai_compute_and_audit_report.md",
    "jsonPath": "../data/companies/NVDA.US.json",
    "validatorPath": "../research/scripts/validate_nvda.py"
  }
  ```

### 2. `historicalFinancials`
每个数值数组严格长度为 3（对应 `FY2024`, `FY2025`, `FY2026`），单位统一为 `USD_Million`（百分比字段为百分数如 `71.1`，周转天数为天 `days`，每股指标为 `USD`，股数为百万股 `Million`）：
- `incomeStatement`（须按 FY2026 Form 10-K 精确核对）：
  `revenueTotal`, `revenueDataCenter`, `revenueDataCenterCompute`, `revenueDataCenterNetworking`, `revenueGaming`, `revenueProViz`, `revenueAutomotive`, `revenueOemAndOther`, `revenueComputeAndNetworkingSegment`, `revenueGraphicsSegment`, `costOfSales`, `grossProfit`, `grossMarginPct`, `grossMarginNonGaapPct`, `inventoryAndPurchaseObligationProvisions`, `researchAndDevelopmentExp`, `sgaExp`, `operatingExpensesTotal`, `operatingProfitEBIT`（**官方 GAAP Operating Income，已诚实扣 R&D 与 SBC**）, `operatingMarginPct`（**GAAP Operating Income / Revenue × 100**）, `operatingProfitNonGaap`, `interestIncome`, `interestExpense`, `otherIncomeExpenseNet`, `profitBeforeTax`, `incomeTaxExpense`, `netProfitIFRS`（沿用兼容键，在 `customFieldLabels` 明确标为 **US GAAP 净利润 / US GAAP net income**）, `netProfitNonIFRS`（沿用兼容键，标为 **Non-GAAP 净利润 / Non-GAAP net income**）, `shareBasedCompensation`, `depreciationAndAmortization`
- `balanceSheet`：
  `cashAndEquivalents`, `termDepositsAndShortTermInvestments`（资产负债表 `Marketable securities`——须按雷区 6 附注核验是否含上市权益证券并明确注释）, `tradeReceivables`, `inventoryNet`, `prepaidExpensesAndOtherCurrentAssets`, `propertyAndEquipmentNet`, `operatingLeaseAssets`（或 `rightOfUseAssets_IFRS16` 并在 `customFieldLabels` 标为 ASC 842 经营租赁使用权资产）, `nonMarketableEquitySecurities`（私募/非上市战略权益投资账面值，严禁混入现金桥！）, `goodwillAndIntangiblesNet`, `totalAssets`, `tradePayables`, `accruedAndOtherCurrentLiabilities`, `shortTermDebt`, `longTermDebt`, `bankBorrowingsTotal`（`= shortTermDebt + longTermDebt`）, `operatingLeaseLiabilitiesCurrent`, `operatingLeaseLiabilitiesNoncurrent`, `leaseLiabilitiesTotal_IFRS16`（`= operatingLeaseLiabilitiesCurrent + operatingLeaseLiabilitiesNoncurrent`，严禁漏算流动部分！）, `totalLiabilities`, `totalEquity`
- `cashFlow`：
  `operatingCashFlow_IFRS`（沿用兼容键，在 `customFieldLabels` 标为 **经营现金流（US GAAP） / Operating cash flow (US GAAP)**）, `capexPPE`（Purchases related to property and equipment and intangible assets）, `principalPaymentsOnPpeAndIntangibles`（Principal payments on property and equipment and intangible assets，用于精确还原英伟达官方 FCF！）, `freeCashFlow`（官方 FCF = `OCF - capexPPE - principalPaymentsOnPpeAndIntangibles`）, `sbcAdjustedFcf`（`= freeCashFlow - shareBasedCompensation`）, `dividendsPaid`, `shareBuybacks`（Payments related to repurchases of common stock，正数绝对值）
- `operationalKPIs`：
  `dataCenterRevenueSharePct`, `topDirectCustomersCombinedSharePct`（全部披露 ≥10% 直接客户合计收入占比）, `topDirectCustomerSharePct`（最大单一直接客户 Customer A 占比）, `supplyCommitmentsTotalUsdMillion`（期末表外供应链采购承诺总额）, `cloudServiceAgreementsUsdMillion`（期末多年度云服务协议总额）, `dioDays`, `dsoDays`, `dpoDays`, `cashConversionCycleDays`, `rdToRevenuePct`, `sbcToRevenuePct`, `sbcToBuybacksPct`, `netCashUsdMillion`（扣除债务与 ASC 842 经营租赁负债后的净现金）, `periodEndSharesMillion`（期末流通股数，拆股后）, `dilutedSharesMillion`（加权平均摊薄股数，拆股后）, `epsDilutedGaapUsd`, `epsDilutedNonGaapUsd`, `dpsUsd`, `roePct`（平均股东权益回报率）
- `revenueMix` 与 `revenueMixTitle`：采用 **FY2026 五大专业市场收入**（`数据中心 Data Center`、`游戏 Gaming`、`专业视觉 ProViz`、`汽车 Automotive`、`OEM 及其他 OEM & Other`），确保五项之和严格等于 FY2026 `revenueTotal`！
- `tabLabels`：定制 4 个半导体专属财报 Tab 标题（如：`利润表、毛利与 SBC`、`资产负债、净现金与战略投资`、`现金流、官方 FCF 与回购`、`数据中心、周转与表外承诺 KPI`）。
- `customFieldLabels`：**⚠️ 极其重要！** 为 `incomeStatement`、`balanceSheet`、`cashFlow`、`operationalKPIs`、`forensicChecks[].metrics` 以及顶层 **`citations`** 中的**每一个键名**提供完整 `{ "zh": "...", "en": "..." }` 双语标签（跨行业测试 `test_cross_industry.py` 会强制校验 `citations` 键名是否 100% 覆盖！），确保前端绝不裸露英文变量名！
- `statementOrder`：明确指定 4 个 Tab 的展示顺序。

### 3. `strategicInvestmentsAndCommitments`、`nonGaapReconciliation` 与 `customerAndGeoConcentration`（英伟达专属底层审计明细）
存放供 CPA 复算与 Python 脚本交叉验证的原数数组（均为 FY2024–FY2026 三年序列，并在 `fieldSources` 逐项注页码）：
- **`strategicInvestmentsAndCommitments`**：
  - `supplyAndPurchaseObligations`（表外采购与供应链承诺总额，区分库存采购与长期供应/产能承诺如有分拆）, `prepaidSupplyAgreementsTotal`（资产负债表已确认预付供应款，流动+非流动）, `multiYearCloudServiceAgreements`（多年度云服务协议承诺总额）, `nonMarketableEquitySecurities`（非上市战略股权投资账面值）, `publiclyHeldEquitySecurities`（公开上市战略股权投资公允价值，并明确说明是否计入 Balance Sheet `Marketable securities` 或 `Other assets`）, `netCashReconciliationNote`（逐项解释现金、有价证券、债务、ASC 842 租赁负债及战略股权隔离口径）。
- **`nonGaapReconciliation`**：
  - `gaapNetIncome`, `adjStockBasedCompensation`, `adjAcquisitionRelatedAndOtherCosts`, `adjOtherGainsLossesInvestments`, `adjIncomeTaxImpact`, `nonGaapNetIncome`（按官方年度调节表逐项列示，并用 Python 验证逐年精确勾稽！同时注明自 Q1 FY2027 起不再剔除 SBC 的口径变更）。
- **`customerAndGeoConcentration`**：
  - 按年列出所有披露 ≥10% 直接客户占比（如 Customer A / B / C / D）、期末 ≥10% 应收账款集中度、按**开票地**拆分的主要地区收入（United States / Singapore / Taiwan / China incl. Hong Kong / Other），并附 `singaporeBillingFootnote` 说明开票地与物理交付地差异。

### 4. `forensicChecks`（严格 6 项 AI 算力半导体专属 CPA 排雷）
每项必须包含：`id`, `name`, `formula`, `direction` (`"higher"` | `"lower"`), `unit` (`"pct"` | `"x"` | `"days"`), `valuesByYear`（3 个数）, `latestValue`, `thresholds: { "green": ..., "yellow": ... }`, `status`（严格按 `latestValue` 与 `thresholds` 客观计算，绝不主观改灯！）, `metrics`（底层原数数组）, `calculation`（代入 FY2026 原数的完整中英算式）, `cpaCommentary`（首句核心结论 + 深度 CPA 审计洞察，直指风险点、局限与压力测试焦点）, `source`（精确印刷页码）。

必须覆盖以下 **6 大维度的半导体排雷**（客观严苛、不护短，须真实呈现黄灯/红灯风险点）：
1. **`semi_supply_commitment_overhang`（表外供应链采购承诺敞口：表外采购承诺 / 当年销售成本）**：`Supply & Purchase Obligations / Annual Cost of Revenue`（`lower`, `x`，建议：绿 ≤ `0.80x`，黄 ≤ `1.30x`，> `1.30x` 红灯）。直击 Fabless 巨头“账面存货看似精益、表外锁定超一年半销售成本的 CoWoS/HBM 产能承诺”之核心周期风险！
2. **`semi_customer_concentration`（直接客户收入集中度风险：全部披露 ≥10% 直接客户合计占比）**：`Sum of Disclosed >=10% Direct Customers Revenue Share`（`lower`, `pct`，建议：绿 ≤ `20.0%`，黄 ≤ `35.0%`，> `35.0%` 红灯）。在 `metrics` 中同步展示 `topDirectCustomerSharePct` 与应收账款大客户占比，揭示超大规模云厂与核心 ODM 高度集中带来的议价与周期共振风险（并点破新加坡开票地口径）。
3. **`semi_inventory_provision_drag`（存货与采购承诺减值侵蚀率：减值准备费用 / 营业总收入）**：`Inventory & Purchase Obligation Provisions / Total Revenue * 100`（`lower`, `pct`，建议：绿 ≤ `1.5%`，黄 ≤ `3.5%`）。精准量化 H20 出口管制 US$4.5B 计提及年度架构迭代（Hopper → Blackwell → Rubin）下的存货跌价与毁约敞口！
4. **`semi_sbc_adjusted_cash_conversion`（扣除 SBC 后的真实自由现金流含金量：(官方 FCF − SBC) / GAAP 净利润）**：`(Official FCF - Share-Based Compensation) / GAAP Net Income`（`higher`, `x`，建议：绿 ≥ `0.85x`，黄 ≥ `0.70x`）。剔除股权激励“纸面省现金”假象，同时检验 Blackwell 爆发期营运资金（应收+存货）扩张对现金转化的真实拉扯。
5. **`semi_receivables_dso_quality`（应收账款周转天数 DSO 与渠道信用质量）**：`Average Accounts Receivable / Total Revenue * 365`（`lower`, `days`，建议：绿 ≤ `45.0` 天，黄 ≤ `60.0` 天）。在 `metrics` 中列出 `tradeReceivables`、`averageTradeReceivables`、`receivablesGrowthPct`、`revenueGrowthPct`，核验爆发增长背后是否存在放宽账期或渠道压货迹象。
6. **`semi_cloud_and_equity_exposure`（AI 生态战略股权与多年度云算力租约敞口：(多年度云服务协议 + 非上市战略股权投资) / 期末股东权益）**：`(Multi-Year Cloud Service Agreements + Non-Marketable Equity Securities) / Total Stockholders' Equity * 100`（`lower`, `pct`，建议：绿 ≤ `15.0%`，黄 ≤ `30.0%`）。正面审计华尔街高度关注的“AI 循环投资 / 租回云算力（Circular AI Financing & Cloud Leasebacks）”资本风险敞口！（若公开上市战略权益证券未计入现金桥且另行披露，可在点评中并列说明总生态敞口）。

### 5. `behavioralMoat`（3 张高密度商业驱动卡片）
每张含 `id`, `title`, `psychologyLogic`, `financialImpact`, `source`（中英双语，严格遵守首句高管结论 + 紧凑数字胶囊规范）：
1. **CUDA 全栈软硬件锁定 × 年度架构迭代飞轮（Hopper → Blackwell → Rubin）**：为什么英伟达不是单纯卖硅片的周期厂，而是靠 CUDA、NVLink、InfiniBand/Spectrum-X 与系统级机柜交付形成极高开发者迁移成本与定价权，将整体毛利率维持在 70%+ 高位。
2. **Fabless 极轻资本开支杠杆 × 近千亿美元表外供应链承诺的双刃剑**：拆解台积电代工模式如何造就低至 ~2–4% 的 CapEx/Revenue 与近千亿美元自由现金流，同时揭示表外巨额 CoWoS/HBM 采购承诺与 H20 出口管制减值如何构成下行周期的最大反噬风险。
3. **~90% 数据中心单一引擎 × 回购资本回报与 AI 生态循环投入的估值边界**：客观剖析超大规模云厂 AI 资本开支周期与自研 ASIC（TPU/Trainium）竞争对长期利润率的压制，以及英伟达如何平衡 $40B+ 股票回购、$27B+ 云服务承诺与 AI 生态股权投资。

### 6. `dcfAssumptionsBase`（标准 FCFF DCF 引擎 · 100% 兼容 `dcf.js` 与 `market-pulse.js`）
请按 `dcf.js` 年末折现公式精确验算并输出以下结构（注意：无投资组合 SOTP 附加条，纯主业 FCFF + 纯净现金桥）：
```json
"dcfAssumptionsBase": {
  "valuationModel": "fcff",
  "projectionYears": 5,
  "revenueCagr5YrBasePct": <例如 14.0–19.0 之间、充分体现高基数减速的审慎 5 年 CAGR>,
  "grossMarginTargetPct": <例如 68.0–73.0，体现 Blackwell 成熟与长期竞争均衡>,
  "ebitMarginTargetPct": <基于 GAAP EBIT 的第 5 年目标率，已诚实扣 R&D 与 SBC，例如 50.0–56.0>,
  "effectiveTaxRatePct": <基于 FY2024–FY2026 实际有效税率与全球最低税/FDII 演变，如 15.0–17.0>,
  "capexPctOfRevenue": <审慎反映数据中心测试集群与研发设施投入，如 2.5–3.5>,
  "daPctOfRevenue": <如 1.2–2.0>,
  "nwcChangePctOfRevenueDelta": <审慎反映应收账款与存货随收入增长的营运资金占用，如 6.0–12.0>,
  "waccBasePct": <例如 10.0–11.0，反映半导体高 Beta、客户集中度与地缘出口管制溢价>,
  "terminalGrowthPct": <3.5 或 4.0>,
  "comparableMultiples": {
    "peers": [
      "Broadcom Inc. (AVGO.US)",
      "AMD (AMD.US)",
      "TSMC (TSM.US)",
      "Marvell Technology (MRVL.US)"
    ],
    "targetPERange": [22.0, 32.0],
    "targetEvEbitdaRange": [18.0, 26.0]
  },
  "rationale": {
    "zh": "解释为何对英伟达采用『GAAP EBIT（诚实扣 R&D 与 SBC）的 FCFF DCF + 严隔非上市股权的纯粹企业净现金』作为周期审慎估值框架；逐项写清收入减速假设、毛利率与 EBIT 率回归逻辑、营运资金占用、WACC 半导体风险溢价、精确复算出的企业价值 EV、净现金、股权价值、每股美元值与参考股价对比，声明仅作研究情景测算而非投资建议。",
    "en": "..."
  }
}
```

### 7. `managementCredibility`（管理层言行核验，10–14 条）
覆盖 **FY2024–FY2027（2023–2026 年）** 英伟达管理层（黄仁勋 Jensen Huang / 首席财务官 Colette Kress / 董事会）作出的核心可验证定量或明确里程碑承诺：
- **Blackwell 架构量产与出货爬坡承诺**（含早期掩膜微调延期背景与 Q4 FY2025 / FY2026 实际百亿级量产交付核验——若存在阶段性延迟或毛利率压力须客观评判！）
- **毛利率指引兑现（例如 FY2025/FY2026 回到 70%+ / mid-70s 区间）**
- **股票回购授权与资本回报兑现**（FY2025 US$50B 授权、FY2026 新增 US$60B 授权及实际执行进度）
- **年度架构迭代节奏（一年一代：Blackwell → Blackwell Ultra → Rubin）**
- **季度营收 / 毛利率核心指引兑现度（挑最具代表性的里程碑财季）**
- **Q1 FY2027 起 Non-GAAP 业绩不再剔除 SBC 费用之治理改革承诺**
- **FY2027 未届满年度目标（如 Rubin 全面放量、最新回购授权执行进度等）**：尚未届满年度一律严格标记 `"status": "ongoing"`，自动剔除出 `overallScorePct` 分母！
- 评分规则与全站一致：`exceeded` / `met` = 100，`partial` = 50，`missed` / `delayed` = 0；未到期目标标记 `"status": "ongoing"` 不计入分母！

### 8. `fieldSources`、`calculationBaselines`、`citations`、`evidenceSources`
- 结构完全对齐 `cool01/data/companies/0700.HK.json` 与 `AAPL.US.json`：
  - `fieldSources`：每一个财务数组科目按 FY2024/FY2025/FY2026 写明 Form 10-K Item/Note/印刷页码与口径说明；
  - `calculationBaselines`：记录 **FY2023 期末资产负债表基数**（`tradeReceivables`、`inventoryNet`、`tradePayables`、`totalEquity`，取自 FY2024 Form 10-K，供 FY2024 平均余额 DIO/DSO/DPO/ROE 精确复算！）及官方 FCF / Net Cash 口径说明；
  - `citations`：所有键名须同步录入 `historicalFinancials.customFieldLabels`（确保 `test_cross_industry.py` 100% 覆盖）；
  - `evidenceSources`：列出全部官方 SEC Form 10-K / 10-Q / Earnings Release 与行情 URL 及覆盖范围（严禁任何追踪参数）。

---

## 五、`validate_nvda.py` 自动化体检脚本硬性要求

请使用纯 Python 标准库编写 `cool01/research/scripts/validate_nvda.py`，至少包含以下断言并确保 **100% PASS**：
1. JSON Schema 完整性、所有双语字段 `{zh, en}` 非空且无 `"tc"` 键、无漏翻、无占位词（`TBD`/`TODO`/`FIXME`）、无 URL 追踪参数。
2. `market-pulse.js` 兼容契约检验（`cashAndEquivalents`、`termDepositsAndShortTermInvestments`、`bankBorrowingsTotal`、`leaseLiabilitiesTotal_IFRS16`、`revenueTotal`、`operatingMarginPct` 均为长度 3 的有限数数组，无 `null`/`NaN`；`fxRateRmbToHkd == 1.0`）。
3. `customFieldLabels` 100% 覆盖 `incomeStatement`、`balanceSheet`、`cashFlow`、`operationalKPIs`、`forensicChecks[].metrics` 以及顶层 `citations` 的所有键名。
4. **半导体 CPA 勾稽恒等式断言**：
   - 专业市场 5 项收入之和严格等于 `revenueTotal`（容差 `±2.0` USD mn 应对官方四舍五入）
   - `revenueDataCenterCompute + revenueDataCenterNetworking == revenueDataCenter`
   - GAAP 报告分部 `revenueComputeAndNetworkingSegment + revenueGraphicsSegment == revenueTotal`
   - `revenueTotal - costOfSales == grossProfit`，且 `grossProfit / revenueTotal * 100 ≈ grossMarginPct`
   - `grossProfit - researchAndDevelopmentExp - sgaExp == operatingProfitEBIT`（若利润表含其他经营费用项如收购终止费须显式列出并验证恒等式！），且 `operatingProfitEBIT / revenueTotal * 100 ≈ operatingMarginPct`
   - `nonGaapReconciliation` 逐年精准勾稽 `gaapNetIncome` → `nonGaapNetIncome`
   - `shortTermDebt + longTermDebt == bankBorrowingsTotal`
   - `operatingLeaseLiabilitiesCurrent + operatingLeaseLiabilitiesNoncurrent == leaseLiabilitiesTotal_IFRS16`
   - `operatingCashFlow_IFRS - capexPPE - principalPaymentsOnPpeAndIntangibles == freeCashFlow`（英伟达官方 FCF 恒等式！）
   - `freeCashFlow - shareBasedCompensation == sbcAdjustedFcf`
   - 利用 `calculationBaselines.FY2023` 与 FY2024–FY2026 资产负债表重算三年 `dioDays`、`dsoDays`、`dpoDays`、`cashConversionCycleDays` 与 `roePct` 并验证勾稽！
   - `revenueMix` 五项之和严格等于 FY2026 `revenueTotal`
5. **6 项 `forensicChecks` 独立重算**：用 `metrics` 底层原数逐年重算 `valuesByYear`、`latestValue` 并验证 `status` 严格匹配 `thresholds` 与 `direction`。
6. **FCFF DCF 独立复算**：用与 `dcf.js` 100% 一致的年末折现公式复算 `enterpriseValue`、`netCash`、`equityValue`、`perShareUsd`，并校验与 `rationale` 文案数字一致。
7. **`managementCredibility` 评分重算**：验证 `overallScorePct` 严格等于所有非 `ongoing`/`pending` 到期条目的状态分均值。

---

## 六、交付前自检与汇报格式

完成后请输出一份简明中文交付摘要，列出：
1. 三份文件的路径与大小；
2. 关键核心数字表（FY2024–FY2026 的 `Revenue`、`Data Center Revenue & Share`、`GAAP Gross Margin`、`Inventory & Purchase Obligation Provisions`、`GAAP EBIT & Margin`、`GAAP vs Non-GAAP Net Income`、`SBC`、`Official FCF & SBC-Adjusted FCF`、`Share Buybacks`、`Net Cash`、`Supply & Purchase Obligations`、`Multi-Year Cloud Service Agreements`、`Non-Marketable Equity Securities`）；
3. `Marketable Securities` 内部是否含上市权益证券之附注核查结论，以及 `Net Cash` 与战略投资隔离说明；
4. 6 项排雷红绿灯结果汇总；
5. FCFF 基准估值（EV、净现金、股权价值、每股美元值）及与参考股价对比；
6. `python cool01/research/scripts/validate_nvda.py` 的完整运行结果（确认全量 PASS）。
