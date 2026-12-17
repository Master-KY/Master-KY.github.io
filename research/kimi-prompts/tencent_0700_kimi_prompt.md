# Kimi Allegro 作战指令：腾讯控股 Tencent Holdings (`0700.HK`) 深度生态拆解与 IFRS CPA 审计数据包

> **下发人**：Antigravity（总架构师 / 投研总监）
> **执行人**：Kimi Allegro（请务必在**全新独立聊天窗口**中执行本任务，严禁与其他公司混在同一上下文）
> **项目归属**：`Cool Stuff / cool01` 系列 01《看懂一家公司》v2.0 — 第 6 家跨行业旗舰标的（**互联网超级平台 · 微信生态变现 × AI 算力资本开支周期 × Non-IFRS/SBC 审计 × 联营投资 SOTP 拆解 × 千亿回购注销**）
> **核心铁律**：CPA 级严谨、100% 官方一手披露可溯源（精确到年报印刷页码）、零估算编造、100% 中英双语对称、绝不触碰任何共享前端代码。

---

## 一、任务目标与交付清单（仅产 3 个独立文件）

请精读 **腾讯控股有限公司（Tencent Holdings Limited, `0700.HK`）** 的官方年报与业绩公告，覆盖 **FY2023、FY2024、FY2025** 连续三个经审计完整财年，独立交付以下 **3 个文件**：

1. **深度研究与 CPA 审计底稿**：`cool01/research/raw-notes/tencent_ecosystem_and_audit_report.md`
2. **双语标准化公司数据包**：`cool01/data/companies/0700.HK.json`（严格遵循 Schema `v2.0`）
3. **零外部依赖 Python 勾稽校验脚本**：`cool01/research/scripts/validate_tencent.py`（仅用 Python 标准库 `json` / `math` / `re` / `unittest` / `pathlib`）

> ⚠️ **严格物理隔离禁令**：你**绝对不要修改** `cool01/data/companies.json`、`cool01/assets/js/engines/dcf.js`、`cool01/assets/js/ui/workbench.js`、`cool01/assets/js/ui/i18n.js`、`cool01/assets/js/ui/market-pulse.js`、`cool01/index.html`、`cool01/assets/js/ui/theme-scroll.js` 或任何其他已有文件。前端整合、跨行业回归与全站上线将由 Antigravity 在完成 CPA 终审后统一执行。

---

## 二、官方信息源优先级（Tier-1 铁律）

所有财务、业务分部、投资组合、资本开支、回购与管理层承诺数据，**必须**取自以下官方一手文件，并在每项 `source` / `fieldSources` 中精确标注 **文件名 + 官方印刷页码（Printed Page Number，非 PDF 浏览器页码）**：

1. **T1 主源**：
   - `Tencent Holdings Limited Annual Report 2025`（FY2025 年报：主取 FY2024–FY2025 合并财务报表、IFRS → Non-IFRS 调节表、分部收入与毛利、附注费用性质拆分 [R&D / SBC / D&A]、借款与应付票据、递延收入、联营/合营与 FVPL/FVOCI 投资组合、上市投资公允价值、自由现金流调节表及股本/回购明细）。
   - `Tencent Holdings Limited Annual Report 2024`（补齐 FY2023 资产负债表、现金流量表、分部重述比较数、资本开支与联营投资明细，以及 FY2024/FY2025 管理层承诺原文）。
   - `Tencent Holdings Limited Annual Report 2023`（提取 FY2022 期末基数以供 FY2023 平均权益/周转率复算，以及 2023–2024 年管理层承诺原文）。
   - `Tencent FY2025 Annual Results Announcement` / `FY2024 Annual Results Announcement` / `2026 Quarterly Results Announcements (1Q–3Q2026)`（**2026 年季报仅用于核验管理层承诺的兑现进度与未到期 `ongoing` 承诺，绝不混入 FY2023–FY2025 历史年度财务数组！**）。
2. **市场快照与汇率源**：
   - `referenceSharePriceHkd`：`0700.HK` 最近一个交易日港元收盘价（如 Yahoo Finance / HKEX 官方报价，须写明精确日期与网址）。
   - `fxRateRmbToHkd`：RMB 兑 HKD 权威即期汇率（须标注精确日期与权威来源，如 Open FX / HKMA 折算汇率，并确保与 `meta.latestMarketSnapshot.source` 完全一致）。

---

## 三、互联网平台 CPA 审计 8 大必防雷区（逐条核验，绝不踩坑）

腾讯控股是港股 TMT / 投行 / 买方研究面试中**会计陷阱最密集**的经典标的。提取与勾稽数据时，必须严格遵守以下 8 条铁律：

