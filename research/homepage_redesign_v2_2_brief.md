# HKYHUGH 首页「滚动式主题展馆」重构执行单（v2.2 终稿）

> **给新开执行窗口的启动说明**：请先通读根目录 `AGENTS.md` 与本执行单，再按顺序读取以下已安装技能后再动工：
> - `gsap-core`、`gsap-scrolltrigger`（GSAP + ScrollTrigger 编排规范与 `gsap.matchMedia()` 降级写法）
> - `60fps-animation`、`micro-interaction`（GPU 合成层 `transform`/`opacity` 性能红线）
> - `ui-ux-pro-max`（对比度、层次与响应式细节审查）
>
> 本执行单已通过 `/grill-me` 全分支拍板，所有架构、顺序、数据源与边界条件均已锁死，可直接按步骤落地，无需反复反问。

---

## 0. 核心目标与绝不触碰的隔离红线

### 目标
在零构建原生静态站架构下，将 `cool01/index.html` 升级为 **6 幕「滚动式主题展馆」**：用同一座美术馆的四根隐形脊柱，顺滑串联 **暖白大厅 / FT 财经编辑部 / 银白无尘数据实验室 / 暖炭灰放映室 / 赛博香港 18 区暗房 / 暖白尾厅**，兼顾投行/买方/HKUST 面试官的顶级第一印象与跨风格数字收藏夹的沉浸感。

### 绝对禁止触碰的隔离文件（严格遵守 `AGENTS.md` 第 5 节）
- ❌ **严禁修改**：`cool01/assets/js/ui/market-pulse.js`
- ❌ **严禁修改**：`cool01/workbench/`、`cool01/tools/`、`cool01/game/`（仅允许**只读** `cool01/game/data/hk18_geography.json` 抽取精简轮廓）
- ❌ **严禁修改**：`cool01/assets/js/engines/*.js`、`cool01/data/companies/*.json`、`cool01/data/companies.json`、`cool01/data/market-pulse.json`
- ❌ **严禁修改**：`cool01/scripts/fetch_market_pulse.py`、`.github/workflows/deploy-pages.yml` 及全部 `cool01/research/scripts/validate_*.py` / `test_*.py`

### 本次允许新建与修改的文件清单
- **新建**：
  - `cool01/assets/css/theme-scroll.css`（6 幕主题变量、四根隐形脊柱、横向化 `#market-pulse-rail` 覆盖样式、4 种专属 60fps CSS 微交互、响应式降级与暗厅弹窗高对比保护）
  - `cool01/assets/js/ui/theme-scroll.js`（主题切换状态机、GSAP + ScrollTrigger 渐进增强入场与左侧进度线、动态加载 `companies.json` 渲染 `01` 展厅 + 筹备管线自动过滤、仅在 `04` 展厅激活时运行的 8-bit 像素火星粒子池）
  - `cool01/assets/js/vendor/gsap.min.js` 与 `cool01/assets/js/vendor/ScrollTrigger.min.js`（**本地化存放**，杜绝银行/投行内网屏蔽外部 CDN）
- **修改**：
  - `cool01/index.html`（重构为 6 幕语义化展厅结构，保留 `#market-pulse-rail`、`#profile`、`#series-modal-backdrop` 等既有挂载 ID，内联精简版真实香港 18 区 SVG 雷达图）
  - `cool01/assets/js/ui/portfolio.js`（移除已废除的 `#category-filters` 逻辑；升级弹窗支持 `02 数据实验室蓝图` 与 `03 放映室按单集 EP.01/02/03 精准定位脚本大纲 + 直达对应公司工作台入口`）
  - `cool01/assets/js/ui/i18n.js`（补齐新增双语键，严格保持 `messages.zh` / `messages.en` 2 空格缩进与 100% 键名对称，兼容 `test_tools.py` 静态正则扫描）
  - `AGENTS.md`（完工验收集成后，在第 7 节追加本窗口交接日志）

---

## 1. 四根“隐形脊柱”（全站不变的底层视觉基因）

