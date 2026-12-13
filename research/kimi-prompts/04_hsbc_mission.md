# Kimi 3.1 Pro 作战指令 #04：汇丰控股 HSBC Holdings plc (`0005.HK`) 银行业跨行业研究数据包与 CPA 审计底稿

> **工作区与项目目录**：`g:\我的雲端硬碟\Cool Stuff\cool01`
> **你的角色**：港美股银行业投研分析官（FIG）+ CPA 银行财务审计专家 + JSON/Python 数据工程师。
> **任务核心目标**：为系列 01《看懂一家公司》交付第 3 家公司、也是**首家商业银行标的**——**汇丰控股（HSBC Holdings plc，`0005.HK`）** 的全套双语审计底稿、标准化银行数据包 `0005.HK.json` 与独立 Python 勾稽校验脚本，直接实战检验我们刚升级的 **v2.0 跨行业工作台（银行业 Residual Income 超额收益模型 + P/TBV 估值走廊 + JSON 动态排雷引擎）**！

---

## 一、绝对物理隔离红线（严禁触碰！）

本次任务 **只允许创建/写入以下 4 个 HSBC 专属文件**，**绝对不要修改**任何现有 UI、引擎、索引、CSS、行情脚本或部署配置（由 Antigravity 总架构师终审后统一接入上线）：
1. `cool01/research/raw-notes/hsbc_banking_and_audit_report.md`（深度中文+英文摘要银行业研究与 CPA 排雷审计底稿）
2. `cool01/data/companies/0005.HK.json`（标准化 100% 双语银行数据包，必须可直接通过校验脚本与工作台 v2.0 引擎）
3. `cool01/research/scripts/build_hsbc.py`（可选：如用脚本构建 `0005.HK.json`，保证口径透明可复现）
4. `cool01/research/scripts/validate_hsbc.py`（独立零外部依赖 Python 标准库校验脚本，**只从最终 `0005.HK.json` 的报表原数独立复算**，不导入 `build_hsbc` 中间结果）

**严禁修改**：`index.html`、`workbench/*`、`tools/*`、`assets/js/*`、`assets/css/*`、`data/companies.json`、`data/market-pulse.json`、`scripts/fetch_market_pulse.py`、`.github/workflows/*`、`data/companies/9992.HK.json`、`data/companies/AAPL.US.json`。

---

## 二、研究范围、会计准则与可溯源铁律

1. **研究财年**：以汇丰控股已发布的**最新 3 个完整经审计财年**为准（优先 **FY2023、FY2024、FY2025**；以 HSBC Holdings plc Annual Report and Accounts / SEC Form 20-F / HKEX 0005 官方披露为准；若某年平均余额如平均贷款、平均有形权益需用期初数，同时提取 FY2022 期末余额写入 `calculationBaselines` 并标注出处）。
2. **记账与交易币种（跨币种真实测试！）**：
   - **会计准则**：`IFRS`（IFRS Accounting Standards）
   - **报表币种**：`USD`，单位：`USD_Million`（**百万美元**，与汇丰官方年报完全一致！）
   - **港股交易币种**：`HKD`（港交所 `0005.HK`）
   - **关键换算乘数**：`meta.fxRateRmbToHkd` 必须填 **USD 兑 HKD 汇率**（例如 `7.78`，符合香港联系汇率制度 `7.75–7.85` 区间，并在 `source` 中清晰说明：该兼容键用于将报表币种 USD 折算为港股交易币种 HKD！）。
   - **市场参考股价**：`meta.latestMarketSnapshot.referenceSharePriceHkd` 必须为最新真实可查的 **`0005.HK` 港元收盘价**（注明真实日期与来源，仅作估值参照，不混入历史财务序列）。
3. **严格口径与页码溯源**：
   - 所有数字必须来自 HSBC Holdings plc 官方 Annual Report and Accounts / Form 20-F / 官方业绩公告，标注具体章节、报表名称与**印刷页码**（严禁编造数字或使用来源不明的二手估算）。
   - 严禁出现任何追踪参数或 AI 提示词泄露字样（如 `originReferrer`、`项目任务书`、`根据提示词` 等）。
   - **100% 双语对称**：JSON 中所有人类可读文字（包括公司信息、商业驱动、自定义科目标签、排雷算式、CPA 点评、管理层承诺、目标/实际、年报页码出处）必须严格采用 `{ "zh": "...", "en": "..." }` 非空双语对象。

