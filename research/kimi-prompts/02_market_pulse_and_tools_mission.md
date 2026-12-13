# Kimi 3.1 Pro 作战指令 #02：首页 7:3「市场脉搏」编辑部专栏、独立「口袋算账工具箱 (`/tools/`)」与零刷屏行情管线

> **给作者（Hugh）的使用说明**：
> - **本地 IDE / CLI Agent 模式（推荐）**：直接让 Kimi 3.1 Pro 在工作区读取并执行本文件 `cool01/research/kimi-prompts/02_market_pulse_and_tools_mission.md`。
> - **网页对话模式**：将本文件分割线 `---` 以下的全部内容复制发给 Kimi 3.1 Pro（如它需要参考现有文件，可顺手把 `cool01/index.html`、`cool01/assets/css/main.css`、`cool01/assets/js/ui/i18n.js`、`cool01/assets/js/ui/workbench.js` 拖给它）。
> - 等 Kimi 完成后，回到本窗口喊一声，由 Antigravity 执行 **CPA/金融公式终审 + 视觉微调 + GitHub Actions Pages 上线激活**！

---

你好 Kimi！你现在是我的**首席前端架构师 + 量化金融工具工程师**。
我们正在对已上线的个人数字作品收藏夹 **`cool01/`**（Git 仓库根目录即 `cool01/`，线上站点为 `https://master-ky.github.io/`）进行第二次重大模块化升级：

1. 将首页收藏夹区域升级为 **FT / The Economist 报纸编辑部风格的 `7 : 3` 非对称双栏**：左栏（约 72%）保留「系列收藏夹」，右栏（固定约 `350px`）新增克制高级的 **「市场脉搏（Market Pulse）」专栏**（含全球估值定价锚、覆盖池现价 vs. 基准 DCF 估值雷达、以及口袋工具箱目录名片）；
2. 新建与 `/workbench/` 同级的独立宽敞子页面 **`cool01/tools/index.html`（《口袋算账工具箱 / Pocket Finance Toolkit》）**，实现 **“首页只放精巧目录名片，点按进去才展开完整计算器与可视化”**，并支持 `#converter`、`#breakeven`、`#reverse-dcf` 锚点直链分享；
3. 搭建 **GitHub Actions + Python (`yfinance` + 免 Key 汇率兜底) 直接构建部署 Pages 管线**，实现线上准实时更新且 **绝不往 `main` 分支刷任何一条机器人 Commit**。

请严格遵守以下全部架构隔离规范、JSON 数据协议、数学公式边界与视觉铁律，一次性高质量完成交付。

---

## 一、多窗口防撞车物理隔离铁律（100% 严格遵守！）

当前有另一个并行开发窗口正在扩充 `cool01/data/companies/` 下的新公司数据包。因此你必须遵守以下文件边界：

### 1. 严禁修改的只读文件（Read-Only）
- **严禁修改** `cool01/data/companies/9992.HK.json`、`cool01/data/companies.json`、`cool01/data/schema.template.json`；
- **严禁修改** `cool01/assets/js/engines/dcf.js`、`forensics.js`、`credibility.js`（只能通过 `import { runDCF } from "../engines/dcf.js"` 只读调用！）。

### 2. 本次新建的独立模块化文件清单（全部严格位于 `cool01/` 目录内！）
> ⚠️ **特别注意**：`cool01/` 本身就是 Git 仓库根目录（含 `cool01/.git`），因此 GitHub Actions 工作流文件必须建在 **`cool01/.github/workflows/deploy-pages.yml`**，绝不能建在外层父目录！