1. **左侧连续建筑中轴线（Continuous Exhibition Spine，`>= 1280px` 显示）**
   - 固定于左侧（`left: 28px`，`top: 50%` 垂直居中），一根 `1px` 细轨 + 一条随滚动生长的强调色进度条（GSAP ScrollTrigger `scrub: true` 驱动 `scaleY`，无 GSAP 时退化为节点高亮）。
   - 标注 `00` → `01` → `02` → `03` → `04` → `05` 六个节点，点击平滑滚动至对应展厅，当前展厅节点自动点亮对应主题强调色并浮现简短中文/英文展厅名提示。
   - **`< 1280px`（平板/手机）**：隐藏左侧中轴线，避免侵占内容宽度；改为由顶栏「动态展厅状态胶囊」点击展开极简 6 幕快捷跳转浮层（或紧贴顶栏下方的可横向滑动极细锚点条），确保手机端无跳转死角。

2. **零位移自适应顶栏（Zero-Shift Fixed Top Nav，`height: 64px`）**
   - 为防 1280px 屏幕（尤其英文模式）拥挤换行，**顶栏不做 6 章节长文字堆砌**，严格限定为 4 组元素：
     1. 左侧品牌铭牌：`HKYHUGH` + `COOL STUFF`（文案集中由 `i18n.js` 与单一 HTML 节点管理，方便日后 1 分钟切换新品牌名）；
     2. 中左动态展厅状态胶囊：如 `01 · FT 财经编辑部` / `01 · FT Editorial`（随当前 `data-theme` 自动切换文案与配色）；
     3. 中右 2 个轻量快捷入口：`口袋工具箱`（`./tools/`）与 `关于我`（`#profile`）；
     4. 右侧外链与语言：`Email ↗`、`LinkedIn ↗`、`中文 / EN` 切换器。
   - 跨展厅切换时**仅过渡配色变量（`background-color`、`border-color`、`color`）**，布局位置、字号、间距零位移。

3. **统一网格与比例基因（Shared Grid & Proportion DNA）**
   - 主内容容器统一 `max-width: 1120px`（桌面端 `>= 1280px` 为左侧脊柱预留充足呼吸边距，容器水平居中无碰撞）。
   - 标准卡片内边距 `28px`，统一四段信息层级：`等宽编号标签 (mono kicker) → 衬线主标题 (serif title) → 简短摘要 → 底部状态/动作栏`，统一克制悬停上浮手感 `transform: translateY(-4px)`。

4. **“昼 → 暮 → 夜 → 归位”单弧线无边界呼吸渐变**
   - 所有 `<section class="hall-section">` 背景透明，统一继承 `<body data-theme="...">` 全局 CSS 变量。
   - 整页背景色与文字色以 `0.7s cubic-bezier(0.22, 1, 0.36, 1)` 同步呼吸过渡，彻底杜绝生硬的横切分段线。
   - **已拍板顺序（只做一次顺滑昼夜循环，专业金融全在前段）**：
     `00 大厅（暖白）` → `01 公司研究（暖白）` → `02 数据实验室（冷银）` → `03 放映室（暖炭灰）` → `04 城市之王（赛博黑）` → `05 关于我（回归暖白）`

---

## 2. 六幕空间详细规格与主题变量表

### 全局主题色板矩阵（写入 `theme-scroll.css` 的 `body[data-theme="..."]`）