1. **严格分列三套“经营利润”口径，核心估值绝不混入投资噪音，也绝不把 SBC 当免费午餐**：
   - **陷阱 A**：腾讯 IFRS 利润表上的 `Operating profit` 包含了波动剧烈的 `Other gains/(losses), net`（投资公允价值变动、处置损益、减值、补贴，动辄百亿级波动）以及 `Interest income`（银行存款与理财利息，若在 DCF 里计入 EBIT 又在 Equity Bridge 加上净现金，会造成**双重计算 Double Counting**）。
   - **陷阱 B**：腾讯管理层力推的 `Non-IFRS Operating Profit` 剔除了投资损益，但同时加回了 **SBC（股份支付薪酬，每年约 RMB 200–250 亿）**——从 CPA 与股东真实经济视角，SBC 是实打实的股权稀释成本，绝不可在估值里视而不见。
   - **硬性统一口径**：
     - `incomeStatement` 须同时完整保留官方原数：`operatingProfitIFRS`、`otherGainsLossesNet`、`interestIncome`、`operatingProfitNonIFRS`、`shareBasedCompensation`；
     - 而驱动工作台 FCFF DCF 模型的 **`operatingProfitEBIT` 与 `operatingMarginPct` 严格定义为“核心经营利润 Core EBIT” = `grossProfit - sellingAndMarketingExp - generalAndAdminExp`**（既彻底剔除了非经营性 `Other gains/(losses), net` 与 `Interest income`，又**诚实扣除 SBC 与研发费用**！）。必须在 `fieldSources`、`calculationBaselines` 及研究底稿中完整列示三口径调节桥！
2. **严防研发费用（R&D）重复扣除**：
   - 腾讯合并利润表**将研发开支（R&D expenses）计入 `General and administrative expenses`（一般及行政开支）内部**，不在利润表正面单列一行。
   - 请从年报“按性质分类的费用”附注或 MD&A 中提取 `rdExpDisclosed` 供展示与研发强度分析，并在 `customFieldLabels` 与 `fieldSources` 中明确注明**“已含于一般及行政开支内，不可重复扣除”**！
3. **严分“纯粹企业净现金（Net Cash）”与“庞大权益投资组合”——严禁把联营/FVPL/FVOCI 股权混进现金桥！**：
   - 本站只读引擎 `market-pulse.js` 与 `workbench.js` 计算企业净现金桥的固定公式为：
     `netCashRmbMillion = cashAndEquivalents + termDepositsAndShortTermInvestments - bankBorrowingsTotal - leaseLiabilitiesTotal_IFRS16`
   - 必须严格对齐以下资产负债表映射（全部为长度为 3 的有限数字数组，严禁 `null`/`NaN`）：
     - `cashAndEquivalents`：官方资产负债表 `Cash and cash equivalents`（不含受限现金 `Restricted cash`）。
     - `termDepositsAndShortTermInvestments`：官方资产负债表 **流动 + 非流动定期存款（Term deposits）** 加上腾讯官方 `Net Cash` 定义中计入的**高流动性资金管理资产（如官方 Net Cash 调节表包含的理财/Treasury investments；若官方 Net Cash 仅用现金+定期存款+特定理财，须严格与官方 Net Cash 调节表逐项勾稽并注明；严禁把联营公司、合营公司、FVPL/FVOCI 长期股权投资混入此字段！**）。
     - `bankBorrowingsTotal`：**全部有息债务 = `Borrowings`（流动+非流动）+ `Notes payable`（流动+非流动应付票据）**！腾讯发行了大量美元优先票据（Notes payable），**绝不能漏算应付票据**！
     - `leaseLiabilitiesTotal_IFRS16`：**流动 + 非流动 `Lease liabilities` 合计**。
   - 腾讯庞大的 **投资组合**（`investmentsInAssociates`、`investmentsInJointVentures`、`fvtplFinancialAssets`、`fvtociFinancialAssets`，以及官方披露的 **上市投资公允价值 Listed investments fair value** 与 **非上市投资账面价值 Unlisted investments carrying value**）单独列示于 `balanceSheet` 与专属模块 **`investmentPortfolioDetails`**，并在估值中以 **SOTP 投资组合附加值备忘** 呈现，绝不污染主营业务 DCF！
4. **严查腾讯官方 FCF 定义 vs. AI 资本开支飙升（Operating CapEx vs. Cash CapEx Paid）**：
   - 腾讯官方对自由现金流（FCF）的定义为：
     `Official FCF = Operating Cash Flow − CapEx Paid（现金流量表支付的资本开支） − Media Content Payments（媒体内容付款） − Lease Liability Payments（租赁负债付款）`
   - 必须同时提取并严格区分 **Operating CapEx（权责发生制资本开支，尤其聚焦 FY2024–FY2025 AI GPU 算力资本开支暴涨！）** 与 **Cash CapEx Paid（实际支付的资本开支现金，含应计与付款时间差）**，逐项复算腾讯官方 FCF 并在 Python 中校验勾稽！