---

## 三、核心研究命题（写入 `behavioralMoat` 与深度底稿）

围绕核心问题：**“一家横跨全球、曾被诟病笨重的百年银行，如何靠香港低成本存款护城河、剥离低效资产与亚洲财富管理，在利率周期中跑出 14%–16% ROTE 并重塑估值？”**，拆解 3 大商业与财报映射驱动：
1. **香港/英国低成本活期存款（CASA）护城河 × 净息差（NIM）盈利机器**
   - 逻辑：银行真正的护城河往往在负债端而非资产端。汇丰在香港（含恒生）与英国拥有海量黏性极高的低息活期/储蓄存款，极低的贷存比（LDR 约 55%–65%）使其资金成本远低于依赖同业拆借的竞争对手，在加息周期将存款盈余转化为巨额净利息收入（NII / Banking NII）。
   - 财报映射与风险边界：用 3 年 `NII`、`NIM`、客户存款与贷存比数据验证，并结合年报披露的**利率下降 −100 bps 对 NII 的敏感度**揭示降息周期的盈利承压边界。
2. **战略瘦身 × 亚洲财富管理（Wealth & Premier Banking）非息飞轮**
   - 逻辑：果断出售加拿大、法国零售、阿根廷等低回报/高消耗资产，把释放出来的风险加权资产（RWA）和资本集中到高毛利、轻资本的香港与亚洲财富管理、私人银行与保险业务，提升非息手续费占比以对冲降息压力。
   - 财报映射：追踪 3 年非利息净收入 / 手续费净收入、财富管理收入增长与占比变化，以及 RWA 效率提升。
3. **高 ROTE × 巨额分红与持续回购的股东复利引擎**
   - 逻辑：在保持 `14.0%–14.5%` CET1 资本安全垫前提下，将超出资本目标的多余盈利通过 **50% 派息率 + 连续多轮百亿美元级股票回购** 返还股东，直接推升每股有形净资产（TBVPS / TNAV per share）与每股盈利。
   - 财报映射：用 3 年普通股派息总额、回购注销股本变动、`ROTE` 与 `TBVPS` 轨迹验证，并提示回购不能透支 CET1 安全垫。

---

## 四、银行业专属 CPA 六大排雷红绿灯（必须 100% 遵循 JSON 动态规则格式！）

我们的 `forensics.js` 已升级为完全读取 JSON 的 `direction` + `thresholds` 判色，且前端 `workbench.js` 已支持 `pct`、`x`、`pp`、`days`、`bps` 五种单位！请严格使用以下 **6 个银行业排雷项**，每项都必须包含：`id`、`name`（双语）、`formula`、`direction`、`unit`、`valuesByYear`（3 年）、`latestValue`、`thresholds: { green, yellow }`、`status`（必须与 `direction`+`thresholds` 复算完全一致！）、`metrics`（底层逐年原数）、`calculation`（双语：代入最新财年年报原数的完整四则运算！）、`cpaCommentary`（双语：CPA 深度排雷与压力测试方向）、`source`（双语：精确到年报页码与附注）：

