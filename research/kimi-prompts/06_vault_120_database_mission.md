# Kimi 3.1 Pro 作战指令 #06：主站系列 02《价值投资百企数据库 (`/vault/`)》—— 120→300+ 家可扩展 Python+SQLite 财报清洗管线、三页签交互工作站与自动化验收

> **给作者（Hugh）的使用说明**：
> 1. **本地 IDE / CLI Agent 模式（最省事推荐）**：开一个**全新的 Kimi 3.1 Pro 窗口**，工作目录指向 `C:\Dev\Master-KY.github.io`，直接发一句：
>    `请完整阅读并严格执行 C:\Dev\Master-KY.github.io\research\kimi-prompts\06_vault_120_database_mission.md 中的全部交付物与自动化校验。`
> 2. **网页版 Kimi 对话模式**：把本文件第一条分割线 `---` 以下的全部内容复制给 Kimi，并把已为你预置好的 3 个底座文件（`vault/pipeline/universe.json`、`vault/sql/schema.sql`、`vault/sql/views.sql`）以及参考文件（`index.html`、`assets/js/ui/i18n.js`、`tools/index.html`）一并拖进对话框。
> 3. **Kimi 跑完后如何验收**：开一个**全新的 Antigravity 窗口**（`Cool Stuff` 项目现已自动挂载 `Cool Stuff/` 与 `C:\Dev\`），直接说：
>    `Kimi 已完成 /vault/ 百企数据库开发，请按 AGENTS.md 进行 CPA 级跨市场数据审计、跑通全套 12 项体检并完成上线验收（同步更新 KNOWLEDGE_GAPS.md）。`

---

你好 Kimi！你现在担任本项目的**首席金融数据工程师（Python + SQL）与全栈交互架构师**。

我们正在本地物理盘公开仓库 **`C:\Dev\Master-KY.github.io`**（线上站点 `https://master-ky.github.io/`，纯原生 HTML/CSS/ES Modules 零构建架构，本机环境为 Windows + Python 3.12 + 内置 `sqlite3 3.45.1`）中，正式建设并上线主站 **系列 02：《价值投资百企数据库》（路径 `/vault/`）**。

本项目将原规划的数据清洗库与第二代价值投资（巴菲特/芒格式）长期复利观察台**彻底合二为一**：
- **当前首批目标**：清洗并入库 **`vault/pipeline/universe.json` 中已锁定的 120 家高流动性美股（70 家）+ 港股（50 家）** 连续 **3–4 个完整经审计财年**的核心财务数据；
- **弹性扩容硬要求（120 → 200 → 300+ 家）**：不论是后端的 Python 增量缓存采集管线、SQLite 窗口函数视图，还是前端的检索/筛选/分页渲染，都**必须原生支持未来随时往 `universe.json` 追加到 200 家、300 家甚至 500 家公司而零代码重构、零页面卡顿**！

请严格遵守以下全部物理隔离红线、跨市场会计防坑法则、数据协议与视觉规范，一次性高质量完成全部交付并跑通自动化测试。

---

## 一、物理隔离与合规最高铁律（违反任意一条直接返工）

### 1. 严禁触碰的只读文件（Read-Only）
- **绝对严禁修改 `.github/workflows/deploy-pages.yml`！**
  - **工程隔离铁律**：百企 Python/SQL 清洗管线**仅在本地运行**（生成静态 `vault/data/vault_dataset.json` 与 `vault/data/vault_clean.csv` 提交入库），**严禁塞入现有的每小时 `deploy-pages.yml` 行情定时任务**！
- **严禁修改** `data/companies/*.json`、`data/companies.json`、`data/market-pulse.json`、`scripts/fetch_market_pulse.py`；
- **严禁修改** `assets/js/engines/dcf.js`、`forensics.js`、`credibility.js`、`tools.js` 以及 `assets/js/ui/market-pulse.js`、`assets/js/ui/workbench.js`、`assets/js/ui/tools-page.js`；
- **严禁修改** `workbench/`、`tools/`、`game/` 目录下的任何文件；
- **隐私红线**：`C:\Dev\Master-KY.github.io` 是 **Public 公开仓库**，严禁把任何 `.sqlite` / `.db` 二进制文件、`raw_cache/` 原始抓取缓存、PDF 或云盘私密 `.md` 提交到仓库（`.gitignore` 已配置好忽略规则，请保持遵守）。