| 展厅编号 | `data-theme` | 页面背景 `--hall-bg` | 卡片底色 `--hall-card` | 主文字 `--hall-text` | 次文字 `--hall-muted` | 强调色 `--hall-accent` | 边线 `--hall-line` |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `00` 大厅 | `lobby` | `#FAF6F0` | `#FFFFFF` | `#1C1917` | `#57534E` | `#990F3D`（FT 酒红） | `rgba(28,25,23,0.14)` |
| `01` 公司研究 | `editorial` | `#FAF6F0` | `#FFFFFF` | `#1C1917` | `#57534E` | `#990F3D`（FT 酒红） | `rgba(28,25,23,0.16)` |
| `02` 数据实验室 | `cleanroom` | `#F1F4F8` | `linear-gradient(145deg,#FFFFFF,#E8EDF2)` | `#0F172A` | `#475569` | `#2563EB`（精密蓝） | `rgba(15,23,42,0.14)` |
| `03` 放映室 | `screening` | `#181715` | `#23211E` | `#F5EFE6` | `#B8B0A4` | `#E5A93C`（暖琥珀） | `rgba(245,239,230,0.14)` |
| `04` 城市之王 | `cyber` | `#0B0E17` | `#131829` | `#EEF2FF` | `#94A3B8` | `#00F0FF`（青） / `#FF2A85`（粉） | `rgba(0,240,255,0.22)` |
| `05` 关于我 | `profile` | `#FAF6F0` | `#FFFFFF` | `#1C1917` | `#57534E` | `#990F3D`（FT 酒红） | `rgba(28,25,23,0.14)` |

---

### `00`｜顶部大厅（Lobby & Market Pulse，`#top`）
- **Hero 区（紧凑精炼，不占满整屏）**：
  - 保留个人收藏夹标语与简短导语 + 双主按钮：`进入《看懂一家公司》 ↗`（`./workbench/`）与 `口袋算账工具箱 ↗`（`./tools/`）。
- **横向压缩版 `#market-pulse-rail`（严禁改 `market-pulse.js`，100% 纯 CSS 覆写 `desk-widgets.css`）**：
  - `.pulse-header`：改为紧凑单行横条（标题 + 交易状态徽章 + 更新时间水平排开）。
  - 模块 1 `.pulse-anchor-list`：桌面端 `grid-template-columns: repeat(5, minmax(0, 1fr))`（5 列全球宏观锚：US 10Y / HSI / S&P 500 / FX / VIX，每格纵向极简排布，高度压紧）。
  - 模块 2 `.coverage-list`：桌面端 `grid-template-columns: repeat(4, minmax(0, 1fr))`（未来扩展到 5–7 家自动 `repeat(auto-fit, minmax(230px, 1fr))`）。保留原 `<a>` 直跳 `./workbench/?ticker=...&mktPrice=...#valuation` 实时市价注入行为，**绝不改成弹窗**。
  - 模块 3 `.pulse-toolkit`：保留在 DOM 中，但纯 CSS 压缩为底部极简单行 3 列快捷工具条（`.toolkit-directory` 设为 3 列横向网格，隐藏冗长 `.pulse-module-intro` 节省纵向空间）。
  - 职责划分：`00` 看“今日实时行情与估价差”，`01` 看“商业拆解与研究管线”。

### `01`｜展厅 01：《看懂一家公司》— FT 财经编辑部（`#hall-research`）
- **顶部视觉锚点**：使用 **FT 经典双黑报刊分割线**（`border-top: 3px solid var(--hall-text)` + `3px` 间距 + `1px solid var(--hall-text)`）明确区隔 `00` 大厅与 `01` 展厅。
- **动态渲染已上线旗舰公司卡（由 `theme-scroll.js` 读取 `./data/companies.json`）**：
  - 筛选 `status === "live"` 公司，渲染至 `#research-live-grid`（2 列自适应网格 `grid-template-columns: repeat(2, minmax(0, 1fr))`，支持未来 `4 → 5 → 7` 家无缝扩展；HTML 内部保留静态骨架兜底或无闪烁占位）。
  - 每张卡片展示：等宽代码与交易所标签（如 `9992.HK · HKEX`）+ 行业分类、衬线公司名、核心看点摘要（直接取 `companies.json` 的 `lens[lang]`，切语言自动重渲染）、底部 `进入深度工作台 ↗` 链接至 `./workbench/?ticker=<ticker>`。