5. **严查收入分部改名与重述一致性（营销服务 Marketing Services & 递延收入）**：
   - 腾讯已将原“网络广告 Online Advertising”更名为 **“营销服务 Marketing Services”**，且对视频号/微信小店相关技术服务费等进行过分部口径统一。
   - 请务必按 **FY2025 年报最新重述口径**对齐 FY2023–FY2025 四大分部收入（`revenueVAS` 增值服务 [并拆出 `revenueDomesticGames` 本土游戏、`revenueInternationalGames` 国际游戏、`revenueSocialNetworks` 社交网络]、`revenueMarketingServices` 营销服务、`revenueFinTechAndBusinessServices` 金融科技及企业服务、`revenueOthers` 其他），验证四大分部之和严格等于 `revenueTotal`，并提取各分部毛利与毛利率！
   - 同时提取期末流动+非流动 **`deferredRevenue`（递延收入）**，作为检验游戏真实流水蓄水池的关键指标。
6. **完整拆解 IFRS → Non-IFRS 归母净利润调节桥**：
   - 必须严格区分 **IFRS 净利润（含少数股东）**、`attributableProfit`（IFRS 归母净利润）与 `netProfitNonIFRS`（Non-IFRS 归母净利润，并在标签与出处标明“归母口径”）。
   - 在 `nonIfrsReconciliation` 明细模块中完整列出 FY2023–FY2025 全部官方调节项（SBC、投资公司相关净损益、无形资产摊销、减值拨备、联营/合营公司 Non-IFRS 调整、所得税影响等），并用 Python 验证逐年加总严格勾稽！
7. **严分“期末净流通股数”与“加权平均摊薄股数” + 验证千亿回购注销真实净缩股**：
   - 由于腾讯 FY2024–FY2025 执行千亿港元级股份回购并注销（且对冲大股东 Prosus 减持），期末股数显著低于全年加权平均股数。
   - `meta.latestMarketSnapshot.dilutedSharesMillion` 请统一采用 **FY2025 期末已发行股数扣除库存股/股份激励计划受托人持股后的净流通股数（Period-end net shares outstanding）**（参照 `0005.HK` 与 `1299.HK` 范式，确保每股内在价值真实反映最新回购注销后的股本分母！），而 `operationalKPIs.dilutedSharesMillion` 保留利润表附注的 **加权平均摊薄股数**（用于复算摊薄 EPS），在 `source` 中清晰说明两者区别与具体页码。
   - 同时提取 FY2023–FY2025 **现金回购金额（RMB mn，并注明对应的 HKD 亿港元回购公告总额）与回购注销股数**，对比同期 SBC 归属稀释，核算真实净缩股率！
8. **严格遵守统一报表单位与 `market-pulse.js` 零报错契约**：
   - 腾讯合并财务报表原表单位直接为 **RMB Million（百万元人民币）**，无需千元换算，直接保持官方精确百万口径（严禁混入亿元或港元金额到 RMB 财务数组中；若附注出现港元回购金额须明确标注或按现金流量表人民币实付额入账）。

---

## 四、`0700.HK.json` 精确 Schema 规范（v2.0 · 适配新版 v3.0 展馆与麦肯锡速览工作台）

请严格按以下顶层结构输出 `cool01/data/companies/0700.HK.json`：
- **双语键规范（适配全站 `简 | 繁 | ENG` 三语切换）**：JSON 中所有面向用户的文本**只写 `{ "zh": "...", "en": "..." }` 两键对称结构（严禁自行新增 `"tc"` 键！）**——全站前端会通过港式财经术语转换引擎 `zh-hk-converter.js` 自动把 `"zh"` 转为地道港繁。请确保 `"zh"` 全程使用规范简体中文财经术语，不混夹零散繁体字，无任何漏翻、AI 提示词痕迹或 URL 追踪参数（如 `utm_`）。
- **⚠️ 麦肯锡「高管速览」首句与数字胶囊写作规范（极其重要！）**：
  新版工作台的 `02 商业驱动`（`behavioralMoat[].psychologyLogic`、`financialImpact`）与 `04 CPA 排雷`（`forensicChecks[].cpaCommentary`）会自动做两件事：
  1. **提取第一句作大字号结论标题**：中文按第一个句号 `。` 切分，英文按第 32 字符后的第一个 `. ` 切分，其余内容收进可展开抽屉。因此每一条的**第一句必须是一句凝练、自洽的高管核心结论**（中文建议 `22–45` 字，英文 `15–28` 词，**首句内勿夹杂易误切分的缩写如 `U.S.`、`e.g.`、`vs.` 等**），第二句起再写深度会计推导、风险边界与数据明细。
  2. **自动抓取数字胶囊（Metric Pills）**：前端正则会自动抓取如 `48.1% 升至 52.9%`、`from 48.1% to 52.9%`、`RMB 155.3B`、`1.08x`、`11.6%` 等关键变动与数字展示为高亮胶囊，请在 `financialImpact` 与 `cpaCommentary` 中优先使用这类清晰紧凑的变动表达！