### 2. 已为你预置好的 3 个架构底座文件（直接复用，勿破坏契约）
总架构师已在仓库内为你建好并通过了 SQLite 3.45 实机校验：
1. `vault/pipeline/universe.json` —— 首批 **120 家（70 US + 50 HKEX）** 完整标的清单，含 `ticker`、`yfinanceSymbol`、中英名称、6 大赛道 `sectorCode`、会计准则 `accountingStd`、**财报币种 `reportingCurrency`**、**交易币种 `tradingCurrency`**、**会计制度分轨 `accountingRegime` (`NON_FIN` / `BANK` / `INSURER`)**、7 家精审旗舰标记 `hasDeepDive` 及扩容批次 `batchTier`。
2. `vault/sql/schema.sql` —— 标准 SQLite 3.45 建表 DDL（`dim_companies`、`fact_annual_financials`、`market_valuation_snapshots`、`etl_quality_audit` 及复合索引）。
3. `vault/sql/views.sql` —— 3 个核心 SQL 窗口函数视图（`vw_tab1_profit_power`、`vw_tab2_health_capital`、`vw_tab3_compounder_seed`）。*（注：如在实战中有微调需要，只能在保留全部现有列名契约的前提下扩充，严禁删减核心窗口函数 `RANK() OVER`、`PERCENT_RANK() OVER`、`FIRST_VALUE() OVER`、`LAG() OVER`。）*

### 3. 对外文案两条绝对红线
1. **零内部代号**：所有 HTML、JSON、JS、SQL 注释与界面文案中，**严禁出现 `cool01`、`cool02`、`cool03`、`cool04` 等内部项目代号**（注意：`localStorage` 的既有语言键 `"cool01-language"` 仅存在于底层 `i18n.js` 内部通信中，UI 文本绝不可露出 `Cool 02/03` 字样！）。
2. **不冒充执业 CPA**：界面提示统一使用「财报排雷」「会计口径清洗」「大白话财务提示」，严禁出现容易让访客误以为作者本人已是持牌执业 CPA 的措辞。

---

## 二、本次必须交付的文件清单（共 9 个新建文件 + 2 个首页轻量接线）

### A. 新建文件（全部位于 `C:\Dev\Master-KY.github.io\` 内）
1. `vault/pipeline/build_vault.py` —— **支持 120→300+ 家增量缓存扩容的本地 Python 3.12 + SQLite 清洗管线**
2. `vault/data/vault_dataset.json` —— 由 SQLite 三大视图导出的前端静态数据包（紧凑无冗余，120 家体积控制在 `< 450 KB`，严禁含 `NaN` / `Infinity`）
3. `vault/data/vault_clean.csv` —— 供访客与面试官一键下载核验的 UTF-8（带 BOM 或标准 UTF-8）干净跨年财务宽表
4. `vault/locales.json` —— `/vault/` 专属双语字典（含 `zh` 与 `en` 两个顶层对象，100% 键对称；通过 `loadLocaleBundle("./locales.json")` 自动生成地道港繁 `tc`，避免膨胀全站 `i18n.js`！）
5. `vault/js/vault-engine.js` —— **零 DOM 依赖**的纯逻辑与复利计算引擎（筛选、排序、分页切片、5–10 年巴菲特式长期复利与回购缩股回报拆解）
6. `vault/js/vault-page.js` —— `/vault/` 页面交互主控制器（三页签路由 `#profit` / `#capital` / `#sandbox`、即时搜索、赛道/市场/复利机器筛选、分页器、币种切换、SQL 车间代码高亮展示、CSV 导出）
7. `vault/vault.css` —— 延续全站 FT 编辑部暖白 + 工程蓝图数据舱质感的响应式样式表（含桌面宽屏大表与 `< 900px` 手机端横向滑动固定首列/紧凑卡片适配）
8. `vault/index.html` —— 独立子页面 `系列 02：《价值投资百企数据库》`
9. `research/scripts/validate_vault.py` —— **仅依赖 Python 3.12 标准库**的独立自动化体检脚本（第 12 套全站必跑体检！）

