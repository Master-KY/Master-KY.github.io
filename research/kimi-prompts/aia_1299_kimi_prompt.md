# Kimi Allegro 作战指令：友邦保险 AIA Group (`1299.HK`) 深度精算与 IFRS 17 CPA 审计数据包

> **下发人**：Antigravity（总架构师 / 投研总监）
> **执行人**：Kimi Allegro（请务必在**全新独立聊天窗口**中执行本任务，严禁与其他公司混在同一上下文）
> **项目归属**：`Cool Stuff / cool01` 系列 01《看懂一家公司》v2.0 — 第 5 家跨行业旗舰标的（**FIG 寿险精算 + IFRS 17 专精，与 `0005.HK` 汇丰形成港股 FIG 银保双壁**）
> **核心铁律**：CPA 级严谨、100% 官方一手披露可溯源（精确到年报印刷页码）、零估算编造、100% 中英双语对称、绝不触碰任何共享前端代码。

---

## 一、任务目标与交付清单（仅产 3 个独立文件）

请精读 **友邦保险控股有限公司（AIA Group Limited, `1299.HK`）** 的官方年报与业绩公告，覆盖 **FY2023、FY2024、FY2025** 连续三个 IFRS 17 完整财年，独立交付以下 **3 个文件**：

1. **深度研究与 CPA 审计底稿**：`cool01/research/raw-notes/aia_insurance_and_audit_report.md`
2. **双语标准化公司数据包**：`cool01/data/companies/1299.HK.json`（严格遵循 Schema `v2.0`）
3. **零外部依赖 Python 勾稽校验脚本**：`cool01/research/scripts/validate_aia.py`（仅用 Python 标准库 `json` / `math` / `re` / `unittest` / `pathlib`）

> ⚠️ **严格物理隔离禁令**：你**绝对不要修改** `cool01/data/companies.json`、`cool01/assets/js/engines/dcf.js`、`cool01/assets/js/ui/workbench.js`、`cool01/assets/js/ui/i18n.js`、`cool01/assets/js/ui/market-pulse.js` 或任何其他已有文件。前端第 3 套估值引擎（寿险 `Appraisal Value`）与全站接入将由 Antigravity 在完成 CPA 终审后统一整合。

---

## 二、官方信息源优先级（Tier-1 铁律）

所有财务、精算、监管资本与管理层承诺数据，**必须**取自以下官方一手文件，并在每项 `source` / `fieldSources` 中精确标注 **文件名 + 官方印刷页码（Printed Page Number，非 PDF 浏览器页码）**：

1. **T1 主源**：
   - `AIA Group Annual Report 2025`（FY2025 年报：主取 FY2024–FY2025 合并财务报表、IFRS 17 附注、CSM 滚动表、OPAT 调节表、EV/TEV 补充资料、UFSG/自由盈余、LCSM 偿付能力与管理层目标）。
   - `AIA Group Annual Report 2024`（补齐 FY2023 资产负债表、分部 VONB、EV/TEV 重列说明、CSM 与 LCSM 比较数，以及 FY2024/FY2025 管理层承诺原文）。
   - `AIA Group Annual Report 2023`（提取 FY2022 期末基数以供 FY2023 平均权益/期初 EV 复算，以及 2023–2024 年管理层承诺原文）。
   - `AIA FY2025 Annual Results Announcement` / `1H2026 Interim Results` / `3Q2026 New Business Highlights`（**仅用于核验管理层承诺的兑现进度与未到期 `ongoing` 承诺，绝不混入 FY2023–FY2025 历史年度财务数组！**）。
2. **市场快照与汇率源**：
   - `referenceSharePriceHkd`：`1299.HK` 最近一个交易日港元收盘价（如 Yahoo Finance / HKEX 官方报价，须写明精确日期与网址）。
   - `fxRateRmbToHkd`（历史遗留兼容键名，实存 **USD 兑 HKD** 汇率）：优先采用 HKMA `2025-12-31` 月末即期中间电汇报价 `7.78375`（与 `0005.HK` 保持全站同基准），若采用年报期末汇兑率须明确注明来源与数值。

---

## 三、寿险 IFRS 17 × EV 精算 CPA 审计 8 大必防雷区（逐条核验，绝不踩坑）

在提取和勾稽友邦保险数据时，你必须严格遵守以下 8 条专业会计与精算铁律：

