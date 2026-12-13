# Kimi 3.1 Pro 作战指令 #03：Apple Inc. (`AAPL.US`) 生态护城河拆解、SEC 10-K CPA 级挖数与双语数据包起草

> **给作者的操作清单**：
> 1. 建议去 SEC EDGAR 或 Apple Investor Relations 下载 Apple 最近 **3–4 个完整财年的官方 Form 10-K PDF**（例如 FY2023、FY2024、FY2025 Form 10-K；Apple 财年于每年 9 月最后一个周六结束。若你上传了本地 PDF，Kimi 会优先精读上传文件；也可配合联网直接核验 SEC 官方 Form 10-K 原文）。
> 2. **防撞车提醒**：本指令严格限定 Kimi **只产出 Apple 专属的 4 份研究/数据/校验文件**，**严禁修改**任何现有前端页面、CSS、JS、`companies.json` 或 `market-pulse.js`——待 Kimi 交回数据包后，由 Antigravity 统一完成多币种工作台适配与一键上线！
> 3. 复制下方分割线 `---` 之后的全部内容发给 **Kimi 3.1 Pro**。

---

你好 Kimi！你现在是我的**美股科技消费首席研究员 + US GAAP / CPA 财务尽调专家 + 金融数据架构工程师**。
我们正在为个人数字作品收藏夹 `cool01` 的 **系列 01《看懂一家公司》（Inside a Company）** 接入第 2 家重磅标杆公司：**Apple Inc. (`AAPL.US`)**。

请基于 Apple 官方 **SEC Form 10-K（US GAAP）** 完整财年报告（**优先覆盖最近 3 个完整经审计财年，如 FY2023–FY2025；若某年 10-K 未获取完整则采用最新连续 3 个完整经审计财年，如 FY2022–FY2024，并确保所有年份均为经审计完整财年 FY，绝不混入单季 Q1–Q3 数据**），严格按照下方规范一次性交付 **4 份目标文件**。

---

## 一、绝对边界与四大铁律（必须 100% 遵守）

### 1. 文件落盘路径铁律（仅限以下 4 个 Apple 专属文件！）
**严禁修改** `index.html`、`workbench/`、`assets/`、`tools/`、`data/companies.json`、`data/market-pulse.json`、`scripts/fetch_market_pulse.py` 或 `.github/` 下的任何现有文件！你只负责创建以下 4 个文件（以及将逐年原始 10-K 提取底稿存在 `cool01/research/raw-notes/` 下）：
1. 深度商业与 CPA 排雷底稿：`cool01/research/raw-notes/apple_ecosystem_and_audit_report.md`
2. Apple 标准化 100% 双语数据包：`cool01/data/companies/AAPL.US.json`
3. Apple 数据包构建脚本（可选，若采用底稿生成）：`cool01/research/scripts/build_aapl.py`
4. Apple 独立 Python 财报勾稽与双语体检脚本：`cool01/research/scripts/validate_aapl.py`

### 2. 跨市场币种与引擎兼容铁律（确保与现有 `dcf.js` 和 `market-pulse.js` 无缝对接！）
- 记账与交易币种均为美元：**`"accountingStandard": "US GAAP"`**、**`"reportingCurrency": "USD"`**、**`"tradingCurrency": "USD"`**、**`"unit": "USD_Million"`**（所有金额统一以 **百万美元 `USD Million`** 列示，保留 1 位小数；百分比保留 1 位小数）。
- **关键兼容字段**：
  - `"fxRateRmbToHkd": 1.0`（保留此字段名并严格设为 `1.0`，因为现有 `dcf.js` 与首页 `market-pulse.js` 通过该乘数换算每股交易币种价值；USD 记账且 USD 交易时乘数为 `1.0` 即可原生输出美元每股价值！）；
  - `"latestMarketSnapshot.referenceSharePriceHkd"`: 填入参考股价（单位为 **美元 USD**，例如 `247.9`，并在 `source` 明确注明为 USD 参考收盘价及日期）；
  - **资产负债表 4 项净现金桥字段必须全部为有限数字（禁止 `null`）**：
    - `cashAndEquivalents`：现金及现金等价物（Cash and cash equivalents）
    - `termDepositsAndShortTermInvestments`：**流动有价证券 + 非流动有价证券合计**（Current marketable securities + Non-current marketable securities，华尔街计算 Apple 广义现金池与净现金的标准口径，请在 `citations` 注明拆分明细！）
    - `bankBorrowingsTotal`：**全部有息债务合计**（Commercial paper + Current term debt + Non-current term debt）
    - `leaseLiabilitiesTotal_IFRS16`：按 **ASC 842** 租赁附注披露的**经营租赁负债总额**（Total operating lease liabilities；若附注另含融资租赁一并注明口径）