### B. 对现有首页的手术刀级接线（仅限以下 2 个文件，严禁误伤已有功能）
1. `index.html`：
   - 首屏 `2×2` 快捷矩阵第 2 格（`.hero-series-tile--s2`）：`href` 由 `"#hall-vault"` 升级为 `"./vault/"`，角标箭头改为 `↗`；
   - 首屏下方胶囊栏 `#cool-labs-entry`：**彻底消除外部空占位！** 去掉 `hero-lab-pill--reserved` 与 `data-open-modal="labs"`，改为真实直链 `<a id="cool-labs-entry" class="hero-lab-pill" href="./vault/#capital" data-i18n="coolLabsBtn">长期复利与资本配置榜 ↗</a>`；
   - `02` 展厅（`#hall-vault`）：右上角按钮与底部链接去掉 `data-open-modal="s3"`，全部改为真实跳转 `<a class="hall-header-link" href="./vault/" data-i18n="h2ModalBtn">进入百企完整数据库 ↗</a>` 与 `<a class="vault-blueprint-link" href="./vault/#sandbox" data-i18n="s3Btn">进入长期复利沙盘 & SQL 车间 ↗</a>`（保留首页 `02` 展厅原有的 Top 5 单屏交互预览台不动，让首页依然精致紧凑！）。
2. `assets/js/ui/i18n.js`：
   - **严禁删除或重命名任何既有键！严格保持 2 空格缩进与 `messages.zh` / `messages.en` 100% 键对称**（否则 `research/scripts/test_tools.py` 静态扫描会报错！）；
   - 仅就地更新 `quick02Tag`（`"系列 02 · 已上线"` / `"Series 02 · Live"`）、`coolLabsBtn`（`"长期复利与资本配置榜 ↗"` / `"Compounders & Capital Allocation ↗"`）、`h2Status`（`"120 企跨市场清洗已上线 · SQL 驱动"` / `"120 Equities Live · Python + SQL"`）、`h2ModalBtn`（`"进入百企完整数据库 ↗"` / `"Open Full 120-Company Database ↗"`）、`s3Btn`（`"进入长期复利沙盘 & SQL 车间 ↗"` / `"Open Compounder Sandbox & SQL Lab ↗"`）、`vPreviewFootNote`（更新为已上线 120 家港/美股完整库提示）。

---

## 三、数据工程与 CPA 跨市场财报清洗铁律（`build_vault.py` 核心防坑指南）

本机已安装 Python 3.12（若本机尚未装 `yfinance`，你可在本地终端先执行一次 `python -m pip install yfinance`）。在编写并实际运行 `vault/pipeline/build_vault.py` 生成真实数据时，**必须死守以下 6 条金融会计清洗铁律**：

### 1. 增量缓存与 120 → 300+ 家平滑扩容机制
- 每个 `ticker` 从网络拉取到的原始年度三表与市值快照，先按单文件缓存至 `vault/pipeline/raw_cache/<ticker>.json`（已被 `.gitignore` 忽略）。
- 支持命令行参数：
  - `python vault/pipeline/build_vault.py`（默认增量模式：若 `raw_cache/<ticker>.json` 已存在且有效则直接读本地缓存秒级重建 SQLite，仅对缺失标的发起网络请求）；
  - `--refresh`（强制全量重抓）与 `--tickers AAPL.US,0700.HK`（指定单点重抓）；
  - `--max-tier N`（默认加载全部 `batchTier`，未来扩到 200 / 300 家时只需往 `universe.json` 追加 `batchTier: 2` 或 `3` 的公司并重跑即可！）；