| # | 建议 `id` | 排雷指标（大白话 + CPA 视角） | `direction` | `unit` | 建议阈值 (`green` / `yellow`) | 必查 CPA 重点 |
|---|---|---|---|---|---|---|
| 1 | `bank_nim_resilience` | **净息差 (NIM) 韧性与降息敏感度** | `"higher"` | `"pct"` | `green: 1.50, yellow: 1.30` | 追踪 3 年 NIM 走势；结合年报 Interest Rate Sensitivity 附注量化“降息 −100 bps 吃掉多少亿美元 NII”，注意区分 Reported NIM 与 Banking NII 口径。 |
| 2 | `bank_credit_cost_and_ecl` | **信用成本率 (Credit Cost) 与香港/内地 CRE 减值风险** | `"lower"` | `"bps"` | `green: 35, yellow: 50` | 公式：`ECL 信用减值损失 ÷ 平均客户贷款总额 × 10,000`（基点 bps，取正值）。重点审视香港商业地产（HK CRE）与内地房地产敞口在 ECL 中的 Stage 2 / Stage 3 迁徙与拨备计提。 |
| 3 | `bank_stage3_npl_ratio` | **Stage 3 不良贷款率与拨备覆盖缓冲** | `"lower"` | `"pct"` | `green: 2.0, yellow: 3.0` | 公式：`Stage 3 客户贷款总额 ÷ 客户贷款总额 × 100`。`metrics` 同步列示 Stage 3 贷款余额、减值准备与拨备覆盖率，排查不良是否向香港写字楼/中小企蔓延。 |
| 4 | `bank_cet1_capital_buffer` | **核心一级资本充足率 (CET1) 安全垫** | `"higher"` | `"pct"` | `green: 14.0, yellow: 13.0` | 对照汇丰管理层 `14.0%–14.5%` 中期目标区间，核查 `CET1 资本 ÷ 风险加权资产 (RWA)`，检验巨额派息与百亿美元回购是否压薄资本红线。 |
| 5 | `bank_cost_to_income_efficiency` | **成本收入比 (Cost-to-Income Ratio) 效率管控** | `"lower"` | `"pct"` | `green: 50.0, yellow: 58.0` | 公式：`营业支出总额 ÷ 营业总收入 × 100`。拆解通胀、AI/IT 科技开支、遣散/重组成本与出售资产一次性收益对分子分母的扰动。 |
| 6 | `bank_loan_to_deposit_liquidity` | **贷存比 (LDR) 与存款护城河检验** | `"lower"` | `"pct"` | `green: 75.0, yellow: 85.0` | 公式：`客户贷款净额 ÷ 客户存款总额 × 100`。检验存款盈余厚度与流动性覆盖率（LCR）背景。 |

> **CPA 纪律**：不要人为把 6 盏灯全调成绿灯！若最新财年某项指标客观落入黄灯或红灯（例如 Stage 3 不良率因 HK CRE 上升至 `>2.0%`，或成本收入比因重组/一次性项超 `50%`），必须如实标黄/标红并在 `cpaCommentary` 中讲透原因与下行压力测试！

---

## 五、核心 JSON 契约（必须 100% 严格匹配 v2.0 银行引擎与 `market-pulse.js`！）

### 1. `meta` 区块（注意 `moatSection`、`overviewKpis` 与 `fxRateRmbToHkd`）
```json
"meta": {
  "schemaVersion": "2.0",
  "ticker": "0005.HK",
  "name": { "zh": "汇丰控股", "en": "HSBC Holdings plc" },
  "sector": { "zh": "商业银行 · 全球财富与交易银行", "en": "Commercial Banking · Global Wealth & Transaction Bank" },
  "tagline": { "zh": "...", "en": "..." },
  "moatSection": {
    "nav": { "zh": "银行护城河与资本", "en": "Bank Moat & Capital" },
    "title": { "zh": "存款护城河、财富管理与资本配置如何映射至银行账本", "en": "How HSBC's Deposit Moat, Wealth Franchise & Capital Allocation Map Into the Ledger" },
    "note": { "zh": "...", "en": "..." }
  },
  "accountingStandard": "IFRS",
  "reportingCurrency": "USD",
  "tradingCurrency": "HKD",
  "fxRateRmbToHkd": 7.78,
  "unit": "USD_Million",
  "unitLabel": { "zh": "百万美元", "en": "USD Million" },
  "fiscalYears": ["FY2023", "FY2024", "FY2025"],
  "latestMarketSnapshot": {
    "dilutedSharesMillion": <最新财年普通股股数（百万股，与 baseBookValue / TBVPS 口径严格对应！）>,
    "referenceSharePriceHkd": <最新真实 0005.HK 港元收盘价>,
    "source": { "zh": "...", "en": "..." }
  },
  "auditTrail": {
    "reportPath": "../research/raw-notes/hsbc_banking_and_audit_report.md",
    "jsonPath": "../data/companies/0005.HK.json",
    "validatorPath": "../research/scripts/validate_hsbc.py"
  }
}
```

### 2. `historicalFinancials` 区块（银行业科目 + `market-pulse.js` 只读兼容铁律！）
- **`revenueMix`**（用于工作台第 01 节右侧收入结构条）：
  - 2 项：`净利息收入 (NII)` vs `非利息净收入 (手续费、财富管理与交易等)`，数值为最新财年原数，两者之和必须等于 `incomeStatement.revenueTotal[-1]`！
  - 可配 `"revenueMixTitle": { "zh": "银行收入结构：净利息 vs. 非利息", "en": "Banking Revenue Mix: NII vs. Non-Interest" }`。