### 3. 100% 纯血双语与 CPA 可溯源铁律
- 所有展示给用户看的文字字段（`name`, `sector`, `tagline`, `moatSection`, `behavioralMoat`, `citations`, `forensicChecks[].name/calculation/cpaCommentary/source`, `managementCredibility`, `dcfAssumptionsBase.rationale`, `evidenceSources`）必须全部采用 **`{ "zh": "专业地道中文", "en": "Wall Street Institutional English" }`** 双语对象，绝不留单语字段！
- **禁止 AI 暴露腔与链接水印**：正文绝不允许出现“项目任务书”“根据提示词”等字眼，URL 绝不允许带 `?originReferrer=kimi` 等参数；分析语气温润专业、有洞察且客观指出边界，不要堆砌机械自我否定的免责套话。
- 每一个财务数字与管理层指引必须标注 **SEC Form 10-K 具体 Item / Note 编号与页码**（如 `FY2025 Form 10-K, Item 8, Note 3, p.42`）；未披露项填 `null`，绝不编造！

### 4. 04 排雷区必须自带“代入年报原数复算算式 (`calculation`)”
每条 `forensicChecks` 必须包含：
- `direction`: `"higher"` 或 `"lower"`（用于通用排雷引擎自动判色）
- `thresholds`: `{ "green": 数值, "yellow": 数值 }`
- `metrics`: 3 年完整底层分项数组（绝不留空！）
- `calculation`: `{ "zh": "代入最新财年 10-K 原数的完整算式", "en": "Substituted filing arithmetic for latest FY" }`

---

## 二、4 份交付物的具体规格

### 交付物 1：`cool01/research/raw-notes/apple_ecosystem_and_audit_report.md`
围绕核心命题撰写深度买方底稿（含英文 Executive Summary）：**《一家卖硬件的消费电子巨头，凭什么享有接近软件公司的估值倍数与 140%+ 畸高 ROE？》**
1. **三大商业驱动与财务映射（将提炼进入工作台 `02` 章）**：
   - **驱动 01：封闭生态锁定 × 高毛利 Services 飞轮**：拆解 iPhone / 活跃设备装机量（Installed Base > 22 亿台）如何导流至 App Store、iCloud、Apple Pay 与授权许可（Licensing），让占营收 ~25% 的 **Services 业务凭 70%+ 恐怖毛利率贡献全集团近 40% 的毛利**，成为估值中枢上移的真正引擎。
   - **驱动 02：极致供应链议价权与“负现金转换周期（Negative CCC）”**：拆解 Apple 如何做到极短存货周转（DIO ~10 天）与超长应付账期（DPO ~100 天），实现“先收消费者现钱、几个月后再付富士康等供应商货款”，用负营运资金和极低资本开支强度（CapEx/Rev ~2.5%–3%）造就近千亿美元级自由现金流。
   - **驱动 03：资本配置艺术 —— 史上最强回购缩股机器（Net Cash Neutral 战略）**：拆解 Apple 每年 700–1,000 亿美元股票回购如何持续压缩摊薄股本，推动 EPS 增速显著跑赢净利润增速，以及这种金融工程如何把账面净资产压低、造就表面上极其夸张的 `ROE (>140%)`。
2. **CPA 视角 6 大排雷与风险边界**：详细推导下方 6 项排雷指标的 10-K 原数复算、局限与下行压力测试方向。

---

### 交付物 2：`cool01/data/companies/AAPL.US.json`
严格遵循以下 Schema 结构（保持与现有工作台 100% 字段兼容，同时支持 Apple 专属 `revenueMix` 与 `operationalKPIs`）：