1. **严禁混用 AER（实际汇率）与 CER（固定汇率）**：
   - 历史三年绝对金额（百万美元 `USD_Million`）与比率序列一律采用 **实际汇率（AER）报告数**。
   - 核验管理层增速承诺（如 OPAT per share CAGR、VONB 增长）时，严格按管理层承诺原文指定的 CER 或 AER 口径核对，并在 `verificationNote` 中写清口径差异。
2. **严查 EV 口径切换（TEV 传统内含价值 vs. 旧 EV）**：
   - 友邦在 FY2024/FY2025 期间推进了 **传统内含价值（Traditional Embedded Value, TEV）** 披露口径升级。你必须核查 FY2025 年报是否已对 FY2024（及 FY2023）给出同口径重列数字；若 FY2023 仅有旧 EV 口径或存在切换差额，**严禁静默拼接不同口径**——必须在 `fieldSources`、`calculationBaselines` 及研究底稿中明确说明重列口径、差异金额及对应页码！
3. **严格分列 OPAT（税后营运溢利）与 IFRS 净利润**：
   - 寿险 IFRS 17 利润表受股市、债市与利率短期公允价值波动影响极大，管理层主推非会计指标 `OPAT`（Operating Profit After Tax）。
   - 必须完整提取 **官方 OPAT → IFRS Net Profit 调节桥**（短期投资波动、其他非营运项目等），两者严禁混用，且在排雷模块专门检验两者剪刀差与调整项质量。
4. **完整拆解 IFRS 17 核心利润池：CSM（合同服务边际）Roll-forward**：
   - 必须明确区分 **资产负债表总 CSM / 净 CSM（扣除再保险）** 与计算 **全面权益（Comprehensive Equity = Shareholders' Equity + Net CSM after tax）** 所用的税后净 CSM。
   - 必须在 `insuranceActuarialDetails` 中提供 FY2023–FY2025 连续三年的 **CSM 滚动变动原数**：期初余额、新业务 CSM（New Business CSM）、利息增值、营运/金融假设及经验变动、**当年释放计入利润表的 CSM（CSM Release）**、汇率/其他、期末余额，并用 Python 验证加减严格勾稽！
5. **严分 LCSM 偿付能力口径（PCR vs. MCR）与股东资本比率（SCR）**：
   - 香港保监局 GWS 框架下，LCSM 分母有 **PCR（订明资本要求）** 与 **MCR（最低资本要求）** 两种口径，且友邦另行披露 **Shareholder Capital Ratio（股东资本比率）**。
   - 必须以官方核心监管口径（如 Group LCSM coverage ratio on PCR basis）为主指标，同时保留 Shareholder Capital Ratio 为独立字段，**严禁把 MCR 高读数当成 PCR，或把未扣除分红/回购前的比率混写**。
6. **严分 UFSG（基本自由盈余产生）与 NFSG（净自由盈余产生）**：
   - `UFSG` 反映存量有效保单每年吐出的真实自由现金盈余；`NFSG` 则是扣除新业务资本消耗（New Business Strain）等之后的净额。
   - 核验友邦“每年向股东返还 **75% 净自由盈余产生（NFSG）**”资本管理政策时，必须用官方定义逐项勾稽分红 + 回购总额与 NFSG 的比值。
7. **严分“期末净流通股数”与“加权平均摊薄股数”**：
   - `meta.latestMarketSnapshot.dilutedSharesMillion`（兼容字段，用于估值模块计算每股价值）必须使用 **FY2025 期末扣除库存股/雇员信托持股后的普通股股数**，确保 `EV / dilutedSharesMillion ≈ 官方 EV per share`！
   - `operationalKPIs.dilutedSharesMillion` 则保留利润表附注的 **加权平均摊薄股数**（用于 EPS / OPAT per share），在 `source` 中明确说明两者的区别（参照 `0005.HK.json` 范式）。