### 1. `meta`
- `schemaVersion`: `"2.0"`
- `ticker`: `"0700.HK"`
- `name`: `{ "zh": "腾讯控股", "en": "Tencent Holdings" }`
- `sector`: `{ "zh": "互联网平台 · 社交生态与数字内容", "en": "Internet Platform · Social Ecosystem & Digital Content" }`
- `tagline`: 一句话点出微信社交生态护城河 × 结构性毛利率跃升 × AI 算力投入与千亿回购缩股（中英双语）
- `gallerySummary`（供新版首页 v3.0 六幕展馆 `00 巨幕` / `01 FT 卡片` / `02 排雷标本` 直接复用）：
  ```json
  "gallerySummary": {
    "heroMetric": "<如 55.X% 或 RMB 7XXB，<= 8 字符>",
    "heroMetricLabel": { "zh": "<= 10字核心指标名，如 FY25 整体毛利率>", "en": "<= 24 chars label>" },
    "shortHook": { "zh": "<= 28字的一句话钩子，如：微信生态变现 × AI 资本开支与联营投资 SOTP 拆解>", "en": "<= 68 chars hook>" },
    "specimenMetric": { "zh": "<= 12字反直觉标本大字，如：XX% AI 资本开支比>", "en": "<= 24 chars specimen headline>" },
    "specimenSub": { "zh": "<= 22字标本副标题，含红绿灯数与核心看点>", "en": "<= 52 chars specimen subtitle>" }
  }
  ```
- `moatSection`: `{ "nav", "title", "note" }`（解释为什么看腾讯绝不能只看 IFRS 净利润或盲信 Non-IFRS，必须把“核心经营利润 Core EBIT”、“AI 资本开支后的真实 FCF”与“庞大权益投资组合 SOTP”彻底剥离审计）
- `accountingStandard`: `"IFRS"`
- `reportingCurrency`: `"RMB"`
- `tradingCurrency`: `"HKD"`
- `fxRateRmbToHkd`: `<权威 RMB 兑 HKD 汇率，保留 4–6 位小数>`
- `unit`: `"RMB_Million"`
- `unitLabel`: `{ "zh": "百万元人民币", "en": "RMB Million" }`
- `fiscalYears`: `["FY2023", "FY2024", "FY2025"]`
- `overviewKpis`: 严格 4 张核心卡片（例如：`FY2025 营业总收入`、`整体毛利率`、`核心经营利润率 (Core EBIT)`、`FY2025 官方自由现金流 (FCF)` 或 `年度现金回购`）；**每张卡的 `displayValue` 必须严格控制在 `<= 12` 字符**（如 `"RMB 730B"`、`"55.4%"`、`"32.8%"`、`"RMB 165B"`），确保前端大号粗体清晰美观！
- `latestMarketSnapshot`: `{ "dilutedSharesMillion": <FY2025 期末净流通股数，百万股>, "referenceSharePriceHkd": <0700.HK 最新港元收盘价>, "source": { "zh": "...", "en": "..." } }`
- `auditTrail`:
  ```json
  {
    "reportPath": "../research/raw-notes/tencent_ecosystem_and_audit_report.md",
    "jsonPath": "../data/companies/0700.HK.json",
    "validatorPath": "../research/scripts/validate_tencent.py"
  }
  ```

### 2. `historicalFinancials`
每个数值数组严格长度为 3（对应 `FY2023`, `FY2024`, `FY2025`），单位统一为 `RMB_Million`（百分比字段为百分数如 `52.9`，用户数为百万 `Million`，每股指标为 `RMB` 或 `HKD` 并在标签标明）：
- `incomeStatement`（须按官方年报精确核对）：
  `revenueTotal`, `revenueVAS`, `revenueDomesticGames`, `revenueInternationalGames`, `revenueSocialNetworks`, `revenueMarketingServices`, `revenueFinTechAndBusinessServices`, `revenueOthers`, `costOfSales`, `grossProfit`, `grossMarginPct`, `grossMarginVASPct`, `grossMarginMarketingPct`, `grossMarginFinTechPct`, `sellingAndMarketingExp`, `generalAndAdminExp`, `rdExpDisclosed`, `operatingProfitEBIT`（**核心 Core EBIT = GP − S&M − G&A**）, `operatingMarginPct`（**Core EBIT / Revenue × 100**）, `interestIncome`, `otherGainsLossesNet`, `operatingProfitIFRS`, `operatingProfitNonIFRS`, `shareOfProfitLossAssociatesJVs`, `financeCosts`, `profitBeforeTax`, `incomeTaxExpense`, `netProfitIFRS`, `attributableProfit`, `netProfitNonIFRS`（Non-IFRS 归母净利润）, `shareBasedCompensation`, `depreciationAndAmortization`