1. `cool01/data/market-pulse.json` —— 仓库内置的真实合理基准市场快照（供本地离线预览与线上抓取兜底，严禁出现 `null`/`NaN` 未处理空值）
2. `cool01/scripts/fetch_market_pulse.py` —— 市场行情与汇率抓取脚本（`yfinance` 主源 + 免 Key 公开汇率 API 兜底 + 单项失败继承旧缓存容错）
3. `cool01/.github/workflows/deploy-pages.yml` —— 零 Commit 刷屏的 GitHub Pages 自动抓取与部署工作流
4. `cool01/assets/css/desk-widgets.css` —— 首页 7:3 双栏、右侧「市场脉搏」专栏以及 `/tools/` 独立页面的专属样式表
5. `cool01/assets/js/engines/tools.js` —— 零 DOM 依赖的三大口袋金融工具纯计算引擎
6. `cool01/assets/js/ui/market-pulse.js` —— 首页右侧「市场脉搏」专栏动态渲染与 `runDCF()` 实时联动脚本
7. `cool01/tools/index.html` —— 独立宽敞的《口袋算账工具箱》子页面（与 `cool01/workbench/index.html` 同级）
8. `cool01/assets/js/ui/tools-page.js` —— `/tools/` 页面三大工具的交互渲染、可视化进度条与汇率联动脚本
9. `cool01/research/scripts/test_tools.py` —— **仅使用 Python 3 标准库**编写的自动化校验脚本（注：本机已装 Python 3.12，未装 Node.js，请务必提供纯 Python 测试脚本以校验 JSON Schema、双语完整性及三大工具数学边界！）

### 3. 对现有文件的最小无损微调（仅限以下 4 处手术刀级接入）
1. `cool01/assets/css/main.css`：
   - 给 `.research-section` 增加 `scroll-margin-top: calc(var(--header-height) + 24px);`，并给末章 `.sources-section` 增加适度底部内边距（如 `padding-bottom: 112px;`），彻底修复 `/workbench/` 点击左侧目录跳转章节（如 `07 底稿与出处`）时标题被吸顶栏轻微遮挡的 Bug；
   - 其余新增样式一律写在 `cool01/assets/css/desk-widgets.css`，不要污染 `main.css`。
2. `cool01/index.html`：
   - `<head>` 引入 `<link rel="stylesheet" href="./assets/css/desk-widgets.css">`；
   - 将 `#collections` 内部结构升级为桌面端 `7 : 3` 双栏容器（左侧保留分类筛选栏与 4 张系列收藏夹卡片；右侧挂载 `<aside id="market-pulse-rail" class="market-pulse-rail" aria-label="Market Pulse and Desk Tools"></aside>`）；
   - 底部引入 `<script type="module" src="./assets/js/ui/market-pulse.js"></script>`。
3. `cool01/assets/js/ui/i18n.js`：
   - **严禁删除或重命名任何已有词条**！仅在 `messages.zh` 和 `messages.en` 末尾追加本次「市场脉搏」与「口袋算账工具箱」所需的新增双语词条（确保 `zh` 与 `en` 键名 100% 对称）。
4. `cool01/assets/js/ui/workbench.js`：
   - 在 `init()` / `loadCompany()` 中增加约 15 行无损联动钩子：支持解析 URL 参数 `?ticker=9992.HK&mktPrice=134.50`（当从首页右栏点击某公司跳入时，自动选中对应 `ticker`；若 URL 带合法正数 `mktPrice` 则覆盖内存中的 `state.data.meta.latestMarketSnapshot.referenceSharePriceHkd`；若未带 `mktPrice` 参数，可非阻塞尝试 `fetch("../data/market-pulse.json")` 读取 `equities[ticker].price` 更新内存参考价，若请求失败则静默保留公司 JSON 原有参考价，绝不影响离线加载）。

---

## 二、视觉与审美最高规范（FT / Economist 编辑部纸质克制风）

1. **严禁炒股软件跑马灯风**：禁止大面积红绿底色闪烁块、禁止花哨霓虹渐变、禁止密集边框堆砌。全面复用 `main.css` 现有的设计 Token（暖白纸张底 `--surface-raised` / `--surface`、`1px solid var(--line)` 细分割线、深炭黑主字 `--p-ink`、衬线体数字 `--font-serif` + `font-variant-numeric: tabular-nums` 等宽数字对齐）。
2. **7 : 3 响应式双栏断点策略（写于 `desk-widgets.css`）**：
   - 在宽屏桌面端 `@media (min-width: 1120px)`：
     - `.collection-hero-inner` 与 `.collection-shelf-inner` 的 `max-width` 适度拓宽至 `1400px`；
     - 双栏网格设为 `grid-template-columns: minmax(0, 1fr) 348px; gap: 36px; align-items: start;`；
     - 左栏与右栏之间配一条经典的报纸竖向分栏细线（例如右栏设置 `border-left: 1px solid var(--line); padding-left: 28px;`）并开启 `position: sticky; top: calc(var(--header-height) + 24px);`；
     - 左栏内部的 `.bento-grid` 在双栏模式下：顶部的 `.folder-card--featured`（系列 01）依然 `grid-column: 1 / -1` 占满左栏宽度，下方的系列 02、03、04 从原来的 3 列改为 **`grid-template-columns: repeat(2, minmax(0, 1fr))` 双列舒展网格**（避免在 70% 左栏内塞 3 列显得瘦长局促！）。
   - 在 `< 1120px` 的窄屏笔记本、平板与手机端：右栏自动优雅折叠到左栏收藏夹下方，切换为单栏或双列卡片布局。