8. **严格遵守首页 `market-pulse.js` 零报错兼容契约**：
   - 即使寿险不适用企业净现金桥，`historicalFinancials.balanceSheet` **仍必须包含以下 4 个长度为 3、全为有限数字（严禁 `null`/`NaN`）的字段**：
     - `cashAndEquivalents`（官方资产负债表 Cash and cash equivalents）
     - `termDepositsAndShortTermInvestments`（可填入官方金融投资总额或短期投资/定期存款兼容映射，须在 `fieldSources` 注明仅为兼容映射、不代表寿险净现金）
     - `bankBorrowingsTotal`（官方资产负债表 Borrowings 总额）
     - `leaseLiabilitiesTotal_IFRS16`（官方附注披露的 Lease liabilities 总额，须精确溯源页码）
   - `historicalFinancials.incomeStatement` **仍必须包含以下 2 个长度为 3、全为有限数字的字段**：
     - `revenueTotal`（官方 IFRS 17 `insuranceRevenue` 保险服务收入，或官方总收入口径，须在 `fieldSources` 明确说明）
     - `operatingMarginPct`（可采用 `OPAT / insuranceRevenue * 100` 或 `Insurance Service Result / insuranceRevenue * 100`，须在 `fieldSources` 写明精确算式）

---

## 四、`1299.HK.json` 精确 Schema 规范（v2.0 · 适配新版 v3.0 展馆与麦肯锡速览工作台）

请严格按以下顶层结构输出 `cool01/data/companies/1299.HK.json`：
- **双语键规范（适配全站 `简 | 繁 | ENG` 三语切换）**：JSON 中所有面向用户的文本**只写 `{ "zh": "...", "en": "..." }` 两键对称结构（严禁自行新增 `"tc"` 键！）**——全站前端会通过港式财经术语转换引擎 `zh-hk-converter.js` 自动把 `"zh"` 转为地道港繁。请确保 `"zh"` 全程使用规范简体中文财经术语，不混夹零散繁体字，无任何漏翻、AI 提示词痕迹或 URL 追踪参数（如 `utm_`）。
- **⚠️ 麦肯锡「高管速览」首句与数字胶囊写作规范（极其重要！）**：
  新版工作台的 `02 商业驱动`（`behavioralMoat[].psychologyLogic`、`financialImpact`）与 `04 CPA 排雷`（`forensicChecks[].cpaCommentary`）会自动做两件事：
  1. **提取第一句作大字号结论标题**：中文按第一个句号 `。` 切分，英文按第 32 字符后的第一个 `. ` 切分，其余内容收进可展开抽屉。因此每一条的**第一句必须是一句凝练、自洽的高管核心结论**（中文建议 `22–45` 字，英文 `15–28` 词，**首句内勿夹杂易误切分的缩写**），第二句起再写深度会计推导、风险边界与数据明细。
  2. **自动抓取数字胶囊（Metric Pills）**：前端正则会自动抓取如 `50.2% 升至 54.5%`、`from 50.2% to 54.5%`、`US$4,712M`、`1.45x`、`235%`、`39.7bps` 等关键变动与数字展示为高亮胶囊，请在 `financialImpact` 与 `cpaCommentary` 中优先使用这类清晰紧凑的变动表达！

### 1. `meta`
- `schemaVersion`: `"2.0"`
- `ticker`: `"1299.HK"`
- `name`: `{ "zh": "友邦保险", "en": "AIA Group" }`
- `sector`: `{ "zh": "人寿保险 · 泛亚保障与精算复利", "en": "Life Insurance · Pan-Asian Protection & Actuarial Compounding" }`
- `tagline`: 简明一句话点出泛亚 Premier Agency 护城河 + FY2025 核心 VONB / OPAT / EV / 回购返还特征（中英双语）
- `gallerySummary`（供新版首页 v3.0 六幕展馆 `00 巨幕` / `01 FT 卡片` / `02 排雷标本` 直接复用，不破坏既有 Schema）：
  ```json
  "gallerySummary": {
    "heroMetric": "<如 54.5% 或 US$4.7B，<= 8 字符>",
    "heroMetricLabel": { "zh": "<= 10字核心指标名", "en": "<= 24 chars label" },
    "shortHook": { "zh": "<= 28字的一句话钩子，如：最优秀代理护城河 × IFRS 17 利润蓄水池与精算估值", "en": "<= 68 chars hook" },
    "specimenMetric": { "zh": "<= 12字反直觉标本大字，如：XX% 新业务价值率>", "en": "<= 24 chars specimen headline" },
    "specimenSub": { "zh": "<= 22字标本副标题，含红绿灯数与核心看点>", "en": "<= 52 chars specimen subtitle" }
  }
  ```