- `balanceSheet`：
  `cashAndEquivalents`, `termDepositsTotal`（流动+非流动定期存款）, `otherLiquidTreasuryAssets`（若官方 Net Cash 包含其他高流动性资金管理资产，否则填 `0.0` 并注明）, `termDepositsAndShortTermInvestments`（`= termDepositsTotal + otherLiquidTreasuryAssets`，严格对齐纯企业净现金口径，**不含股权投资**！）, `tradeReceivables`, `deferredRevenue`（流动+非流动递延收入合计）, `investmentsInAssociates`, `investmentsInJointVentures`, `fvtplFinancialAssets`, `fvtociFinancialAssets`, `equityInvestmentPortfolioCarryingTotal`（上述四类权益/金融投资账面合计）, `listedInvestmentsFairValue`（官方披露上市投资公允价值）, `totalAssets`, `borrowingsTotal`（流动+非流动银行及其他借款）, `notesPayableTotal`（流动+非流动应付票据）, `bankBorrowingsTotal`（`= borrowingsTotal + notesPayableTotal`）, `leaseLiabilitiesTotal_IFRS16`（流动+非流动租赁负债）, `totalLiabilities`, `attributableEquity`（归母股东权益）, `totalEquity`
- `cashFlow`：
  `operatingCashFlow_IFRS`, `operatingCapex`（权责发生制资本开支）, `capexPaidCash`（现金流量表支付的资本开支，用于官方 FCF 勾稽）, `mediaContentPayments`, `leasePaymentsPaid_IFRS16`, `freeCashFlow`（腾讯官方 FCF = `OCF − capexPaidCash − mediaContentPayments − leasePaymentsPaid_IFRS16`）, `dividendsPaid`, `shareBuybacks`（现金流量表实际支付回购股份现金，RMB mn）
- `operationalKPIs`：
  `weixinMauMillion`（微信及 WeChat 合并月活，百万）, `qqMobileMauMillion`（QQ 移动终端月活，百万）, `feeBasedVasSubscriptionsMillion`（收费增值服务注册账户数，百万）, `capexToRevenuePct`（Operating CapEx / Revenue）, `sbcToAttributableProfitPct`（SBC / IFRS 归母净利润）, `netCashOfficialRmbMillion`（腾讯官方披露的 Net Cash / (Net Debt) 原数）, `periodEndNetSharesMillion`（期末净流通股数，百万股）, `dilutedSharesMillion`（利润表加权平均摊薄股数，百万股）, `epsDilutedIfrsRmb`, `epsDilutedNonIfrsRmb`, `dpsHkd`（宣派每股股息，港元）, `roePct`（平均归母权益回报率）
- `revenueMix` 与 `revenueMixTitle`：采用 **FY2025 四大官方分部收入**（`增值服务 VAS`、`营销服务 Marketing Services`、`金融科技及企业服务 FinTech & Business Services`、`其他 Others`），确保四项之和严格等于 FY2025 `revenueTotal`！
- `tabLabels`：定制 4 个互联网平台专属财报 Tab 标题（如：`利润表与 Core EBIT 调节`、`资产负债、净现金与投资组合`、`现金流、AI 资本开支与回购`、`微信生态与每股核心 KPI`）。
- `customFieldLabels`：**⚠️ 极其重要！** 为三表、KPI 以及 `forensicChecks[].metrics` 中的**每一个键名**提供完整 `{ "zh": "...", "en": "..." }` 双语标签，确保前端绝不裸露英文变量名！
- `statementOrder`：明确指定 4 个 Tab 的展示顺序。

### 3. `investmentPortfolioDetails` 与 `nonIfrsReconciliation`（腾讯专属底层审计明细）
存放供 CPA 复算与 Python 脚本交叉验证的原数数组（均为 FY2023–FY2025 三年序列，并在 `fieldSources` 逐项注页码）：
- **`investmentPortfolioDetails`**：
  - `associatesListedCarrying`, `associatesUnlistedCarrying`, `jointVenturesCarrying`, `fvtplCurrentAndNoncurrent`, `fvtociCarrying`, `listedInvestmentsFairValue`（官方披露上市投资公允价值总额）, `unlistedInvestmentsCarryingValue`（官方披露非上市投资账面价值总额）, `netCashReconciliationNote`（逐项解释官方 `Net Cash` 与工作台 `netCashRmbMillion` [扣除 IFRS 16 租赁负债后] 之间的精确勾稽桥）。
- **`nonIfrsReconciliation`**：
  - `ifrsAttributableProfit`, `adjShareBasedCompensation`, `adjNetGainsLossesFromInvesteeCompanies`, `adjAmortizationOfIntangibleAssets`, `adjImpairmentProvisionsAndOthers`, `adjIncomeTaxEffects`, `nonIfrsAttributableProfit`（用 Python 验证官方逐年调节恒等式！）。