- 网络请求须带礼貌限速（如每次间隔 `0.2–0.3s`）与最多 3 次退避重试。

### 2. 七大旗舰「手工审计金标准」最高优先级覆盖（100% 零口径打架！）
- 对于 `hasDeepDive == true` 的 7 家已上线旗舰公司（`9992.HK`、`AAPL.US`、`0005.HK`、`6862.HK`、`1299.HK`、`0700.HK`、`NVDA.US`），`build_vault.py` **必须优先读取 `data/companies/<ticker>.json` 中经逐页审计的 3 年财务原数**（补充最新市值快照即可），将 `data_source` 标记为 `'AUDITED_WORKBENCH'`，`quality_grade` 标记为 `'GOLD_AUDITED'`！
- 这样任何面试官从 `/vault/` 点击这 7 家公司跳进 `/workbench/` 时，收入、净利润、毛利率、净现金 100% 严丝合缝！

### 3. ⚠️ 头号大坑预警：财报币种 (`reportingCurrency`) vs. 交易币种 (`tradingCurrency`) 严禁混用！
跨市场批量清洗最容易犯的低级致命错误就是搞错币种汇率：
- **港股中概与蓝筹**：`0700.HK`、`9988.HK`、`3690.HK`、`1211.HK`、`9633.HK`、`1398.HK` 等股票在港交所用 **`HKD` 交易**（股价与总市值是 `HKD`），但它们的**财务报表是 `RMB`（人民币）**！而 `0005.HK`、`1299.HK`、`9987.HK`、`0669.HK`、`0992.HK`、`0981.HK` 在港交所交易，**财报却是 `USD`（美元）**！
- **美股跨国 ADR**：`TSM.US`（台积电）股价市值是 `USD`，但 `yfinance` 返回的三表原数是 **`TWD`（新台币，1 USD ≈ 31.8 TWD）**！`ASML.US` 与 `SPOT.US` 三表原数是 **`EUR`（欧元，1 USD ≈ 0.92 EUR）**！
- **强制防呆校验**：
  1. 优先读取 `yfinance` `ticker_obj.info.get("financialCurrency")` 并与 `universe.json` 的 `reportingCurrency` 交叉核对；转换三表金额为 `USD mn` 时，**必须除以【财报币种】对美元汇率 `fx_to_usd[financial_currency]`**！
  2. 转换 `market_cap` 为 `market_cap_usd_mn` 时，必须按 `info.get("currency")` / `tradingCurrency` 的汇率折算！
  3. **量级常识断言**：清洗后全库任一公司的单年 `revenue_usd_mn` 必须落在合理商业区间（例如 `100 <= revenue_usd_mn <= 900,000`，即 1 亿美元至 9,000 亿美元之间；绝不允许把台积电新台币当美元算成 2.8 万亿美元营收！）。
- 参考基准汇率字典（亦可结合 `data/market-pulse.json` 的 `fxRatesToUsd`）：
  `{"USD": 1.0, "HKD": 7.78, "RMB": 7.24, "CNY": 7.24, "EUR": 0.92, "TWD": 32.0, "JPY": 152.0, "GBP": 0.79}`。

### 4. 单位统一（百万 `Million`）与现金流正负号规范
- `yfinance` 原始报表单位为「元（Raw 1）」，入库 `fact_annual_financials` 时统一除以 `1_000_000.0`（保留 1–2 位小数），总股数 `diluted_shares_mn` 同样统一为「百万股（Millions）」（注意统一拆股后口径，若某年缺失稀释股数可用 `Basic Average Shares` 或期末 `Ordinary Shares Number` 补齐，确保同一公司跨年股数可比，无假拆股跳变！）。
- **分红与回购符号**：`yfinance` 现金流量表中的 `Cash Dividends Paid`、`Repurchase Of Capital Stock`、`Capital Expenditure` 通常为**负数**（现金流出）。入库时：
  - `capex_native_mn = abs(raw_capex) / 1e6`（取非负正数）；
  - `dividends_paid_native_mn = abs(raw_dividends) / 1e6`（若无派息记 `0.0`）；
  - `buybacks_native_mn = abs(raw_buybacks) / 1e6`（若只有净发股无回购记 `0.0`）；
  - `fcf_native_mn = ocf_native_mn - capex_native_mn`（实体企业）。