```json
{
  "meta": {
    "schemaVersion": "1.1",
    "ticker": "AAPL.US",
    "name": { "zh": "苹果公司", "en": "Apple Inc." },
    "sector": { "zh": "消费科技 · 硬件生态与软件服务", "en": "Consumer Technology · Hardware Ecosystem & Services" },
    "tagline": {
      "zh": "全球 22 亿活跃设备筑起的封闭生态护城河：以 70%+ 毛利服务飞轮、负营运资金与千亿回购重塑资本回报",
      "en": "A 2.2B+ active-device ecosystem moat pairing 70%+ margin Services, negative working capital, and disciplined share buybacks"
    },
    "moatSection": {
      "nav": { "zh": "生态与资本飞轮", "en": "Ecosystem & Capital" },
      "title": { "zh": "封闭生态与资本配置如何映射至财务报表", "en": "How Apple's Ecosystem & Capital Allocation Map Into Financials" },
      "note": {
        "zh": "拆解苹果从硬件入口到 70%+ 高毛利服务变现、负现金周期与巨额回购的底层财务机器。",
        "en": "Tracing how Apple turns hardware scale into 70%+ margin Services, negative cash conversion cycles, and relentless per-share compounding."
      }
    },
    "accountingStandard": "US GAAP",
    "reportingCurrency": "USD",
    "tradingCurrency": "USD",
    "fxRateRmbToHkd": 1.0,
    "unit": "USD_Million",
    "unitLabel": { "zh": "百万美元", "en": "USD Million" },
    "fiscalYears": ["FY2023", "FY2024", "FY2025"],
    "latestMarketSnapshot": {
      "dilutedSharesMillion": 0.0,
      "referenceSharePriceHkd": 0.0,
      "source": {
        "zh": "摊薄股数为最新 10-K 加权平均摊薄股数（百万股）；参考股价为美元（USD）收盘快照及日期说明。",
        "en": "Weighted-average diluted shares (millions) per latest Form 10-K; reference share price in USD with date citation."
      }
    }
  },
  "behavioralMoat": [
    {
      "id": "ecosystem_services_flywheel",
      "title": { "zh": "...", "en": "..." },
      "psychologyLogic": { "zh": "写商业与生态驱动逻辑（清晰自信的买方语言）", "en": "..." },
      "financialImpact": { "zh": "映射到 10-K 经审计硬数据（Services 收入、毛利率 70%+、毛利占比）", "en": "..." },
      "source": { "zh": "SEC Form 10-K 具体 Item 与页码", "en": "..." }
    }
  ],
  "historicalFinancials": {
    "revenueMix": [
      { "label": { "zh": "硬件产品 (Products)", "en": "Products" }, "value": 0.0 },
      { "label": { "zh": "高毛利服务 (Services)", "en": "Services" }, "value": 0.0 }
    ],
    "incomeStatement": {
      "revenueTotal": [],
      "revenueProducts": [],
      "revenueServices": [],
      "revenueGreaterChina": [],
      "costOfSales": [],
      "grossProfit": [],
      "grossMarginPct": [],
      "grossMarginProductsPct": [],
      "grossMarginServicesPct": [],
      "researchAndDevelopmentExp": [],
      "sgaExp": [],
      "operatingProfitEBIT": [],
      "operatingMarginPct": [],
      "netProfitIFRS": [],
      "shareBasedCompensation": [],
      "depreciationAndAmortization": []
    },
    "balanceSheet": {
      "cashAndEquivalents": [],
      "termDepositsAndShortTermInvestments": [],
      "tradeReceivables": [],
      "vendorNonTradeReceivables": [],
      "inventoryNet": [],
      "rightOfUseAssets_IFRS16": [],
      "tradePayables": [],
      "deferredRevenue": [],
      "bankBorrowingsTotal": [],
      "leaseLiabilitiesTotal_IFRS16": [],
      "totalEquity": []
    },
    "cashFlow": {
      "operatingCashFlow_IFRS": [],
      "capexPPE": [],
      "freeCashFlow": [],
      "dividendsPaid": [],
      "shareBuybacks": []
    },
    "operationalKPIs": {
      "servicesRevenueSharePct": [],
      "servicesGrossProfitSharePct": [],
      "greaterChinaRevenueSharePct": [],
      "dilutedSharesMillion": [],
      "cashConversionCycleDays": [],
      "roePct": []
    },
    "citations": {
      "incomeStatement": { "zh": "...", "en": "..." },
      "balanceSheetAndNotes": { "zh": "...", "en": "..." },
      "cashFlowAndLeaseOutflow": { "zh": "...", "en": "..." },
      "operationalKPIs": { "zh": "...", "en": "..." }
    }
  },
  "forensicChecks": [
    {
      "id": "fcf_cash_quality",
      "name": { "zh": "自由现金流含金量 (FCF / 净利润)", "en": "Free Cash Flow Conversion (FCF / Net Income)" },
      "formula": "(Operating Cash Flow - CapEx) / GAAP Net Income",
      "direction": "higher",
      "unit": "x",
      "valuesByYear": [],
      "latestValue": 0.0,
      "thresholds": { "green": 0.95, "yellow": 0.80 },
      "status": "green | yellow | red",
      "metrics": {
        "operatingCashFlow_IFRS": [],
        "capexPPE": [],
        "freeCashFlow": [],
        "netProfitIFRS": []
      },
      "calculation": { "zh": "最新财年：(OCF X − CapEx Y) ÷ 净利润 Z = ...", "en": "..." },
      "cpaCommentary": { "zh": "...", "en": "..." },
      "source": { "zh": "...", "en": "..." }
    }
  ],
  "managementCredibility": {
    "overallScorePct": 0.0,
    "verdict": { "zh": "...", "en": "..." },
    "promises": []
  },
  "dcfAssumptionsBase": {
    "projectionYears": 5,
    "revenueCagr5YrBasePct": 0.0,
    "grossMarginTargetPct": 0.0,
    "ebitMarginTargetPct": 0.0,
    "effectiveTaxRatePct": 0.0,
    "capexPctOfRevenue": 0.0,
    "daPctOfRevenue": 0.0,
    "nwcChangePctOfRevenueDelta": 0.0,
    "waccBasePct": 0.0,
    "terminalGrowthPct": 3.0,
    "comparableMultiples": {
      "peers": ["Microsoft (MSFT)", "Alphabet (GOOGL)", "Meta (META)", "Samsung (005930.KS)"],
      "targetPERange": [24, 32],
      "targetEvEbitdaRange": [18, 24]
    },
    "rationale": { "zh": "...", "en": "..." }
  },
  "evidenceSources": []
}
```