### 4. `forensicChecks`（严格 6 项互联网平台专属 CPA 排雷）
每项必须包含：`id`, `name`, `formula`, `direction` (`"higher"` | `"lower"`), `unit` (`"pct"` | `"x"`), `valuesByYear`（3 个数）, `latestValue`, `thresholds: { "green": ..., "yellow": ... }`, `status`（严格按 `latestValue` 与 `thresholds` 客观计算，绝不主观改灯！）, `metrics`（底层原数数组）, `calculation`（代入 FY2025 原数的完整中英算式）, `cpaCommentary`（首句核心结论 + 深度 CPA 审计洞察，直指风险点、局限与压力测试焦点）, `source`（精确印刷页码）。

必须覆盖以下 **6 大维度的互联网平台排雷**（可根据官方实际数字微调合理阈值，但逻辑必须严苛、客观、不护短）：
1. **`tech_cash_conversion_fcf`（官方自由现金流对 Non-IFRS 盈利的现金含金量）**：`Official FCF / Non-IFRS Attributable Net Profit`（`higher`, `x`，建议：绿 ≥ 0.85x，黄 ≥ 0.65x）。检验腾讯在 AI 资本开支急剧抬升的周期中，账面 Non-IFRS 盈利究竟有多少转化为扣除资本开支、媒体内容与租赁后的真实自由现金流。
2. **`tech_non_ifrs_quality_gap`（Non-IFRS 盈利美颜偏离度与 SBC 真实成本）**：`|Non-IFRS Attributable Net Profit - IFRS Attributable Net Profit| / IFRS Attributable Net Profit * 100`（`lower`, `pct`，建议：绿 ≤ 15%，黄 ≤ 30%）。在 `metrics` 中同时展示 `shareBasedCompensation`、`sbcToAttributableProfitPct` 与投资公允价值/减值项，拆穿 Non-IFRS 调整究竟是“剔除投资噪音”还是“掩盖持续的 SBC 薪酬成本”。
3. **`tech_ai_capex_intensity`（AI 算力资本开支密度与未来折旧压制预警）**：`Operating CapEx / Total Revenue * 100`（`lower`, `pct`，建议：绿 ≤ 10.0%，黄 ≤ 16.0%）。量化腾讯从轻资产互联网平台（FY2023 ~3–4%）跃升至 AI 大模型/GPU 算力重投入周期的资本强度变化，警示未来 3–5 年折旧攀升对毛利率与 EBIT 率的滞后侵蚀风险！
4. **`tech_sbc_buyback_offset`（回购注销对 SBC 稀释的真实覆盖：SBC / 现金回购支出）**：`Share-Based Compensation / Cash Share Buybacks * 100`（`lower`, `pct`，建议：绿 ≤ 35%，黄 ≤ 60%）。对比美股常见“回购只够抵消员工期权增发”的幻觉，实证检验腾讯千亿港元级回购注销是否真正覆盖 SBC 成本并实现总股本净收缩（同时点评 Prosus 减持压制）。
5. **`tech_deferred_revenue_buffer`（游戏与增值服务递延收入蓄水池覆盖度）**：`Total Deferred Revenue / VAS Revenue * 100`（`higher`, `pct`，建议：绿 ≥ 30%，黄 ≥ 22%）。检验“先收玩家现金、按生命周期递延确认收入”的商业质量，判断常青游戏流水是在增厚未来收入安全垫，还是在透支存量递延余额。
6. **`tech_investment_balance_sheet_exposure`（非核心权益投资组合占总资产比重与减值敞口）**：`Equity Investment Portfolio Carrying Value / Total Assets * 100`（`lower`, `pct`，建议：绿 ≤ 35%，黄 ≤ 50%）。直面腾讯“主业科技巨头 + 巨型股权投资控股公司”的双重身份，审视联营/合营/FVPL/FVOCI 投资组合是否仍构成较大的公允价值波动与减值尾部风险。

### 5. `behavioralMoat`（3 张高密度商业驱动卡片）
每张含 `id`, `title`, `psychologyLogic`, `financialImpact`, `source`（中英双语，严格遵守首句高管结论 + 紧凑数字胶囊规范）：
1. **微信 13.8 亿+ 社交关系链 × 高毛利内生变现飞轮（视频号、小游戏、搜一搜与微信小店）**：为何拥有社交关系图谱的超级入口无需像纯内容平台那样高价买量，以及高毛利广告/技术服务费占比提升如何把集团毛利率从 ~48% 一路推升至 53%–55%+。
2. **常青游戏工业化管线 × 递延收入现金流引擎**：本土与海外双轮驱动的“长青游戏”策略如何降低单款爆品赌博风险，以及玩家预付充值形成的巨额递延收入与高现金转换特性。
3. **AI 算力资本开支跃升 × 千亿回购注销 × 万亿级投资组合 SOTP 资本配置**：拆解腾讯如何在加大 AI GPU 投入（资本强度抬升）的同时，仍能凭借强劲经营现金流维持千亿级回购注销与渐进派息，并点明投资组合控股折价与大股东 Prosus 减持的估值边界。