- `moatSection`: `{ "nav", "title", "note" }`（说明为什么寿险不能用普通企业利润表或银行利差看，而要看 IFRS 17 CSM、EV/VONB、UFSG 与 LCSM）
- `accountingStandard`: `"IFRS 17"`
- `reportingCurrency`: `"USD"`
- `tradingCurrency`: `"HKD"`
- `fxRateRmbToHkd`: `7.78375`（或经核实的 2025-12-31 官方 USD/HKD 汇率）
- `unit`: `"USD_Million"`
- `unitLabel`: `{ "zh": "百万美元", "en": "USD Million" }`
- `fiscalYears`: `["FY2023", "FY2024", "FY2025"]`
- `overviewKpis`: 严格 4 张核心卡片（例如：`FY2025 新业务价值 (VONB)`、`VONB Margin 新业务价值率`、`FY2025 营运 ROEV / OPAT`、`集团 LCSM 偿付能力 (PCR)` 或 `每股内含价值 (EV)`）；**每张卡的 `displayValue` 尽量控制在 `<= 12` 字符**（如 `"US$4,712M"`、`"54.5%"`、`"US$6.16"`、`"235%"`），确保大号粗体不触发压缩字号！
- `latestMarketSnapshot`: `{ "dilutedSharesMillion": <期末净股数>, "referenceSharePriceHkd": <最新港元收盘价>, "source": { "zh": "...", "en": "..." } }`
- `auditTrail`:
  ```json
  {
    "reportPath": "../research/raw-notes/aia_insurance_and_audit_report.md",
    "jsonPath": "../data/companies/1299.HK.json",
    "validatorPath": "../research/scripts/validate_aia.py"
  }
  ```

### 2. `historicalFinancials`
每个数值数组严格长度为 3（对应 `FY2023`, `FY2024`, `FY2025`），单位统一为 `USD_Million`（百分比字段为百分数如 `54.5`，每股指标为 `USD`）：
- `incomeStatement`（建议科目，须按官方年报精确核对）：
  `revenueTotal`（兼容键，标注与 `insuranceRevenue` 关系）, `insuranceRevenue`, `insuranceServiceExpenses`, `insuranceServiceResult`, `netInvestmentResult`, `profitBeforeTax`, `netProfitIFRS`, `operatingProfitAfterTax_OPAT`, `csmReleaseToProfit`, `operatingMarginPct`
- `balanceSheet`（建议科目）：
  `cashAndEquivalents`, `financialInvestmentsTotal`, `termDepositsAndShortTermInvestments`, `totalAssets`, `insuranceContractLiabilities`, `contractualServiceMargin_CSM`（期末净 CSM，注明税前/税后口径）, `bankBorrowingsTotal`, `leaseLiabilitiesTotal_IFRS16`, `totalLiabilities`, `shareholdersAllocatedEquity`, `totalEquity`, `comprehensiveEquity`, `adjustedNetWorth_ANW`, `valueOfInForce_VIF`, `embeddedValue_EV`
- `cashFlow`（建议科目）：
  `operatingCashFlow_IFRS`, `underlyingFreeSurplusGeneration_UFSG`, `netFreeSurplusGeneration_NFSG`, `freeSurplus`, `dividendsPaid`, `shareBuybacks`
- `operationalKPIs`（建议科目）：
  `vonb`, `anp`, `vonbMarginPct`, `newBusinessCsm`, `operatingRoevPct`, `operatingRoePct`, `evPerShare`, `comprehensiveEquityPerShare`, `opatPerShare`, `dps`, `lcsmCoverageRatioPct`, `shareholderCapitalRatioPct`, `dilutedSharesMillion`
- `revenueMix`、`revenueMixTitle` 与 `revenueMixDenominator`：**采用 FY2025 分市场 VONB 结构**（Hong Kong 香港、Mainland China 中国内地、Thailand 泰国、Singapore 新加坡、Malaysia 马来西亚、Other Markets 其他市场，确保各项之和严格等于分部抵销前 VONB 合计，并**必须额外提供 `"revenueMixDenominator": <各项之和的精确数字>`**——因为工作台默认以 `revenueTotal` 为分母，Antigravity 将据此兼容分市场 VONB 占比 100% 展示，避免把 VONB 错误除以保险服务收入 `insuranceRevenue`！）。
- `tabLabels`: 定制 4 个寿险专属财报 Tab 标题（如：`IFRS 17 利润与营运溢利`、`资产负债、CSM 与内含价值`、`自由盈余与资本返还`、`寿险精算与偿付指标`）。
- `customFieldLabels`: **⚠️ 极其重要！** 为上述所有字段以及 `forensicChecks[].metrics` 中的每一个键提供完整 `{ "zh": "...", "en": "..." }` 双语标签，确保前端绝不裸露英文变量名！
- `statementOrder`: 明确指定 4 个 Tab 的展示顺序。