> **对 Apple `forensicChecks` 的硬性要求（必须完整构建以下 6 项，既有绿灯也有真实的黄灯关注项！）**：
> 1. `fcf_cash_quality` (`direction: "higher"`, `green: 0.95`, `yellow: 0.80`, `unit: "x"`)：自由现金流含金量 `(OCF - CapEx) / GAAP Net Income`；
> 2. `negative_working_capital_ccc` (`direction: "lower"`, `green: 0`, `yellow: 15`, `unit: "days"`)：现金转换周期 `CCC = DIO + DSO - DPO`（附注：需明确区分 Trade Accounts Receivable 与 Vendor Non-Trade Receivables，体现 CPA 专业度！）；
> 3. `capital_return_equity_leverage` (`direction: "lower"`, `green: 1.5`, `yellow: 3.0`, `unit: "x"`)：巨额回购压低净资产后的财务杠杆 `Total Debt / Total Equity`（检验高 ROE 与“净现金中性”目标下的真实偿债安全垫）；
> 4. `sbc_buyback_dilution_offset` (`direction: "lower"`, `green: 12`, `yellow: 25`, `unit: "pct"`)：股份支付占净利润比 `SBC / GAAP Net Income`（同时在 `metrics` 列出 `SBC / Share Buybacks` 比率，对比验证回购是真缩股还是只填 SBC 坑）；
> 5. `greater_china_geo_risk` (`direction: "lower"`, `green: 15`, `yellow: 25`, `unit: "pct"`)：大中华区营收占比 `Greater China Revenue / Total Revenue`（高于 15% 触发黄灯关注区域竞争与地缘风险）；
> 6. `services_profit_concentration` (`direction: "lower"`, `green: 35`, `yellow: 50`, `unit: "pct"`)：Services 毛利占总毛利比重 `Services Gross Profit / Total Gross Profit`（检验高毛利服务对集团利润的贡献度，以及欧盟 DMA / Google 搜索分成反垄断裁决对利润中枢的潜在冲击）。

> **对 Apple `managementCredibility.promises` 的硬性要求**：
> Apple 管理层（Tim Cook / Luca Maestri / Kevan Parekh）自 2020 年起不再给精确年度总营收官方指引，而是给出**季度方向性/毛利率区间指引、Services 双位数增长指引、以及长期“Net Cash Neutral（净现金中性）”与千亿级回购授权/股息连续上调、2030 碳中和与 AI (Apple Intelligence) 发布节点**等公开量化承诺。请严谨挖掘过去 2–3 年至少 **6 条可核验的量化指引或明确节点承诺**（含达成、超额，以及如有延迟/承压项如大中华区或部分 AI/产品节奏也客观记录，保留 T1/T2 证据分级与官方 SEC/业绩会出处，**严禁编造不存在的年度总营收指引**！）。

---

### 交付物 3 & 4：`cool01/research/scripts/validate_aapl.py`（及可选 `build_aapl.py`）
仅使用 Python 标准库（`json`, `math`, `pathlib`）编写独立 CPA 审计与双语完整性校验脚本 `validate_aapl.py`（通过 `Path(__file__).resolve().parents[2] / "data" / "companies" / "AAPL.US.json"` 动态定位文件，兼容任意财年数量 `N = len(meta.fiscalYears)`！），自动检查：
1. **多财年时间序列对齐**：所有历史数组长度严格等于 `len(meta.fiscalYears)`；
2. **US GAAP 三表核心勾稽校验**：
   - `Products 收入 + Services 收入 ≈ 总收入`
   - `总收入 - 销售成本 ≈ 毛利`
   - `Products 毛利 + Services 毛利 ≈ 总毛利`（由收入与毛利率复算）
   - `OCF - CapEx ≈ Free Cash Flow`
   - 资产负债表 4 项净现金桥字段均为有限数字且非空；
3. **6 大排雷指标独立复算**：用原始报表数组重新计算 6 项排雷最新值与三年序列，核对误差在舍入容差内；
4. **100% 双语完整性与“零 AI 水印”扫描**：递归核验所有 `{ "zh", "en" }` 均非空，且全文件绝不包含 `originReferrer=kimi` 或 `项目任务书` 字样！