### 5. `NON_FIN`（实体企业）vs. `BANK` / `INSURER`（金融机构）严格分轨
- 当 `accounting_regime IN ('BANK', 'INSURER')` 时：
  - `gross_profit_native_mn`、`gross_profit_usd_mn`、`gross_margin_pct`、`net_cash_native_mn`、`net_cash_usd_mn`、`roic_pct`、`ocf_to_ni_ratio` **一律设为 `NULL`**（严禁拿银行利息差硬充商品毛利，也严禁把客户存款/同业负债算成普通企业净负债！）；
  - 金融机构核心回报看 `roe_pct`（归母净利润 ÷ 股东权益 × 100）。
- 当 `accounting_regime == 'NON_FIN'` 时：
  - `net_cash_native_mn = cash_and_st_native_mn - total_debt_native_mn`（其中 `cash_and_st` 取 `Cash Cash Equivalents And Short Term Investments`，`total_debt` 取 `Total Debt` 含租赁负债）；
  - `roic_pct`：用透明稳健口径 `NOPAT / Invested_Capital * 100`（其中 `NOPAT = operating_income * (1 - effective_tax_rate)`，有效税率限制在 `[10%, 30%]` 合理区间；`Invested_Capital = MAX(total_equity + total_debt - cash_and_st, total_equity * 0.25)` 防止超额净现金轻资产公司分母趋近零或负数导致 ROIC 爆出荒谬极值，同时将 `roic_pct` 合理封顶截断在 `[-50%, 120%]` 并在 tooltip 说明！）；
  - `ocf_to_ni_ratio = ocf_native_mn / net_income_native_mn`（仅当 `net_income_native_mn > 0` 时计算；亏损年设为 `NULL`）。

### 6. 透明可解释的年度财务健康分 `health_score`（0–100 分）
严禁黑盒拍脑袋，必须按确定性公式逐年算出（这样 SQL 视图才能对比连续 3–4 年健康分是上升 `▲` 还是恶化 `▼`！）：
- **实体企业 (`NON_FIN`) = 资产安全垫 (40 分) + 真实现金含金量 (35 分) + 盈利与资本回报 (25 分)**：
  1. *资产安全垫 (0–40)*：`net_cash >= 0` 基础得 32 分（若 `net_cash / total_equity >= 0.2` 满 40 分）；若为净负债，按 `abs(net_cash) / MAX(ocf, 1)` 偿债年限阶梯给 8–28 分；资不抵债但靠巨额回购导致负权益（如麦当劳/星巴克/苹果高回购情形）且 `ocf > 0` 时按 `OCF / Total Debt` 给 22–30 分，不误判为破产！
  2. *现金含金量 (0–35)*：`ocf > 0` 且 `fcf > 0` 基础 20 分；`ocf_to_ni_ratio >= 1.1` 拿 33–35 分，`0.85–1.1` 拿 25–32 分，`< 0.85` 拿 12–22 分，`ocf <= 0` 拿 0–8 分。
  3. *盈利与资本回报 (0–25)*：按 `COALESCE(roic_pct, roe_pct)` 与 `operating_margin_pct` 线性映射（回报率 ≥ 20% 拿 21–25 分，10%–20% 拿 13–20 分，正盈利 <10% 拿 6–12 分，亏损 0–5 分）。
- **银行与保险 (`BANK` / `INSURER`) = 盈利韧性 (40 分) + ROE 回报效率 (35 分) + 股东分红回购持续性 (25 分)**。

---

## 四、`vault/data/vault_dataset.json` 输出协议与前端三页签架构