### 3. `insuranceActuarialDetails`（底层精算与 IFRS 17 勾稽明细）
存放供 CPA 复算与 Python 脚本交叉验证的原数数组（均为 FY2023–FY2025 三年序列，并在 `fieldSources` 逐项注页码）：
- `csmOpening`, `csmNewBusiness`, `csmInterestAccretion`, `csmVariancesAndAssumptions`, `csmRelease`, `csmFxAndOther`, `csmClosing`（用于验证 CSM 恒等式！）
- `evOpening`, `evVonb`, `evExpectedReturn`, `evOperatingVariance`, `evEconomicAndOtherVariance`, `evCapitalFlows`, `evClosing`（用于验证 EV 变动桥！）
- `lcsmAvailableCapital`, `lcsmRequiredCapitalPCR`（用于复算 LCSM 覆盖率！）
- `shortTermInvestmentFluctuations`, `otherNonOperatingItems`（用于复算 `OPAT + 非营运项 = IFRS Net Profit`！）
- `segmentVonbByMarket`（香港、内地、泰国、新加坡、马来西亚、其他市场的三年 VONB 与 VONB Margin）

### 4. `forensicChecks`（严格 6 项寿险专属 CPA 排雷）
每项必须包含：`id`, `name`, `formula`, `direction` (`"higher"` | `"lower"`), `unit` (`"pct"` | `"x"` | `"bps"` | `"pp"`), `valuesByYear`（3 个数）, `latestValue`, `thresholds: { "green": ..., "yellow": ... }`, `status`（严格按 `latestValue` 与 `thresholds` 计算，绝不主观改灯！）, `metrics`（底层原数数组）, `calculation`（代入 FY2025 原数的完整中英算式）, `cpaCommentary`（一针见血的 CPA 审计洞察，指出风险点、局限与压力测试焦点）, `source`（精确印刷页码）。

必须覆盖以下 **6 大维度的寿险排雷**（可根据年报实际数字微调阈值，但逻辑必须专业、严苛、不护短）：
1. **`ins_vonb_margin_quality`（新业务价值率与渠道定价权）**：`VONB / ANP * 100`（`higher`, `pct`，例：绿 ≥ 50%，黄 ≥ 40%）。剖析香港 MCV 储蓄险与中国内地银保扩张是否拉低整体利润率，以及高利润保障型产品占比变化。
2. **`ins_csm_replenishment`（IFRS 17 合同服务边际 CSM 补充倍比）**：`New Business CSM / CSM Release`（`higher`, `x`，例：绿 ≥ 1.25x，黄 ≥ 1.00x）。检验新卖保单注入的未来利润是否显著大于当年释放吃掉的存量利润，确认“未来利润水库”是否在持续扩张而非吃老本！
3. **`ins_opat_earnings_quality`（OPAT vs. IFRS 净利润剪刀差 / 盈利质量）**：`Net Profit IFRS / OPAT * 100` 或 `|OPAT - Net Profit IFRS| / OPAT * 100`（建议用偏离度 `lower`, `pct`，或覆盖比 `higher`, `pct`，择一严谨定义！）。揭露非营运短期投资波动（尤其是中国内地/亚洲权益及债券利率波动）导致的账面偏差，审视是否反复出现单边负向投资偏差。
4. **`ins_ufsg_capital_return_coverage`（自由盈余现金含金量与股东返还覆盖）**：`UFSG / OPAT * 100`（`higher`, `pct`，例：绿 ≥ 90%，黄 ≥ 75%）或核查 `(Dividends + Buybacks) / NFSG`。剖析账面精算利润转化为母公司可支配现金（UFSG / NFSG）的效率，评估巨额回购与稳健分红的长期可持续性。
5. **`ins_ev_operating_variance`（内含价值 EV 营运 ROEV 与精算假设可信度）**：`Operating ROEV`（`higher`, `pct`，例：绿 ≥ 13%，黄 ≥ 10%），同时在 `metrics` 与 `cpaCommentary` 中必须展示三年 **EV 营运经验偏差（Operating Experience Variances）与假设变动（Assumption Changes）** 是正数（假设保守）还是负数（假设激进透支）！
6. **`ins_lcsm_solvency_buffer`（集团 LCSM 偿付能力安全垫与利率敏感度）**：`Group LCSM Coverage Ratio (PCR basis)`（`higher`, `pct`，例：绿 ≥ 220%，黄 ≥ 180%）。同时提取年报附注中 **利率下行 50bps / 股市下跌 10% 对 EV 与 LCSM 的敏感度数据**，指出中国长端国债收益率下行对利差与资本的长期考验。

