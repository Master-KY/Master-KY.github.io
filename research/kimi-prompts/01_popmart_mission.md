# Kimi 3.1 Pro 作战指令 #01：泡泡玛特 (`9992.HK`) 消费心理学拆解、CPA 级财报挖数与 100% 双语数据包起草

> **给作者的使用说明**：
> - **如果你在网页端用 Kimi 3.1 Pro**：上传泡泡玛特（`09992`）近 3 年港交所年报 PDF，复制下方分割线 `---` 后的全部指令发给它，然后把生成的 4 个文件按指令里标明的 `cool01/...` 路径存好（或贴给我帮你存）。
> - **如果你在本地 IDE / CLI 里直接让 Kimi 3.1 Pro 读写工作区**：可以把年报 PDF 放进 `cool01/research/raw-notes/`，直接让它读取本指令文件 `cool01/research/kimi-prompts/01_popmart_mission.md` 并执行——我已经把**所有产出文件必须严格写入 `cool01/` 子目录**的精确路径写死在指令最前面了！

---

你好 Kimi！你现在是我的**港股消费行业首席研究员 + CPA 财务尽调（FDD）专家 + 数据架构工程师**。
我们正在工作区子目录 **`cool01/`** 下构建一个机构投研级的交互式 Web 项目 —— **《港美股估值、会计排雷 & 管理层兑现度工作台》**，首家 v1.0 样板间标的是 **泡泡玛特 Pop Mart (`9992.HK`)**，且整个网站必须支持**中/英文随时一键无缝切换（100% Bilingual Instant Toggle）**。

请基于泡泡玛特港交所官方年报 PDF（如遇近期业绩会指引，可辅以联网检索权威财报公告，**严禁编造任何数字**），一次性帮我高质量完成以下 **4 个目标文件**。

---

## 一、目录与全局铁律（必须 100% 遵守）

### 1. 文件落盘路径铁律（全部严格放在 `cool01/` 目录内！）
无论你是直接写入本地文件系统还是在对话框输出代码块，**所有文件必须严格归属于 `cool01/` 子目录，严禁把文件散落在外层根目录**：
1. 深度商业与排雷报告：`cool01/research/raw-notes/popmart_psychology_and_audit_report.md`
2. 泡泡玛特核心双语数据包：`cool01/data/companies/9992.HK.json`
3. 已上线公司目录索引：`cool01/data/companies.json`
4. Python 财报勾稽与双语完整性校验脚本：`cool01/research/scripts/validate_9992.py`

### 2. 100% 纯血双语切换铁律 (`{ "zh": "...", "en": "..." }`)
前端页面设有随时可点的 **`中文 | EN`** 切换按钮。因此，在 `9992.HK.json` 和 `companies.json` 中，**凡是会展示给用户看的文字字段（包括公司名、行业、心理学标题与解释、CPA 审计点评、高管姓名与职务、管理层承诺描述、目标值与实际值文本、年报页码出处 `source` 与 `citations`）**，**一律**必须写成 `{ "zh": "地道专业中文", "en": "Institutional Wall Street English" }` 双语对象！绝不允许切到英文模式时页面上还残留半句中文！

### 3. CPA 审计级可溯源与准则口径铁律
- 每一个财务数字、附注拆解和管理层目标，必须统一折算为**人民币百万元（`RMB_Million`，保留 1 位小数，百分比保留 1 位小数）**，并标明**精确年报页码出处**（如 `zh`: `"FY2024年报 附注21-存货 p.168"` / `en`: `"FY2024 Annual Report, Note 21 Inventories, p.168"`）。若年报未披露某细分项，填 `null` 并在点评说明原因，绝不猜测。
- 严格区分 **IFRS 法定口径** 与 **Non-IFRS 经调整口径**；特别还原零售连锁门店在 **IFRS 16（租赁准则）** 下的真实租金现金流出。

---

## 二、4 份交付物的具体规格说明