### 1. 静态数据包 `vault/data/vault_dataset.json` 结构
由 `build_vault.py` 在执行完 `schema.sql` + `views.sql` 后，直接 `SELECT *` 读取三大 SQL 视图与公司年度轨迹导出：
```json
{
  "schemaVersion": "1.0",
  "generatedAtUtc": "2026-12-18T00:00:00Z",
  "companyCount": 120,
  "marketBreakdown": { "US": 70, "HKEX": 50 },
  "fiscalYearSpan": [2022, 2025],
  "fxRatesToUsd": { "USD": 1.0, "HKD": 7.78, "RMB": 7.24, "EUR": 0.92, "TWD": 32.0 },
  "sectors": [ ... ],
  "sqlViewsSource": {
    "tab1": "-- 从 vault/sql/views.sql 原样读取的 vw_tab1_profit_power SQL 源码字符串",
    "tab2": "-- 从 vault/sql/views.sql 原样读取的 vw_tab2_health_capital SQL 源码字符串",
    "tab3": "-- 从 vault/sql/views.sql 原样读取的 vw_tab3_compounder_seed SQL 源码字符串"
  },
  "tab1ProfitPower": [ /* vw_tab1_profit_power 全量行 */ ],
  "tab2HealthCapital": [ /* vw_tab2_health_capital 全量行，附每家公司 3-4 年简要轨迹 series: [{fy, revUsdMn, niUsdMn, healthScore, sharesMn}] */ ],
  "tab3CompounderSeeds": [ /* vw_tab3_compounder_seed 全量行 */ ]
}
```

### 2. `/vault/index.html` 三页签交互与 120 → 300+ 家高性能体验设计
顶栏与全站 `/tools/index.html` 保持一致（左侧 `HKYHUGH ← 返回作品收藏夹`、中间 `SERIES 02 · 价值投资百企数据库`、右侧 `口袋工具箱 ↗` + `Email` + `LinkedIn` + `简 | 繁 | ENG` 三语切换按钮）。

#### 全局检索与高扩展性筛选栏（适配未来 300+ 家不卡顿、页面不失衡！）
- **即时搜索框**：支持按股票代码（如 `0700`、`NVDA`）、中文名、英文名毫秒级过滤；
- **市场切换胶囊**：`全部 (120)` | `美股 US (70)` | `港股 HKEX (50)`（数字随实际加载数据集动态渲染，严禁写死 120！）；
- **6 大赛道筛选胶囊**：全部赛道 + 6 大行业胶囊（带动态计数）；
- **一键筛选开关**：`🏆 只看巴菲特式复利候选`（过滤 `is_buffett_compounder == 1`）+ **金额口径切换**（`统一美元 USD mn` / `原财报币种对照`）；
- **分页与每页行数控制器**：默认每页展示 **`25` 行**（可选 `25 / 50 / 100 / 全部`），配页码跳转与“当前显示第 X–Y 家 / 共 N 家”。**这样哪怕以后扩充到 300 家公司，首屏表格高度依然清爽克制、DOM 永远丝滑 60fps！**

#### 三大核心页签（支持 `#profit`、`#capital`、`#sandbox` URL Hash 直链切换）
1. **Tab 1 · 💰 赚钱实力榜 (`#profit`)**：
   - 展示字段：当前筛选排名 / 赛道内排名徽章（如 `科技 #1`）、公司名称与代码（`has_deep_dive == 1` 的 7 家带金色/墨红 `深度底稿 ↗` 徽章直连 `../workbench/?ticker=...`）、最新财年纯利润（美元百万，小字附原币种）、毛利率（金融股优雅显示 `— (金融制度)` 绝不留空白或 `NaN%`！）、净利率 / 核心回报率（ROIC 或 ROE）、**真实现金含金量 `OCF / Net Income`**（配清晰状态标签：`≥1.1x 现金奶牛` / `0.85–1.1x 稳健` / `<0.85x 留意应收账期`）。
   - 支持点击列头按纯利润、毛利率、净利率、核心回报、现金含金量升/降序排列。