- **`tabLabels`**（可选双语，定制 4 个报表 Tab 标题）：
  - 例如把 `cashFlow` 标签设为 `{ "zh": "现金流与股东回报", "en": "Cash Flows & Capital Return" }`，把 `operationalKPIs` 设为 `{ "zh": "银行核心与监管指标", "en": "Banking & Regulatory KPIs" }`。
- **`incomeStatement`**（所有数组长度严格等于 `fiscalYears.length`，单位百万美元，费用/减值统一正数列示并在 `citations` 标明符号约定）：
  - 必备核心键：`revenueTotal`（营业总收入 / Reported Revenue）、`netInterestIncome`、`nonInterestIncome`、`feeAndCommissionIncome`、`operatingExpensesTotal`、`preProvisionOperatingProfit`（`revenueTotal - operatingExpensesTotal`）、`creditImpairmentLosses`（ECL 净额，正数表示净计提损失）、`profitBeforeTax`、`operatingMarginPct`（`= profitBeforeTax / revenueTotal * 100`，供只读 `market-pulse.js` 校验通过）、`netProfitIFRS`（税后净利润）、`attributableOrdinaryProfit`（归属普通股股东净利润）、`netInterestMarginPct`、`costToIncomeRatioPct`。
- **`balanceSheet`**（银行业核心资产负债表 + **4 个 `market-pulse.js` 必读兼容键**）：
  - 银行业核心键：`loansAndAdvancesGross`、`loanLossAllowance`、`loansAndAdvancesNet`、`investmentSecuritiesTotal`、`interbankAssets`、`totalAssets`、`customerDeposits`、`totalLiabilities`、`ordinaryShareholdersEquity`、`tangibleCommonEquity`（有形普通股权益 TCE，扣除商誉及无形资产，与年报 TNAV 严格对齐！）、`totalEquity`、`riskWeightedAssets`（RWA）。
  - **【CRITICAL：`market-pulse.js` 零报错兼容四键】**：首页只读 `market-pulse.js` 在调用 `runDCF` 前会先访问以下 4 个数组，**必须全部存在且为有限数字（严禁缺失或 `null`！）**：
    - `cashAndEquivalents`（填入汇丰资产负债表「Cash and balances at central banks」实数）
    - `termDepositsAndShortTermInvestments`（填入汇丰「Financial investments」实数，可与 `investmentSecuritiesTotal` 同值）
    - `bankBorrowingsTotal`（填入汇丰「Debt securities in issue + Subordinated liabilities」合计实数）
    - `leaseLiabilitiesTotal_IFRS16`（填入汇丰年报附注披露的 IFRS 16 租赁负债期末实数；若附注未单独列示某年可取精确披露值并在附注说明）
  - 可用 **`statementOrder.balanceSheet`** 指定工作台表格展示最专业清爽的银行资产负债表科目顺序，并用 **`customFieldLabels`** 为任何汇丰特色科目提供中英对照！
- **`cashFlow`**：
  - `operatingCashFlow_IFRS`、`dividendsPaid`（普通股现金派息）、`shareBuybacks`（普通股回购支出）等（正数绝对值）。
- **`operationalKPIs`**：
  - `netInterestMarginPct`、`nonInterestIncomeSharePct`、`costToIncomeRatioPct`、`nplRatioPct`（Stage 3 不良率）、`provisionCoverageRatioPct`（Stage 3 拨备覆盖率或总拨备/Stage 3 贷款，明确口径！）、`creditCostBps`、`cet1RatioPct`、`loanToDepositRatioPct`、`rotePct`（官方或复算 ROTE）、`roePct`、`tbvps`（每股有形净资产 TNAV per share，美元）、`bvps`（美元）、`dps`（每股普通股派息，美元）、`payoutRatioPct`、`dilutedSharesMillion`。