- **3 张虚线筹备管线卡（自动过滤已上线标的）**：
  - 在 `theme-scroll.js` 中定义固定筹备管线配置表（含中英双语），自动剔除已存在于 `companies.json`（`status === "live"`）中的 ticker：
    1. `1299.HK` — **友邦保险 AIA Group**（`泛亚寿险 FIG · IFRS 17 CSM & 精算评估价值模型`）
    2. `0700.HK` — **腾讯控股 Tencent**（`互联网平台 · Non-IFRS 调节与巨额回购注销`）
    3. `NVDA.US` — **英伟达 NVIDIA**（`AI 算力半导体 · SBC 还原自由现金流与供应链周期`）
  - 3 列虚线边框紧凑卡片，体现清晰的 7 家跨行业研究路线图。
- **专属微交互 — Paper Peel（报纸揭页）**：
  - 纯 CSS 实现：卡片右下角 `::before` / `::after` 折角，悬停时平滑折起 `34px` 立体纸角，露出底部 FT 酒红 `#990F3D` 衬底与柔和投影；仅动画 `transform` / `clip-path` / `opacity`，60fps 无重排。

### `02`｜展厅 02：《商业与财报冷知识数据库》— 银白无尘实验室（`#hall-vault`）
- **氛围背景**：冷白银灰 `#F1F4F8` + 极淡 `1px` 精密坐标网格（`background-image` 仅在 `body[data-theme="cleanroom"]` 时以伪元素 `opacity` 淡入，零重绘）。
- **4 张阳极氧化铝标本铭牌（2×2 网格，全部真能点！）**：
  - 每张铭牌为 `<a>` 链接，**点击直达对应公司工作台的 `#forensics` 会计排雷区**：
    1. `ARCHIVE // 02-A · 9992.HK` → `./workbench/?ticker=9992.HK#forensics`：`66.8% GM · 5绿 1黄`（IFRS 16 门店租金还原与 IP 集中度）
    2. `ARCHIVE // 02-B · AAPL.US` → `./workbench/?ticker=AAPL.US#forensics`：`-86.2 DAYS CCC · ROE 171.4%`（剔除非贸易应收与回购分母效应）
    3. `ARCHIVE // 02-C · 0005.HK` → `./workbench/?ticker=0005.HK#forensics`：`13.3% → 17.2% CORE RoTE`（重大项目还原与 HK CRE 信用观察）
    4. `ARCHIVE // 02-D · 6862.HK` → `./workbench/?ticker=6862.HK#forensics`：`3.9x TURNS · 86.0% PAYOUT`（翻台率经营杠杆与派息覆盖黄灯）
- **底部主按钮**：`点开数据库蓝图预览 →`（`data-open-modal="vault"`，打开系列筹备目录弹窗）。
- **专属微交互 — Specular Sheen（金属扫光）**：
  - 纯 CSS 实现：伪元素斜向白色半透明高光带，悬停时用 `transform: translateX(...)` 一次快速扫过金属铭牌表面。

### `03`｜展厅 03：《大白话讲商业与账本》— 暖炭灰小型放映室（`#hall-screening`）
- **布局与内容**：
  - 3 张 `16:9` 宽银幕分镜卡（桌面 3 列，平板/手机单列）：
    1. `EP.01`（`data-open-modal="video"` + `data-episode="ep1"`）：**69 块塑料盲盒，为什么赚出奢侈品级 66.8% 毛利？** → 弹窗内精准高亮 EP.01 提纲 + 附带直达 `./workbench/?ticker=9992.HK#behavior` 按钮
    2. `EP.02`（`data-open-modal="video"` + `data-episode="ep2"`）：**三分钟看穿“纸面富贵”：利润表与现金流的猫腻** → 弹窗高亮 EP.02 提纲 + 附带直达 `./workbench/?ticker=0005.HK#forensics` 按钮
    3. `EP.03`（`data-open-modal="video"` + `data-episode="ep3"`）：**火锅店翻台率 3.9 次生死线：街边门店怎么算账？** → 弹窗高亮 EP.03 提纲 + 附带直达 `./workbench/?ticker=6862.HK#financials`（与 `./tools/#breakeven`）按钮
  - 底部按钮：`查看完整首期片单 →`（`data-open-modal="video"`）。