2. **Tab 2 · 🛡️ 多年健康度 & 资本配置榜 (`#capital`)** *(吸收原长期复利观察站全部精华)*：
   - 展示字段：排名、公司与制度标签、**连续 3–4 年财务健康分演变轨迹**（如 `84 → 87 → 89` + `▲ +5.0 底子变厚` / `▼ 走弱` 迷你可视化点阵条）、**净现金安全垫**（正数为净现金绿标，负数为净负债，金融股标注 `金融资本口径`）、**3 年均值 ROIC / ROE**、**3–4 年累计总股数变化率**（负值如 `-6.6%` 高亮标注 `真注销缩股`，正值标注 `发股稀释`）、**多年累计分红+回购总额（USD mn）及占净利润比重**。
3. **Tab 3 · 🌱 长期复利沙盘 & SQL 车间 (`#sandbox`)**：
   - **上半区 · 交互式巴菲特长期复利推演器（由零 DOM 的 `vault/js/vault-engine.js` 驱动）**：
     - 顶部带可搜索选股下拉框：从库内任意挑选一家公司（默认预选 `AAPL.US` 或 `0700.HK`），一键载入该公司的真实基准纯利润/FCF、当前参考市盈率 `P/E`、历史年均回购缩股率与股息率；
     - 5 个直观交互滑块：
       1) **推演年限 $T$**：`5 年` — `10 年`（步长 1 年）
       2) **年均业务利润增速 $g$**：`-5%` — `+30%`
       3) **每年净回购注销缩股率 $r_{\text{shrink}}$**：`-3%`（发股稀释）— `+8%`（大额回购注销）
       4) **每年现金分红收益率 $y_{\text{div}}$**：`0%` — `10%`
       5) **期末退出估值倍数 $\text{Exit P/E}$**：`8x` — `45x`
     - **纯数学引擎公式（写入 `vault-engine.js` 并导出 `simulateCompounder()` 供 Python 测试脚本独立校验！）**：
       - 期末总股数比例：$\text{shareRatio}_T = (1 - r_{\text{shrink}})^T$（限制 $r_{\text{shrink}} < 0.5$）
       - 期末总利润倍数：$\text{profitRatio}_T = (1 + g)^T$
       - 期末每股盈利（EPS）倍数：$\text{epsRatio}_T = \frac{\text{profitRatio}_T}{\text{shareRatio}_T}$
       - 期末股价倍数（不含息）：$\text{priceRatio}_T = \text{epsRatio}_T \times \frac{\text{exitPe}}{\text{entryPe}}$
       - 累计分红回报倍数近似（按每年基于当年盈利/市值的简单现金分红累计，不假设免税复投以保持审慎透明，或提供清晰公式说明）：$\text{cumDivRatio}_T = \sum_{t=1}^{T} y_{\text{div}} \times (1 + g)^{t-1}$
       - 期末总价值倍数：$\text{totalValueMultiple} = \text{priceRatio}_T + \text{cumDivRatio}_T$
       - 预期年化总回报率：$\text{totalReturnCagrPct} = (\text{totalValueMultiple}^{1/T} - 1) \times 100$
       - 同时清晰拆解四大回报驱动力条形图：**① 业务增长赚的钱、② 回购注销把饼分厚赚的钱、③ 历年现金分红落袋、④ 估值倍数变化（拔估值/杀估值）**！
   - **下半区 · 公开 SQL 窗口函数车间 & 干净数据集下载**：
     - Tab 切换检视 `vw_tab1_profit_power`、`vw_tab2_health_capital`、`vw_tab3_compounder_seed` 三段真实 SQL 源码 + Python 清洗质检摘要（入库总家数、审计金标准覆盖家数、总财年行数）+ **`⬇ 下载完整清洗后 CSV 数据集 (vault_clean.csv)`** 按钮！