### 3. `dcfAssumptionsBase` 区块（启用银行业 Residual Income 超额收益估值模式！）
**严禁给银行填 FCFF DCF 参数！必须使用以下银行专属结构**：
```json
"dcfAssumptionsBase": {
  "valuationModel": "residual_income",
  "projectionYears": 5,
  "baseBookValue": <最新财年有形普通股权益 tangibleCommonEquity (USD Million)，与 ROTE 和 TBVPS 严格同口径！>,
  "baseRoePct": <最新财年经审计 ROTE (%)>,
  "roeTargetPct": <研究者中性 5 年目标可持续 ROTE (%)，例如 13.5–14.5>,
  "costOfEquityPct": <研究者中性股权成本 Ke (%)，例如 10.0–11.0>,
  "payoutRatioPct": <普通股分红派息率 (%)，例如 50.0>,
  "terminalGrowthPct": <长期永续增长率 g (%)，例如 2.0–2.5，必须严格小于 costOfEquityPct>,
  "comparableMultiples": {
    "peers": [
      "Standard Chartered (2888.HK)",
      "BOC Hong Kong (2388.HK)",
      "DBS Group (D05.SI)",
      "JPMorgan Chase (JPM)"
    ],
    "targetPBRange": [1.0, 1.5],
    "targetPERange": [8.0, 11.5]
  },
  "rationale": {
    "zh": "完整说明为何商业银行采用剩余收益/超额收益模型（TCE + ROTE 口径）而非 FCFF DCF，说明每一项研究者中性假设的依据，并对比当前 0005.HK 港股市价隐含的 P/TBV 与 P/E。",
    "en": "..."
  }
}
```
> **关键口径核对**：请确保 `(baseBookValue / latestMarketSnapshot.dilutedSharesMillion)` 严格等于最新财年 `tbvps`（每股有形净资产，美元，误差 `<= 0.05` 美元），这样工作台算出的 `Implied P/B` 才是精确无误的 **P/TBV（市净率/有形净资产倍数）**！同时用公式校验一遍基准估值：
> `equityValue = baseBookValue + Σ[(ROE_t - Ke) × BV_{t-1} / (1 + Ke)^t] + [((ROE_target - Ke) × BV_N) / (Ke - g)] / (1 + Ke)^N`
> `perShareHkd = (equityValue / dilutedSharesMillion) * fxRateRmbToHkd`
> 确认算出来的港元每股价值与当前 `0005.HK` 股价处于合理可比的金融量级（不出现数量级差 7.8 倍或差 1,000 倍的单位错误！）。

### 4. `managementCredibility` 区块（管理层言行核验）
- 收录 **至少 8 条** 可溯源的量化承诺（如 Noel Quinn / Georges Elhedery 历年给出的 `Mid-teens RoTE` 目标、`50%` 普通股派息率、具体金额的股票回购计划、CET1 `14.0%–14.5%` 管理区间、年度成本增速上限、Banking NII 指引、战略重组/成本节降目标等）。
- 状态仅允许：`exceeded`、`met`、`partial`、`missed`、`delayed`、`ongoing`、`pending`。
- **`ongoing` / `pending` 不计入 `overallScorePct` 分母**；`met` / `exceeded` = 100，`missed` / `delayed` = 0，`partial` = 50；所有承诺保留 T1 官方公告/年报链接与页码。

---

## 六、`validate_hsbc.py` 独立体检脚本验收标准

你编写的 `cool01/research/scripts/validate_hsbc.py` 必须仅用 Python 标准库，且独立执行并打印全量 PASS 报告：
1. 三表内部恒等式勾稽：`NII + Non-Interest = RevenueTotal`、`RevenueTotal - OperatingExpenses = PPOP`、`LoansGross - LoanLossAllowance = LoansNet`（或附注口径容差校验）、`revenueMix` 之和等于最新财年 `revenueTotal`；
2. 跨表与单位量级校验：`baseBookValue / dilutedSharesMillion ≈ tbvps`、`fxRateRmbToHkd` 在 `[7.70, 7.90]` 区间、`valuationModel == "residual_income"`、基准 Residual Income 复算结果有限且为正、4 个 `market-pulse.js` 资产负债表兼容键全为有限数字；
3. 六项银行业排雷指标全部由报表原数独立复算，核对 `valuesByYear`、`latestValue` 与 `status`；
4. 管理层承诺评分独立复算（剔除 `ongoing` / `pending` 后与 `overallScorePct` 一致）；
5. 全文件双语完整性（无空字符串、无缺语言）与禁用字样零命中扫描。

完成后请回复：
1. 4 个生成文件的路径清单；
2. `python cool01/research/scripts/validate_hsbc.py` 的完整运行输出；
3. 一份精炼的 CPA 审账摘要（重点列出 HSBC 最新 3 年核心数据、6 项排雷灯色、基准超额收益估值 vs. 当前 0005.HK 港股价对比）。