3. **涨跌配色克制规范**：
   - 仅使用文字颜色与微小三角符号（`▲` / `▼` / `—`）表达涨跌，不涂满背景块：
     - 上涨（`up`）：使用现有低饱和墨绿 `var(--success)`（`--p-teal`），格式如 `▲ +0.92%`；
     - 下跌（`down`）：使用现有低饱和暗砖红 `var(--danger)`（`--p-red`），格式如 `▼ -0.20%`；
     - 持平（`flat`）：使用 `var(--text-muted)`。

---

## 三、`cool01/data/market-pulse.json` 标准协议（Schema 锁死）

请按以下结构创建内置基准文件 `cool01/data/market-pulse.json`，并让 `fetch_market_pulse.py` 严格输出完全一致的 Schema：

```json
{
  "schemaVersion": "1.0",
  "updatedAtUtc": "2026-12-12T08:30:00Z",
  "updatedAtHkt": "2026-12-12 16:30 HKT",
  "marketStatus": {
    "code": "closed",
    "label": {
      "zh": "休市快照 · 最近收盘数据",
      "en": "Market Closed · Latest Close"
    }
  },
  "sourceNote": {
    "zh": "公开市场延迟行情（Yahoo Finance / Open FX），仅供估值锚点参考",
    "en": "Delayed public market data (Yahoo Finance / Open FX) for valuation reference"
  },
  "fxRatesToUsd": {
    "USD": 1.0,
    "HKD": 7.7785,
    "RMB": 7.2450,
    "JPY": 152.40
  },
  "macroAnchors": [
    {
      "id": "us10y",
      "symbol": "^TNX",
      "name": { "zh": "10Y 美债收益率", "en": "US 10Y Treasury" },
      "roleNote": {
        "zh": "DCF 无风险利率定价地基",
        "en": "Global risk-free rate anchor for DCF"
      },
      "value": 4.28,
      "displayValue": "4.28%",
      "changeAbs": 0.04,
      "changePct": null,
      "changeDisplay": "+4.0 bps",
      "direction": "up"
    },
    {
      "id": "hsi",
      "symbol": "^HSI",
      "name": { "zh": "恒生指数 HSI", "en": "Hang Seng Index" },
      "roleNote": {
        "zh": "港股市场整体水位基准",
        "en": "HK equity market benchmark"
      },
      "value": 20380.6,
      "displayValue": "20,380.6",
      "changeAbs": 185.4,
      "changePct": 0.92,
      "changeDisplay": "+0.92%",
      "direction": "up"
    },
    {
      "id": "sp500",
      "symbol": "^GSPC",
      "name": { "zh": "标普 500 指数", "en": "S&P 500 Index" },
      "roleNote": {
        "zh": "美股大型股定价基准",
        "en": "US large-cap equity benchmark"
      },
      "value": 6051.1,
      "displayValue": "6,051.1",
      "changeAbs": -12.3,
      "changePct": -0.20,
      "changeDisplay": "-0.20%",
      "direction": "down"
    },
    {
      "id": "fx_cross",
      "symbol": "HKD=X / CNY=X",
      "name": { "zh": "USD/HKD · RMB/HKD", "en": "USD/HKD · RMB/HKD" },
      "roleNote": {
        "zh": "跨市场财报与港股市值折算锚",
        "en": "Cross-border filing & HKD market-cap bridge"
      },
      "value": 7.7785,
      "secondaryValue": 1.0736,
      "displayValue": "7.78 / 1.074",
      "changeAbs": 0.0015,
      "changePct": 0.02,
      "changeDisplay": "+0.02%",
      "direction": "flat"
    },
    {
      "id": "vix",
      "symbol": "^VIX",
      "name": { "zh": "VIX 恐慌指数", "en": "CBOE VIX Index" },
      "roleNote": {
        "zh": "市场风险偏好与波动温度计",
        "en": "Implied volatility & risk-appetite gauge"
      },
      "value": 13.85,
      "displayValue": "13.85",
      "changeAbs": -0.42,
      "changePct": -2.94,
      "changeDisplay": "-2.94%",
      "direction": "down"
    }
  ],
  "equities": {
    "9992.HK": {
      "ticker": "9992.HK",
      "yfinanceSymbol": "9992.HK",
      "currency": "HKD",
      "price": 134.50,
      "changePct": 1.89,
      "updatedAtHkt": "2026-12-12 16:08 HKT"
    },
    "AAPL.US": {
      "ticker": "AAPL.US",
      "yfinanceSymbol": "AAPL",
      "currency": "USD",
      "price": 247.90,
      "changePct": 0.45,
      "updatedAtHkt": "2026-12-12 05:00 HKT"
    },
    "6862.HK": {
      "ticker": "6862.HK",
      "yfinanceSymbol": "6862.HK",
      "currency": "HKD",
      "price": 16.24,
      "changePct": -0.73,
      "updatedAtHkt": "2026-12-12 16:08 HKT"
    }
  }
}
```