- **专属微交互 — Projector Halo（放映微光）**：
  - 纯 CSS 实现：悬停时画框外浮现暖琥珀色 `#E5A93C` 柔和光晕（通过预设 `::after` 伪元素动画 `opacity`，绝不直接动画 `box-shadow` 触发重绘），中央播放徽标轻微 `scale(1.08)` 并反色点亮。

### `04`｜展厅 04：《城市之王 · King of the City》— 赛博香港 18 区暗房（`#hall-game`）
- **视觉语言**：深午夜蓝黑 `#0B0E17` / 卡片 `#131829` / 霓虹青 `#00F0FF` & 霓虹粉 `#FF2A85` / 硬朗 `2px` 边角。
- **左右双卡布局（桌面 5:7 或 1:1）**：
  - **左侧叙事卡**：更新文案至 **v2.0 香港 18 区 54 铺**（真实 18 区底图 · 四幕身家解锁 · 30 条港式黑色幽默气泡事件 · 9 位首富对手 · 简/繁/英三语即时切换），主按钮直链 `./game/`（**注意零枯燥会计黑话**）。
  - **右侧战术 HUD 卡**：
    - 内嵌**真实香港 18 区简化矢量霓虹雷达 SVG**（用一次性 Python 脚本只读 `cool01/game/data/hk18_geography.json`，对 18 个 `districts[*].svgPath` 做顶点抽稀/Douglas-Peucker 简化至 `< 8 KB` 内联 SVG，叠加 6 条主干道微弱发光线，并在深水埗、旺角、尖沙咀、中环、铜锣湾、西贡对应坐标放置 6 颗 CSS 呼吸信标）。
    - 底部 4 格紧凑遥测条：`18 DISTRICTS` / `54 SHOPS` / `30 EVENTS` / `3 LANGS (SC/TC/EN)`。
- **专属微交互 — 8-bit 像素火星**：
  - 轻量原生 JS（约 30–40 行）：鼠标滑入 `04` 展厅卡片时，在边缘生成 8–12 颗 `4px×4px` 方形霓虹光粒（青/粉随机），通过 CSS `transform` + `opacity` 漂浮消散并在 `animationend` 后清理 DOM；**仅当 `body.dataset.theme === "cyber"` 且非触摸屏且未开启减少动画时激活**，离开展厅立即停算。

### `05`｜尾厅：关于我（Profile Bookend & Footer，`#profile`）
- **主题回归**：`data-theme="profile"`，无缝回归暖白编辑部纸质基调，与 `00`/`01` 形成首尾闭合。
- **内容升级（保留 `#profile` ID，精炼不臃肿）**：
  - 左侧：精炼个人自述 + `LinkedIn (hugh-hon) ↗` 与 `Email (hkyhugh@gmail.com) ↗` 双按钮。
  - 右侧事实清单（`<dl class="profile-facts">` 保持 2 列或清晰 7–8 行）：
    - `当前就读`：HKUST Business School
    - `HKUST CGPA`：进行中 (In Progress)
    - `过往学业 (IVE HD)`：CGPA 3.95+
    - `实务经历`：3 段财务顾问 / CPA 审计 / 券商实习
    - `荣誉与奖学金`：HK$110K+ 政府与专项奖学金 · 全国演讲特等奖
    - `常用工具`：Excel · Python · SQL
    - `联络电邮`：hkyhugh@gmail.com
- **页脚**：保留版权、快速入口与免责声明（`disclaimer`）。

---

## 3. GSAP + ScrollTrigger 与防翻车工程护栏