### 6. `dcfAssumptionsBase`（标准 FCFF DCF 引擎 + 独立 SOTP 投资组合备忘）
> **核心估值逻辑（100% 兼容现有 `dcf.js`、`market-pulse.js` 与 `workbench.js`，零改动无缝跑通）**：
> - 主引擎采用 **纯核心业务 FCFF DCF + 纯粹企业净现金（Core Business + Net Cash）**，不把股权投资塞进现金桥，也不剔除 SBC，形成**机构级审慎估值底座**！
> - 同时在 `dcfAssumptionsBase.sotpInvestmentMemo` 与 `rationale` 中，额外给出 **“+ 投资组合 SOTP 附加值（按 30% 控股/税务折价）”** 的完整逐项算式，让投行/买方读者一眼看懂“主业底价”与“含投资 SOTP 全价”！

请按 `dcf.js` 年末折现公式精确验算并输出以下结构：
```json
"dcfAssumptionsBase": {
  "valuationModel": "fcff",
  "projectionYears": 5,
  "revenueCagr5YrBasePct": <例如 8.5–10.0 之间的审慎基准增速>,
  "grossMarginTargetPct": <例如 54.0–57.0>,
  "ebitMarginTargetPct": <基于 Core EBIT (GP - S&M - G&A) 的审慎第 5 年目标率，已诚实扣 SBC 与 AI 折旧>,
  "effectiveTaxRatePct": <基于 FY2023–FY2025 实际有效税率区间，如 18.0–20.0>,
  "capexPctOfRevenue": <审慎反映 AI 算力常态化后的资本开支占比，如 10.0–13.0>,
  "daPctOfRevenue": <反映 AI 资本开支传导后的折旧摊销占比，如 8.0–10.0>,
  "nwcChangePctOfRevenueDelta": <如 -1.0 至 0.0，反映递延收入负营运资金特征但保持保守>,
  "waccBasePct": <例如 9.0–9.5，体现港股/中国资产股权风险溢价>,
  "terminalGrowthPct": 3.0,
  "comparableMultiples": {
    "peers": [
      "Alibaba Group (9988.HK)",
      "Meta Platforms (META.US)",
      "Alphabet Inc. (GOOGL.US)",
      "NetEase (9999.HK)"
    ],
    "targetPERange": [15.0, 20.0],
    "targetEvEbitdaRange": [11.0, 15.0]
  },
  "sotpInvestmentMemo": {
    "listedFairValueRmbMillion": <FY2025 上市投资公允价值>,
    "unlistedCarryingValueRmbMillion": <FY2025 非上市投资账面价值>,
    "grossInvestmentPortfolioRmbMillion": <上述两者之和>,
    "conglomerateDiscountPct": 30.0,
    "netInvestmentAddonRmbMillion": <折价后净附加值>,
    "investmentAddonPerShareHkd": <折算每股港元附加值>,
    "coreDcfPerShareHkd": <与 runDCF() 严格一致的主业+净现金每股港元值>,
    "sotpImpliedPerShareHkd": <coreDcfPerShareHkd + investmentAddonPerShareHkd>
  },
  "rationale": {
    "zh": "解释为何对腾讯采用『核心业务 Core EBIT（扣 SBC、剔投资损益与利息收入）的 FCFF DCF + 纯粹企业净现金』作为保守估值底座，再以 SOTP 备忘单独列示 30% 折价后的上市/非上市投资组合附加值；写清每项参数依据、精确复算出的主业 EV、净现金、主业每股港元值、SOTP 含投资每股港元值及与参考股价对比，声明仅作研究情景测算而非投资建议。",
    "en": "..."
  }
}
```

### 7. `managementCredibility`（管理层言行核验，10–14 条）
覆盖 **2023–2026** 年腾讯管理层（马化腾 Pony Ma / 刘炽平 Martin Lau / 董事会）作出的核心可验证定量或明确里程碑承诺：
- **FY2024 股份回购规模“至少翻倍至超 HK$1,000 亿”承诺**（2024-03 公布 → FY2024 实际回购额核验）
- **FY2025 股份回购规模“至少 HK$800 亿”及年度派息提升承诺**（2025-03 公布 → FY2025 实际兑现核验）
- **2026 年最新股东回报（回购/派息）或 AI 资本开支指引**（尚未届满年度严格标记 `"status": "ongoing"`，自动剔除出 `overallScorePct` 分母！）
- **毛利增速持续快于收入增速（高质量增长战略）**（FY2023 / FY2024 / FY2025 逐年核验）
- **视频号广告、小游戏平台与海外游戏扩张目标**
- **AI 资本开支占比（如占收入低双位数百分比）与混元/元宝/微信 AI 生态落地承诺**
- **降本增效与非核心业务退出/减亏承诺**
- 评分规则与全站一致：`exceeded` / `met` = 100，`partial` = 50，`missed` / `delayed` = 0；未到期目标一律标记 `"status": "ongoing"`，自动剔除出 `overallScorePct` 分母！