### 交付物 1：`cool01/research/raw-notes/popmart_psychology_and_audit_report.md`
用**行为经济学/消费心理学 × 财务会计勾稽**视角撰写深度底稿（附英文核心摘要 Executive Summary）：
1. **大众心理 Hack 机制如何转化为“财报印钞机指标”**：
   - **间歇性随机奖励（斯金纳箱 / Variable Ratio Reinforcement）**：常规款 + `1/144` 隐藏款概率如何刺激拆盒前多巴胺，转化为年报披露的**注册会员规模与近 50% 复购率**，从而压低获客销售费用率？
   - **口红效应与情绪价值轻奢定价权（Affordable Emotional Luxury）**：为什么塑料（PVC）与搪胶毛绒（如 Labubu / The Monsters）能摆脱传统玩具代工 25%~35% 的毛利束缚，跑出 **60%~70%+ 的奢侈品级毛利率**？港澳台及海外市场更高定价如何进一步拉升整体毛利率与经营杠杆？
   - **完形收集心理与品类扩圈（Gestalt Collection & IP Lifecycle Extension）**：从“端盒”冲动到毛绒、MEGA 珍藏、积木延展，如何在财报上打破“单一爆款 IP（如早期 Molly）过气即崩盘”的魔咒？请用近 3 年前五大 IP 收入及占比演变数据佐证。
2. **心理机制失灵时的 3 大会计报警器**：指出一旦消费者审美疲劳或海外热度退潮，资产负债表与现金流量表上哪 3 个附注指标会第一时间恶化。

---

### 交付物 2：`cool01/data/companies/9992.HK.json`
严格遵循以下 100% 双语 JSON Schema 输出完整、合法（可直接 `json.loads` 解析）的 JSON 文件：