---

## 四、首页右栏 `market-pulse.js` 三大模块交互规格

在首页右侧栏 `<aside id="market-pulse-rail">` 中，自上而下紧凑渲染 3 个模块（全部支持 `cool01:language` 事件无刷新即时切换中英文）：

### 1. 栏头 + 模块 A：全球估值定价锚（Macro & Rate Anchors）
- 顶部显示 `MARKET PULSE · 市场脉搏`、休市/交易中徽章及 `updatedAtHkt` 时间戳；
- 紧凑展示上述 5 行宏观锚点：左侧为指标名 + 一行浅色大白话 `roleNote`（如 `DCF 无风险利率定价地基`），右侧为衬线等宽数值 `displayValue` + 克制涨跌标签 `changeDisplay`（注意：10Y 美债日变动必须以基点 `bps` 显示，而非百分比涨跌幅！）。

### 2. 模块 B：覆盖池“现价 vs. 基准估值”雷达（Coverage Valuation Gap）
- **严禁硬编码基准估值数字**！前端必须动态读取 `./data/companies.json` 中所有 `"status": "live"` 的公司（当前为 `9992.HK`，未来自动兼容新增公司）：
  1. 并行 `fetch` 该公司的 JSON 数据包（注意路径修正：`companies.json` 中的 `dataPath` 是相对于 `/workbench/` 的 `"../data/companies/9992.HK.json"`，在首页根目录读取时请规范化转换为 `"./data/companies/9992.HK.json"`！）；
  2. 直接调用 `import { runDCF } from "../engines/dcf.js"`，以该公司的最新财年收入、经营利润率、净现金（`现金 + 定期存款及短期投资 - 银行借款 - 租赁负债`）、摊薄股数及基准 `dcfAssumptionsBase` 实时算出 **基准每股内在价值 $V_{\text{base}}$**；
  3. 从 `market-pulse.json` 的 `equities[ticker].price` 获取最新市价 $P_{\text{mkt}}$（若缺失则回退该公司 JSON 内的 `referenceSharePriceHkd`）；
  4. 计算 **市价相对基准估值的溢价/折价率**：
     $$\text{pricePremiumPct} = \left(\frac{P_{\text{mkt}}}{V_{\text{base}}} - 1\right) \times 100\%$$
     - 若 $\text{pricePremiumPct} > 0$：显示琥珀色克制标签 `现价溢价 +XX.X%` / `Market Premium +XX.X%`（提示市场计入了高于基准情景的增长预期）；
     - 若 $\text{pricePremiumPct} \le 0$：显示墨绿色标签 `现价折价 -XX.X%` / `Market Discount -XX.X%`（提示具备基准安全边际）；
  5. 整张公司小卡可点击，链接指向 `./workbench/?ticker=9992.HK&mktPrice=134.50#valuation`（文案如：`带入现价进沙盘推演 ↗` / `Test in DCF Sandbox ↗`）。
- 对于 `companies.json` 中 `"status": "planned"` 且在 `market-pulse.json` 有行情的公司（如 `AAPL.US`、`6862.HK`），可在下方用极简小字附一行“排队中标的现价速览”，体现覆盖池呼吸感。