1. **GSAP 本地化与绝对防白屏（渐进增强）**
   - 下载 `gsap.min.js` 与 `ScrollTrigger.min.js`（官方 3.12+ 稳定版）至 `cool01/assets/js/vendor/`，在 `index.html` 中用 `<script defer>` 本地加载（严禁只挂外网 CDN，确保投行/四大内网 100% 秒开）。
   - **默认可见铁律**：CSS 中**绝对不要**写 `.reveal { opacity: 0; }`！所有内容默认 `opacity: 1; visibility: visible`。
   - 在 `theme-scroll.js` 中使用 `gsap.matchMedia()` 包裹动效：仅当 `window.gsap && window.ScrollTrigger` 存在且 `(prefers-reduced-motion: no-preference)` 时，才用 `gsap.from(..., { y: 20, opacity: 0, duration: 0.65, stagger: 0.08, ease: "power2.out", clearProps: "transform,opacity" })` 执行克制的电影感错峰入场。
   - **主题切换双保险**：优先由 `ScrollTrigger.create({ trigger: section, start: "top 52%", end: "bottom 48%", onEnter / onEnterBack })` 触发 `document.body.dataset.theme = ...` 与左轴线/顶栏胶囊联动；若 GSAP 未加载，自动回退到原生 `IntersectionObserver`（`threshold: [0.25, 0.55]`）。

2. **暗黑展厅弹窗高对比保护**
   - 当用户在 `03 放映室` 或 `04 赛博暗房` 点击呼出 `#series-modal-backdrop` 时，弹窗卡片强制使用高对比暖白纸底（`#FFFFFF`）+ 深炭字（`#1C1917`）+ 深色毛玻璃遮罩（`rgba(10, 12, 18, 0.72)`），杜绝暗厅下黑底黑字或文字糊掉。

3. **移动端与无障碍降级**
   - `@media (hover: none)`、`@media (prefers-reduced-motion: reduce)` 及 `< 900px` 屏幕自动关闭 8-bit 像素火星粒子与大幅视差，保留平滑主题背景呼吸与清晰点击反馈。
   - `#market-pulse-rail` 在 `< 1024px` 优雅折叠为 2 列/1 列，严禁横向溢出（`overflow-x: clip` 检查）。

4. **`i18n.js` 校验红线**
   - `test_tools.py` 使用正则提取 `messages.zh` 和 `messages.en`（依赖 2 空格缩进 `  zh: {` / `  en: {`），且严格检查：
     - 中英键集合 100% 对称、无重复键、无空字符串；
     - `index.html` 中所有 `data-i18n` 与 `data-i18n-html` 引用的键必须同时存在于 `zh` 和 `en`！
   - 切语言事件 `cool01:language` 触发时，`theme-scroll.js` 必须同步刷新动态渲染的 `01` 公司卡、`01` 筹备管线卡、顶栏动态展厅状态胶囊和左轴线提示文字。

---

## 4. 验收清单（全部通过方可交付）

1. **自动化体检（全部 PASS）**：
   - `python "G:\我的雲端硬碟\Cool Stuff\cool01\research\scripts\test_tools.py"`（17/17 PASS，验证 `index.html` 与 `i18n.js` 键对称与非空）
   - `python "G:\我的雲端硬碟\Cool Stuff\cool01\research\scripts\test_cross_industry.py"`（PASS，验证跨行业契约未受破坏）
2. **本机无缓存预览实测**：
   - 启动 `python "G:\我的雲端硬碟\Cool Stuff\cool01\scripts\dev_server.py" 7101`，访问 `http://127.0.0.1:7101/`：
     - 桌面端（`1440×900`）滚完全程：验证 `00→01→02→03→04→05` 昼→暮→夜→归位呼吸过渡、左侧中轴线进度与点击跳转、顶栏零位移、GSAP 错峰入场、`01` Paper Peel、`02` Specular Sheen + `#forensics` 直跳、`03` Projector Halo + 单集精准弹窗、`04` 真实香港 18 区雷达 + 8-bit 火星 + 离屏停算、`05` 补全事实行。
     - 切到 `EN` 英文版复查一遍：确认顶栏不换行、无漏翻、无残余中文。
     - 手机端（`390×844`）复查：无横向滚动条、顶栏与卡片排版清爽、弹窗在暗厅中清晰可读。
3. **强制交接**：完工后同步更新 `AGENTS.md` 第 7 节「多窗口交接日志」。