### 5. `behavioralMoat`（3 张高密度商业驱动卡片）
每张含 `title`, `psychologyLogic`, `financialImpact`, `source`（中英双语）：
1. **Premier Agency（最优秀代理）制度与高黏性保障需求**：MDRT 全球领先、代理人留存与高产能模式如何对抗同业价格战，并映射到 50%+ VONB Margin 与续期保单稳定性。
2. **香港 MCV 跨境配置 × 泛亚多极增长引擎**：内地访客对美元资产/香港医疗保障的刚性需求 + 东盟/印度（Tata AIA）人口红利，如何对冲单一市场（如中国内地利率下行）波动。
3. **IFRS 17 利润蓄水池（CSM）与 75% NFSG 股东返还飞轮**：从新单锁定长期 CSM → 释放 OPAT & UFSG → 稳定渐进派息 + 巨额回购缩股的资本复利逻辑及其边界约束（利率周期、新业务应变与 LCSM 安全垫）。

### 6. `dcfAssumptionsBase`（全新第 3 套引擎：`appraisal_value` 寿险评估价值模型）
> **模型公式（Antigravity 将据此升级 `dcf.js` 的 `runAppraisalValue()` 引擎）**：
> $$\text{Equity Value (Appraisal Value)} = \text{EV}_0 \times \frac{\text{evMultiplierPct}}{100} + \sum_{t=1}^{H} \frac{\text{VONB}_t}{(1 + K_e)^t}$$
> 其中：
> - 第 $1 \dots 5$ 年（显性期）：$\text{VONB}_t = \text{VONB}_{t-1} \times (1 + g_{\text{5yr}})$
> - 第 $6 \dots H$ 年（护城河延续期，默认 $H = \text{nbvHorizonYears} = 10$ 年）：$\text{VONB}_t = \text{VONB}_{t-1} \times (1 + g_{\text{fade}})$
> - 全部采用年末折现 $\frac{1}{(1 + K_e)^t}$，避免无限永续项高估 NBV 倍数；隐含 **NBV 倍数** $= \frac{\text{PV(New Business)}}{\text{VONB}_0}$，隐含 **P/EV** $= \frac{\text{Equity Value}}{\text{EV}_0}$，每股港元价值 $= \frac{\text{Equity Value}}{\text{dilutedSharesMillion}} \times \text{fxRateRmbToHkd}$。

请按此公式在 `dcfAssumptionsBase` 中提供**审慎、中性、经公式精确验算**的基准参数：
```json
"dcfAssumptionsBase": {
  "valuationModel": "appraisal_value",
  "projectionYears": 5,
  "nbvHorizonYears": 10,
  "baseEmbeddedValue": <FY2025 期末 EV，百万美元>,
  "baseAdjustedNetWorth": <FY2025 期末 ANW，百万美元>,
  "baseValueOfInForce": <FY2025 期末 VIF，百万美元>,
  "baseVonb": <FY2025 全年 VONB，百万美元>,
  "evMultiplierPct": 100.0,
  "vonbGrowth5YrPct": <例如 9.0–11.0 之间的审慎基准增速>,
  "riskDiscountRatePct": <例如 9.5–10.5 之间的股权折现率 Ke>,
  "terminalGrowthPct": <例如 3.0，第 6-10 年新业务衰减增速>,
  "comparableMultiples": {
    "peers": [
      "Prudential plc (2378.HK)",
      "Ping An Insurance (2318.HK)",
      "China Life (2628.HK)",
      "Manulife Financial (0945.HK)"
    ],
    "targetPEVRange": [1.0, 1.5],
    "targetPOPATRange": [10.0, 15.0]
  },
  "rationale": {
    "zh": "说明为何寿险不用 FCFF DCF 也不用银行 Residual Income，而用 Appraisal Value (EV + 新业务价值现值)；解释每一项参数假设、复算出的总评估价值、隐含 P/EV、隐含 NBV 倍数、每股港元估值以及与参考股价的对比，声明区间仅作研究情景而非投资建议。",
    "en": "..."
  }
}
```