### 8. `fieldSources`、`calculationBaselines`、`citations`、`evidenceSources`
- 结构完全对齐 `cool01/data/companies/6862.HK.json` 与 `1299.HK.json`：每一个财务数组科目都在 `fieldSources` 中按年度写明印刷页码与口径说明；`calculationBaselines` 记录 FY2022 期末基数（供 FY2023 平均权益 ROE 复算）与官方 Net Cash / Core EBIT 调节说明；`evidenceSources` 列出全部官方 PDF/公告 URL 与覆盖范围（严禁任何追踪参数）。

---

## 五、`validate_tencent.py` 自动化体检脚本硬性要求

请使用纯 Python 标准库编写 `cool01/research/scripts/validate_tencent.py`，至少包含以下断言并确保 **100% PASS**：
1. JSON Schema 完整性、所有双语字段 `{zh, en}` 非空且无 `"tc"` 键、无漏翻、无占位词（`TBD`/`TODO`/`FIXME`）、无 URL 追踪参数。
2. `market-pulse.js` 兼容契约检验（`cashAndEquivalents`、`termDepositsAndShortTermInvestments`、`bankBorrowingsTotal`、`leaseLiabilitiesTotal_IFRS16`、`revenueTotal`、`operatingMarginPct` 均为有限数，无 `null`/`NaN`）。
3. `customFieldLabels` 100% 覆盖三表、KPI 与 `forensicChecks[].metrics` 所有键名。
4. **互联网平台 CPA 勾稽恒等式断言**：
   - `revenueVAS + revenueMarketingServices + revenueFinTechAndBusinessServices + revenueOthers == revenueTotal`
   - `revenueDomesticGames + revenueInternationalGames + revenueSocialNetworks == revenueVAS`（容差 `±2.0` RMB mn 应对年报四舍五入）
   - `revenueTotal - costOfSales == grossProfit`，且 `grossProfit / revenueTotal * 100 ≈ grossMarginPct`
   - `grossProfit - sellingAndMarketingExp - generalAndAdminExp == operatingProfitEBIT`（Core EBIT 恒等式！）
   - `operatingProfitEBIT / revenueTotal * 100 ≈ operatingMarginPct`
   - `IFRS → Non-IFRS` 归母净利润调节桥逐年精确勾稽
   - `termDepositsTotal + otherLiquidTreasuryAssets == termDepositsAndShortTermInvestments`
   - `borrowingsTotal + notesPayableTotal == bankBorrowingsTotal`
   - `operatingCashFlow_IFRS - capexPaidCash - mediaContentPayments - leasePaymentsPaid_IFRS16 == freeCashFlow`（腾讯官方 FCF 恒等式！）
   - `revenueMix` 四项之和严格等于 FY2025 `revenueTotal`
5. **6 项 `forensicChecks` 独立重算**：用 `metrics` 底层原数逐年重算 `valuesByYear`、`latestValue` 并验证 `status` 严格匹配 `thresholds` 与 `direction`。
6. **FCFF DCF + SOTP 独立复算**：用与 `dcf.js` 100% 一致的年末折现公式复算 `enterpriseValue`、`netCash`、`equityValue`、`perShareHkd`，并校验 `sotpInvestmentMemo` 各项算术恒等式及与 `rationale` 文案数字一致。
7. **`managementCredibility` 评分重算**：验证 `overallScorePct` 严格等于所有非 `ongoing`/`pending` 到期条目的状态分均值。

---

## 六、交付前自检与汇报格式

完成后请输出一份简明中文交付摘要，列出：
1. 三份文件的路径与大小；
2. 关键核心数字表（FY2023–FY2025 的 `Revenue`、`Gross Margin`、`Core EBIT & Margin`、`IFRS vs Non-IFRS Attributable Profit`、`Operating CapEx`、`Official FCF`、`Share Buybacks`、`Net Cash`、`Listed Investments Fair Value`）；
3. `Core EBIT` vs `IFRS Operating Profit` vs `Non-IFRS Operating Profit` 三口径差异及 `Net Cash` 勾稽说明；
4. 6 项排雷红绿灯结果汇总；
5. FCFF 主业+净现金基准每股港元估值、SOTP 含投资组合（30% 折价）每股港元估值，以及与参考股价对比；
6. `python cool01/research/scripts/validate_tencent.py` 的完整运行结果（确认全量 PASS）。