### 3. 模块 C：口袋算账工具箱入口匣（Pocket Toolkit Directory — 按进去才展开！）
- **严禁在首页 350px 右栏里直接摆输入框和计算表单**！
- 仅渲染一张精致的编辑部工具目录卡片：标题为 **《口袋算账工具箱》(`Pocket Finance Toolkit`)**，下面整齐排列 3 个可点击的条目按键，分别跳转到独立工具子页面的对应锚点：
  1. `01 跨市场财报货币 & 单位秒换 ↗` → `./tools/#converter`
  2. `02 单店回本生死线速算卡 ↗` → `./tools/#breakeven`
  3. `03 股价隐含增速反推 & CAGR ↗` → `./tools/#reverse-dcf`
- 同时在左侧收藏夹顶部的分类筛选胶囊栏（`#category-filters`）旁，也可以加一个轻量快捷链接或底部主按钮直通 `./tools/`。

---

## 五、独立工具箱子页面 `cool01/tools/index.html` 与 `engines/tools.js` 数学规格

### 1. 页面布局与导航（`cool01/tools/index.html`）
- 顶部导航栏与 `/workbench/` 保持家族化统一：左侧 `HKYHUGH` + `← 返回作品收藏夹`（`../index.html`），中间徽章 `POCKET TOOLKIT · 口袋算账工具箱`，右侧 `LinkedIn ↗` 与 `中文 | EN` 无刷新切换按钮（切换语言时**绝不重置用户正在输入的数字**！）。
- 页面主体采用清爽宽敞的编辑部布局（顶部可设 3 个快速跳转/切换胶囊导航 `#converter`、`#breakeven`、`#reverse-dcf`，桌面端可上下分段舒展陈列或高亮当前锚点工具，每个工具配有直观的可视化横条和大白话结论解读卡）。

### 2. 纯计算引擎 `cool01/assets/js/engines/tools.js` 精确数学定义

请导出以下纯函数（无 DOM 操作、对非法输入抛出清晰双语错误或返回结构化校验状态）：

#### (1) `convertFilingAmount({ amount, fromCurrency, fromUnit, fxRatesToUsd })`
- 支持币种：`["RMB", "HKD", "USD", "JPY"]`
- 支持财报单位乘数（`UNIT_MULTIPLIERS`）：
  - `"raw"`: `1`（元）
  - `"thousand"`: `1e3`（千元 / `'000` —— 港股财报附注最常见单位）
  - `"million"`: `1e6`（百万元 / `Million` / `百万円`）
  - `"yi"`: `1e8`（亿元 / `億円` —— 中日财报与媒体核心单位）
  - `"billion"`: `1e9`（十亿元 / `Billion` —— 美股核心单位）
- 换算逻辑：
  $$\text{rawUsd} = \frac{\text{amount} \times \text{UNIT\_MULTIPLIERS}[\text{fromUnit}]}{\text{fxRatesToUsd}[\text{fromCurrency}]}$$
  对四种目标货币 $T$ 计算 $\text{rawTarget}_T = \text{rawUsd} \times \text{fxRatesToUsd}[T]$，并同时输出该币种最地道的两个财报常用单位（RMB: `百万` & `亿`；HKD: `百万` & `亿`；USD: `Million` & `Billion`；JPY: `百万円` & `億円`）。
- **UI 贴心设计**：自动从 `../data/market-pulse.json` 读取最新汇率（允许用户临时手改汇率微调），并提供 3 个一键填入示例预设按钮（如：`泡泡玛特 FY24 营收：13,037.7 RMB 百万`、`港股附注租金支出：505,104 RMB 千元`、`日股同行营收：1,450 JPY 億`）。