### 7. `managementCredibility`（管理层言行核验，10–14 条）
- 覆盖 **2023–2026** 年友邦管理层（CEO Lee Yuan Siong 李源祥 / 董事会）作出的核心可验证定量承诺：
  - **2023–2026 OPAT per share CAGR 9%–11%（CER）目标**（注意：截至 FY2025 尚未届满 2026 年底，应拆解进度并严格标记为 `ongoing`，不提前计入已到期评分分母！）
  - **100 亿美元（后扩增至 120 亿美元）股份回购计划**的启动、扩增与完成节点
  - **75% 年度净自由盈余产生（NFSG）资本返还目标**（FY2024 / FY2025 逐年核验）
  - **新拓展中国内地省份获批/开业进度**（如安徽、山东、重庆、浙江等新设分公司）
  - **2024 / 2025 全年渐进派息与自由盈余/VONB 指引**
- 评分规则与全站一致：`exceeded` / `met` = 100，`partial` = 50，`missed` / `delayed` = 0；未到期目标一律标记 `"status": "ongoing"`，自动剔除出 `overallScorePct` 分母！

### 8. `fieldSources`、`calculationBaselines`、`citations`、`evidenceSources`
- 结构完全对齐 `cool01/data/companies/0005.HK.json`：每一个财务数组科目都在 `fieldSources` 中按年度写明印刷页码与口径说明；`calculationBaselines` 记录 FY2022 期末基数（供 FY2023 平均权益/期初 EV/CSM 校验）；`evidenceSources` 列出全部官方 PDF/公告 URL 与覆盖范围（严禁任何追踪参数）。

---

## 五、`validate_aia.py` 自动化体检脚本硬性要求

请使用纯 Python 标准库编写 `cool01/research/scripts/validate_aia.py`，至少包含以下断言并确保 **100% PASS**：
1. JSON Schema 完整性、所有双语字段 `{zh, en}` 非空且无漏翻、无占位词（`TBD`/`TODO`/`FIXME`）、无 URL 追踪参数。
2. `market-pulse.js` 兼容契约检验（4 个资产负债表字段 + 2 个利润表字段均为有限数，无 `null`/`NaN`）。
3. `customFieldLabels` 100% 覆盖三表、KPI 与 `forensicChecks[].metrics` 所有键名。
4. **IFRS 17 & 精算勾稽断言**：
   - `EV = ANW + VIF`（允许官方四舍五入容差 `±2.0` USD mn）
   - `CSM 滚动恒等式`（期初 + 新业务 + 利息 + 偏差/假设 - 释放 + 汇率/其他 = 期末，验证官方四舍五入容差）
   - `OPAT + 短期投资波动 + 其他非营运项 = IFRS Net Profit`
   - `VONB / ANP * 100 ≈ VONB Margin`
   - `LCSM Available Capital / Required Capital (PCR) * 100 ≈ LCSM Coverage Ratio`
   - `EV / period-end net shares ≈ official EV per share`
5. **6 项 `forensicChecks` 独立重算**：用 `metrics` 底层原数逐年重算 `valuesByYear`、`latestValue` 并验证 `status` 严格匹配 `thresholds` 与 `direction`。
6. **Appraisal Value 估值引擎独立复算**：用 `dcfAssumptionsBase` 参数精确复算 10 年新业务现值、隐含 NBV 倍数、总评估价值、隐含 `P/EV` 与每股港元估值，并与 `rationale` 文案数字交叉核验。
7. **`managementCredibility` 评分重算**：验证 `overallScorePct` 严格等于所有非 `ongoing`/`pending` 到期条目的状态分均值。

---

## 六、交付前自检与汇报格式

完成后请输出一份简明中文交付摘要，列出：
1. 三份文件的路径与大小；
2. 关键核心数字表（FY2023–FY2025 的 `VONB`、`VONB Margin`、`OPAT`、`IFRS Net Profit`、`Ending Net CSM`、`EV`、`UFSG`、`LCSM PCR`）；
3. `EV/TEV` 口径是否发生重列、如何处理；
4. 6 项排雷红绿灯结果汇总；
5. Appraisal Value 基准每股港元估值、隐含 P/EV 与 NBV 倍数；
6. `python cool01/research/scripts/validate_aia.py` 的完整运行结果（确认全量 PASS）。