```json
{
  "meta": {
    "schemaVersion": "1.0",
    "ticker": "9992.HK",
    "name": { "zh": "泡泡玛特", "en": "Pop Mart International Group" },
    "sector": { "zh": "可选消费 · IP 潮玩零售", "en": "Consumer Discretionary · IP Toy Retail" },
    "tagline": {
      "zh": "把多巴胺随机奖励与情绪价值做成 60%+ 毛利率的全球潮玩印钞机",
      "en": "Turning variable-reward dopamine and emotional value into a 60%+ gross margin global IP powerhouse"
    },
    "accountingStandard": "IFRS",
    "reportingCurrency": "RMB",
    "tradingCurrency": "HKD",
    "fxRateRmbToHkd": 1.08,
    "unit": "RMB_Million",
    "unitLabel": { "zh": "百万元人民币", "en": "RMB Million" },
    "fiscalYears": ["FY2022", "FY2023", "FY2024"],
    "latestMarketSnapshot": {
      "dilutedSharesMillion": 0.0,
      "referenceSharePriceHkd": 0.0,
      "source": {
        "zh": "填入最新年报摊薄总股本页码出处及基准股价日期说明",
        "en": "Exact annual report page citation for diluted shares and reference price date note"
      }
    }
  },
  "behavioralMoat": [
    {
      "id": "skinner_box",
      "title": {
        "zh": "间歇性随机奖励（斯金纳箱机制）",
        "en": "Variable Ratio Reinforcement (Skinner Box)"
      },
      "psychologyLogic": { "zh": "...", "en": "..." },
      "financialImpact": { "zh": "映射到财报哪项高指标（附具体数字）", "en": "..." },
      "source": { "zh": "年报章节与页码", "en": "Annual report section & page" }
    }
  ],
  "historicalFinancials": {
    "incomeStatement": {
      "revenueTotal": [],
      "revenueMainland": [],
      "revenueOverseasAndHKMT": [],
      "costOfSales": [],
      "grossProfit": [],
      "grossMarginPct": [],
      "grossMarginMainlandPct": [],
      "grossMarginOverseasPct": [],
      "sellingAndDistributionExp": [],
      "adminExp": [],
      "operatingProfitEBIT": [],
      "operatingMarginPct": [],
      "netProfitIFRS": [],
      "netProfitNonIFRS": [],
      "shareBasedCompensation": [],
      "depreciationPPE": [],
      "depreciationROUAssets_IFRS16": [],
      "amortizationIntangibles": []
    },
    "balanceSheet": {
      "cashAndEquivalents": [],
      "termDepositsAndShortTermInvestments": [],
      "tradeReceivables": [],
      "inventoryGross": [],
      "inventoryProvision": [],
      "inventoryNet": [],
      "rightOfUseAssets_IFRS16": [],
      "intangibleAssets": [],
      "tradePayables": [],
      "contractLiabilities": [],
      "bankBorrowingsTotal": [],
      "leaseLiabilitiesTotal_IFRS16": [],
      "totalEquity": []
    },
    "cashFlow": {
      "operatingCashFlow_IFRS": [],
      "capexPPE": [],
      "capexIntangibles": [],
      "leasePrincipalAndInterestPaid_IFRS16": [],
      "leaseAdjustedOCF": [],
      "freeCashFlow_LeaseAdjusted": [],
      "dividendsPaid": [],
      "shareBuybacks": []
    },
    "operationalKPIs": {
      "registeredMembersMillion": [],
      "memberRepeatPurchaseRatePct": [],
      "proprietaryAndExclusiveIPRevenuePct": [],
      "top1IPRevenuePct": [],
      "top5IPsRevenuePct": [],
      "mainlandRetailStores": [],
      "overseasRetailStores": []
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
      "id": "ifrs16_cash_quality",
      "name": {
        "zh": "经租赁还原后的现金流含金量 (Lease-Adj. OCF / NI)",
        "en": "Lease-Adjusted OCF / Net Income"
      },
      "formula": "(Operating Cash Flow - IFRS 16 Lease Principal & Interest Paid) / IFRS Net Profit",
      "unit": "x",
      "valuesByYear": [],
      "latestValue": 0.0,
      "thresholds": { "green": ">= 1.0x", "yellow": "0.7x - 1.0x", "red": "< 0.7x" },
      "status": "green | yellow | red",
      "cpaCommentary": {
        "zh": "专业审计视角解释：为什么必须扣回融资活动里的 IFRS 16 门店租金支出，以及扣完后的真实现金含金量结论",
        "en": "CPA forensic insight explaining IFRS 16 rent reclassification and true cash earnings quality"
      },
      "source": { "zh": "附注与现金流量表页码", "en": "Notes & Cash Flow Statement page citations" }
    }
  ],
  "managementCredibility": {
    "overallScorePct": 0.0,
    "verdict": {
      "zh": "管理层指引兑现风格总结",
      "en": "Executive summary of management guidance track record (Say-Do Ratio)"
    },
    "promises": [
      {
        "id": "p1",
        "dateOrReportMade": {
          "zh": "例如：2023年3月（FY2022业绩发布会 / 年报主席报告）",
          "en": "e.g., Mar 2023 (FY2022 Earnings Call / Chairman's Statement)"
        },
        "executive": {
          "zh": "王宁（董事长兼 CEO）",
          "en": "Wang Ning (Chairman & CEO)"
        },
        "category": { "zh": "海外扩张", "en": "Overseas Expansion" },
        "promiseStatement": {
          "zh": "管理层当年立下的具体量化目标原话或核心表述",
          "en": "Accurate English translation of management's quantitative target/guidance"
        },
        "targetPeriod": "FY2023 / FY2024",
        "targetMetric": {
          "zh": "例如：海外收入同比增长 >= 100%",
          "en": "e.g., Overseas revenue YoY growth >= 100%"
        },
        "actualResult": {
          "zh": "实际达成的财报精确数据",
          "en": "Exact delivered figure per audited annual report"
        },
        "achievementRatioPct": 0.0,
        "status": "exceeded | met | partial | missed",
        "sourcePromise": { "zh": "承诺出处与页码/日期", "en": "Guidance source & page/date" },
        "sourceActual": { "zh": "实际业绩验证年报页码", "en": "Verification annual report & page" }
      }
    ]
  },
  "dcfAssumptionsBase": {
    "projectionYears": 5,
    "revenueCagr5YrBasePct": 0.0,
    "mainlandGrowthBasePct": 0.0,
    "overseasGrowthBasePct": 0.0,
    "grossMarginTargetPct": 0.0,
    "ebitMarginTargetPct": 0.0,
    "effectiveTaxRatePct": 0.0,
    "capexPctOfRevenue": 0.0,
    "nwcChangePctOfRevenueDelta": 0.0,
    "waccBasePct": 0.0,
    "terminalGrowthPct": 3.0,
    "comparableMultiples": {
      "peers": ["Sanrio (8136.T)", "Bandai Namco (7832.T)", "Mattel (MAT)", "Hasbro (HAS)"],
      "targetPERange": [20, 30],
      "targetEvEbitdaRange": [12, 18]
    },
    "rationale": { "zh": "基准估值假设取值依据简述", "en": "Rationale for base-case DCF parameters" }
  }
}
```