#### (2) `calculateStoreBreakeven({ monthlyRent, monthlyLabor, monthlyOtherFixed = 0, avgOrderValue, grossMarginPct, operatingDaysPerMonth = 30, initialCapex = 0, simulatedDailyOrders = null })`
- 核心本量利（CVP）公式与边界：
  - 校验：`monthlyRent >= 0`, `monthlyLabor >= 0`, `monthlyOtherFixed >= 0` 且总固定成本 $> 0$；`avgOrderValue > 0`；`0 < grossMarginPct <= 100`；`1 <= operatingDaysPerMonth <= 31`。
  - 每月总固定成本：$\text{fixedTotal} = \text{monthlyRent} + \text{monthlyLabor} + \text{monthlyOtherFixed}$
  - 每单边际贡献（扣掉原材料成本后真正用来交租发工资的钱）：$\text{unitContribution} = \text{avgOrderValue} \times (\text{grossMarginPct} / 100)$
  - 每月保本单量：$\text{monthlyBreakevenOrders} = \text{fixedTotal} / \text{unitContribution}$
  - **每日保本生死线单量**：`dailyBreakevenOrdersExact = monthlyBreakevenOrders / operatingDaysPerMonth`，向上取整单数 `dailyBreakevenOrdersCeil = Math.ceil(dailyBreakevenOrdersExact)`
  - **每天给房东打工单数（趣味体感指标）**：`dailyLandlordOrders = Math.ceil((monthlyRent / operatingDaysPerMonth) / unitContribution)`（UI 用大白话高亮展示：*“每天开门卖出的前 X 单，全是在给房东交租；卖到第 Y 单才开始赚今天的第一块钱！”*）
  - **模拟日单量回本测算**：若提供 `simulatedDailyOrders`（UI 设一个滑块），计算每月净赚/净亏 $\text{monthlyNetProfit} = \text{simulatedDailyOrders} \times \text{operatingDaysPerMonth} \times \text{unitContribution} - \text{fixedTotal}$；若 `initialCapex > 0` 且 `monthlyNetProfit > 0`，计算回本月数 `paybackMonths = initialCapex / monthlyNetProfit`（若 `monthlyNetProfit <= 0` 则标记无法回本）。
- **生态导流按钮**：工具底部放置一张醒目有趣的联动条：**“算完觉得开店很容易？去【系列 02：模拟开店人生】试试遇到奇葩顾客和网红退潮你能撑几个月 →”**（链接回 `../index.html#collections`）。

#### (3) `solveImpliedGrowth({ currentMultiple, discountRatePct, terminalGrowthPct = 3.0, highGrowthYears = 5, fcfConversionRatio = 1.0 })` 与 `calculateCagr(...)`
- **Reverse-DCF 隐含增速反推模型**：
  - 校验：`currentMultiple > 0`、`discountRatePct > terminalGrowthPct`、`highGrowthYears` 为 $1 \sim 15$ 整数、`fcfConversionRatio > 0`。
  - 定价方程：设基期单位盈利 $E_0 = 1$，前 $N$ 年按复合增速 $g$ 增长、自由现金流转化率为 $c = \text{fcfConversionRatio}$，第 $N$ 年末后按永续增长率 $g_{\text{term}}$ 增长并以折现率 $r = \text{discountRatePct}/100$ 年末折现：
    $$M(g) = \sum_{t=1}^{N} \frac{c \cdot (1 + g)^t}{(1 + r)^t} + \frac{c \cdot (1 + g)^N \cdot (1 + g_{\text{term}})}{(r - g_{\text{term}}) \cdot (1 + r)^N}$$
  - 使用 **二分法（Bisection Method，搜索区间 `[-0.90, 5.00]`，迭代 70 次）** 精确求根 $M(g^*) = \text{currentMultiple}$，输出：
    - `impliedCagrPct`: $g^* \times 100$
    - `profitMultiplierYearN`: $(1 + g^*)^N$（即 $N$ 年后利润必须翻几倍）
    - `expectationTier`: `< 10%` 为 `"conservative"`、`10%–25%` 为 `"moderate"`、`> 25%` 为 `"aggressive"`。
- **同屏附带 CAGR 年复合增速正反速算器**：
  - `calculateCagr({ startValue, endValue, years })`：给定起点值 $>0$、终点值 $>0$、年数 $>0$，返回 `cagrPct` 与总倍数 `totalMultiple`；
  - `projectCagr({ startValue, cagrPct, years })`：给定起点值、年复合增速与年数，返回逐年数值数组供绘制极简阶梯柱状条。

---

## 六、零刷屏准实时抓取脚本与 GitHub Actions Pages 部署管线