#### 内置「人话财务与 SQL 原理提示」（强制教学准则）
每个页签顶部或指标表头旁，内置简洁可折叠的 **「💡 大白话看门道」** 卡片（用零基础都能秒懂的大白话解释：① 为什么要看 `OCF ÷ 净利润` 防纸面富贵；② 为什么“回购注销让总股数变少”就像披萨切更少块、每块自动变大；③ 为什么银行不能和奶茶店比毛利率；④ SQL 里的 `RANK() OVER (PARTITION BY ...)` 和 `LAG()` 到底在干嘛）。

---

## 五、第 12 套自动化体检脚本（`research/scripts/validate_vault.py`）验收标准

请使用 **100% Python 3.12 标准库** 编写 `research/scripts/validate_vault.py`，必须覆盖并 `PASS` 以下全部断言：
1. **标的池规模与扩展性契约**：`vault_dataset.json` 中的入库公司数 `>= 115`（目标 120 家全覆盖，若极个别港/美股上游财报接口确实停牌/缺表须在日志明确列出，有效率必须 `>= 96%`），美股与港股双市场均具备充足样本，且每家入库公司至少包含 `>= 3` 个连续年度财报记录；
2. **零脏数据与量级常识守卫**：所有必填数值均为有限实数（无 `NaN` / `Infinity` / 字符串数字混用）；每家公司 `100 <= revenue_usd_mn <= 1_000_000`（彻底拦截台积电/港股中概币种未折算 Bug！）；`0 <= health_score <= 100`；`dividends_paid_usd_mn >= 0` 且 `buybacks_usd_mn >= 0`；
3. **金融 vs 实体分轨纪律**：所有 `BANK` / `INSURER` 公司的 `gross_margin_pct` 与 `net_cash_usd_mn` 必须为 `None`/`null`，绝不伪造金融毛利率；
4. **7 大旗舰金标准一致性**：`9992.HK`、`AAPL.US`、`0005.HK`、`6862.HK`、`1299.HK`、`0700.HK`、`NVDA.US` 全部在库，`has_deep_dive == 1`，且最新财年原币种营收与 `data/companies/<ticker>.json` 误差 `< 0.1%`；
5. **SQLite 3.45 内存重放一致性**：测试脚本在内存 `sqlite3.connect(":memory:")` 中真实加载 `vault/sql/schema.sql` 与 `vault/sql/views.sql` 并灌入样本数据执行三大视图查询，验证 SQL 语法与窗口函数 100% 合法可执行；
6. **CSV 导出文件核验**：`vault/data/vault_clean.csv` 存在、非空、行数 `>= 350` 行年度记录，表头齐全；
7. **复利引擎数学向量独立校验**：校验 `vault/js/vault-engine.js` 零 DOM 依赖（不含 `document`/`window`）且导出 `simulateCompounder`，并用 Python 独立复算参考向量核对公式；
8. **三语分包与零内部代号扫描**：校验 `vault/locales.json` 中 `zh` 与 `en` 键集合 100% 对称且无空字符串；扫描 `vault/index.html`、`vault/locales.json`、`vault/js/*.js` 确认 **0 处 UI 露出 `cool01 / cool02 / cool03 / cool04` 内部代号**！

### 交付前必跑全套 12 项回归清单（必须 12/12 全部 PASS！）
在本地 `C:\Dev\Master-KY.github.io` 根目录下依次运行并确认退出码全为 `0`：
1. `python research/scripts/validate_9992.py`
2. `python research/scripts/validate_aapl.py`
3. `python research/scripts/validate_hsbc.py`
4. `python research/scripts/validate_haidilao.py`
5. `python research/scripts/validate_aia.py`
6. `python research/scripts/validate_tencent.py`
7. `python research/scripts/validate_nvda.py`
8. `python research/scripts/test_tools.py`
9. `python research/scripts/test_cross_industry.py`
10. `python game/scripts/validate_game.py`
11. `python game/scripts/test_game_frontend.py`
12. `python research/scripts/validate_vault.py`

全部跑通后，请输出简洁交付报告（列出入库总家数、总财年记录数、`vault_dataset.json` 文件体积、Top 5 赚钱实力与 Top 5 多年健康复利代表，以及 12 套体检结果）。现在开始执行！