- **`forensicChecks` 必须完整包含 6 大 CPA 排雷指标**：
  1. `ifrs16_cash_quality`：经 IFRS 16 门店租金还原后的真实现金流含金量 `(OCF - 租赁本息偿付) / 净利润`；
  2. `inventory_divergence_and_provision`：存货增速 vs. 营收增速背离度、存货周转天数（DIO）及存货跌价拨备计提率（`Provision / Gross Inventory`）；
  3. `ip_concentration_risk`：Top 1 爆款 IP 收入占比及 Top 5 IP 集中度演变（单一 IP 过气脆弱性检测）；
  4. `non_ifrs_sbc_gap`：Non-IFRS 经调整净利润与 IFRS 法定净利润差异率及股份支付薪酬（SBC）占比；
  5. `ar_channel_stuffing_check`：贸易应收款项增速 vs. 批发/海外渠道收入增速及周转天数（DSO，排查向经销商压货冲业绩隐患）；
  6. `lease_leverage_rigidity`：IFRS 16 租赁负债总额 vs. 年度 EBIT 倍数（衡量全球核心商圈签长租开大店的刚性固定成本风险）。
- **`managementCredibility.promises` 必须挖掘至少 5 条**过去 2–3 年管理层公开立下的量化或节点明确承诺，逐条对照实际年报业绩打分。

---

### 交付物 3：`cool01/data/companies.json`
创建公司目录索引文件（支持前端多公司扩展架构与中英双语切换）：

```json
{
  "defaultTicker": "9992.HK",
  "companies": [
    {
      "ticker": "9992.HK",
      "name": { "zh": "泡泡玛特", "en": "Pop Mart" },
      "sector": { "zh": "可选消费 · IP 潮玩", "en": "Consumer · IP Toys" },
      "market": "HKEX",
      "dataPath": "../data/companies/9992.HK.json",
      "status": "live"
    }
  ]
}
```

---

### 交付物 4：`cool01/research/scripts/validate_9992.py`
仅使用 Python 标准库（`json`, `math`, `pathlib`）编写自动化审计体检脚本，默认通过相对路径读取 `cool01/data/companies/9992.HK.json`（使用 `Path(__file__).resolve().parents[2] / "data" / "companies" / "9992.HK.json"` 确保从任意目录运行都能精准定位 `cool01` 下的数据文件！），自动执行以下 4 项检查并打印终端《CPA 数据与双语完整性体检报告》：
1. **时间序列对齐检查**：所有历史年份数组长度是否与 `meta.fiscalYears` 严格一致；
2. **会计恒等与勾稽校验**：
   - `内地收入 + 港澳台及海外收入 ≈ 总营收`
   - `总营收 - 销售成本 ≈ 毛利`
   - `存货原值 - 存货跌价准备 ≈ 存货净值`
   - `经营现金流 (OCF) - IFRS 16 租赁本息偿付 ≈ 经租赁还原 OCF`
3. **排雷指标独立复算**：用原始报表数字独立复算 6 大排雷指标，核对与 `forensicChecks` 中填入值的误差；
4. **100% 中英双语完整性检查（防漏翻审计）**：递归扫描所有 `{ "zh": ..., "en": ... }` 双语对象，确保没有任何一个 `zh` 或 `en` 为空字符串或缺失！