### 1. `cool01/scripts/fetch_market_pulse.py`
- 依赖：`yfinance`（外加标准库 `urllib.request`, `json`, `datetime`, `zoneinfo`, `pathlib`, `argparse`）。
- **三大防崩容错铁律**：
  1. **读取旧快照打底**：支持 `--baseline` 参数（或默认先读取本地 `cool01/data/market-pulse.json`，线上 Action 可先拉取 `https://master-ky.github.io/data/market-pulse.json` 作为缓存底本）。任何单个指数、汇率或股票抓取超时/返回 `NaN` 时，**自动保留底本中的上期有效数值**，绝不把 `null`、`NaN` 或 `0` 写进输出文件！
  2. **`^TNX` 10Y 美债量纲校验防坑**：Yahoo Finance 的 `^TNX` 若返回值 `> 20`（历史旧口径乘 10），自动除以 `10.0` 校准回正常百分比（如 `4.28`），日变动换算为基点 `bps = round((current - prev_close) * 100, 1)`，显示为 `"+4.0 bps"` 或 `"-3.5 bps"`。
  3. **汇率双保险兜底**：优先用 `yfinance` 抓取 `HKD=X`、`CNY=X`、`JPY=X`；若任一失败，使用标准库 `urllib.request` 请求免 Key 公开接口 `https://open.er-api.com/v6/latest/USD` 补齐 `HKD`、`CNY`（映射至 `RMB`）、`JPY` 汇率。
  4. **自动扫描覆盖池**：自动读取 `cool01/data/companies.json` 中的公司列表（将 `.US` 后缀如 `AAPL.US` 自动映射为 Yahoo 代码 `AAPL`，`.HK` 保持 `9992.HK` / `6862.HK`），批量更新 `equities` 字典！

### 2. `cool01/.github/workflows/deploy-pages.yml`（零 Commit 刷屏核心设计！）
- 触发条件：
  - `push`: `branches: ["main"]`
  - `workflow_dispatch`: 支持手动一键触发
  - `schedule`: 周一至周五港股与美股核心活跃时段每小时运行一次（例如 `cron: "15 1-9,13-21 * * 1-5"` UTC），周末不空跑。
- 权限配置：`permissions: { contents: read, pages: write, id-token: write }` 与 `concurrency: { group: "pages", cancel-in-progress: false }`。
- 执行步骤：
  1. `actions/checkout@v4`
  2. `actions/setup-python@v5`（Python `3.12`）并 `pip install yfinance`
  3. 先尝试从已上线站点 `https://master-ky.github.io/data/market-pulse.json` 下载上期线上缓存（若 404 则用仓库内置 `data/market-pulse.json`），运行 `python scripts/fetch_market_pulse.py` 在 Runner 工作目录生成最新 `data/market-pulse.json`，随后运行 `python research/scripts/validate_9992.py` 与 `python research/scripts/test_tools.py` 确保 100% 校验通过！
  4. **不执行任何 `git commit` 或 `git push`**！直接通过 `actions/configure-pages@v5` → `actions/upload-pages-artifact@v3`（上传当前工作目录 `.`，排除 `.git` / `.github`） → `actions/deploy-pages@v4` 发布上线！
  - *效果*：`main` 分支提交历史永远干净，作者本地使用 GitHub Desktop 永远不会遇到远程机器人 Commit 冲突！

---

## 七、纯 Python 自动化验收脚本 `cool01/research/scripts/test_tools.py`

请仅使用 Python 3 标准库编写 `cool01/research/scripts/test_tools.py`，自动执行以下检查并在终端输出清晰体检报告（任一失败以退出码 `1` 退出）：
1. 校验 `cool01/data/market-pulse.json` 全部必填字段、5 项 `macroAnchors`、`fxRatesToUsd` 正数合法性、`equities["9992.HK"]` 存在性，以及递归检查所有 `{ "zh": ..., "en": ... }` 双语对象非空；
2. 独立用 Python 实现与 `tools.js` 完全一致的三套验算参考公式（货币单位换算、单店保本单量与房东打工单数、Reverse-DCF 二分法求根与 CAGR），验证一组标准测试向量（并在注释中写明预期精确值，确保与 `tools.js` 逻辑零偏差）；
3. 静态扫描 `cool01/index.html`、`cool01/tools/index.html`、`cool01/workbench/index.html` 中所有 `data-i18n` 与 `data-i18n-html` 属性名，核对它们在 `cool01/assets/js/ui/i18n.js` 的 `zh` 和 `en` 字典中 **100% 存在且无漏翻**！

完成后请自行运行 `python cool01/research/scripts/validate_9992.py` 与 `python cool01/research/scripts/test_tools.py`，确认全部 PASS 后汇总交付清单。
