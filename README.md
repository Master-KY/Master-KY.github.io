# HKYHUGH — 商业研究与数字作品集 (`Master-KY.github.io`)

> **Live Site**: https://master-ky.github.io/  
> **Architecture**: Zero-build static ES Modules + Python 3.12 / SQLite 3.45 ETL & Validation + Two-Layer Lazy Ledger + Trilingual (`简 / 繁 / ENG`)  
> **Updated**: `2026-12-23`

这是一个围绕「一手年报审计、跨市场财务数据库、商业图解与交互模拟」构建的个人商业研究与数字作品集，全站采用统一流动报刊视觉体系（`The HKYHUGH Financial Gazette`），零前端构建依赖、零运行时服务器费用。

---

## 核心模块版图

| 模块 | 路径 | 当前状态与规模 |
| :--- | :--- | :--- |
| **首页报刊导览** | `/` (`index.html`) | 流动暖黄报刊主版、Live Valuation Spotlight、Market Pulse 全球定价锚、第 B 版 Top 5 剪报预览与第 C 版 3 期 × 4 幕 35mm 交互图解放映厅 |
| **系列 01 · 《看懂一家公司》** | `/workbench/` | **14 家跨行业逐页精审旗舰（7 港股 + 7 美股）**：泡泡玛特 (`9992.HK`)、苹果 (`AAPL.US`)、汇丰 (`0005.HK`)、海底捞 (`6862.HK`)、友邦 (`1299.HK`)、腾讯 (`0700.HK`)、英伟达 (`NVDA.US`)、港铁 (`0066.HK`)、礼来 (`LLY.US`)、开市客 (`COST.US`)、港交所 (`0388.HK`)、高盛 (`GS.US`)、台积电 (`TSM.US`)、安达保险 (`CB.US`)。支持 `FCFF DCF`、金融 `Residual Income`（P/B & P/TBV × ROTE）与寿险 `Appraisal Value` 三轨交互模型、六项 CPA 附注排雷及管理层 Say–Do 兑现追踪 |
| **系列 02 · 港美全市场财报数据库 (v2.0)** | `/vault/` | **599 家港美股（500 美股 + 99 港股，2,376 条多年期财报记录）**：覆盖 `S&P 500`（99.40%）、`HSI`（98.95%）与精选核心池（98.33%），按 `GENERAL / FINANCIAL / REIT / UTILITY` 四轨清洗；采用两层静态懒加载（`288 KB` 列式索引 `index.json` + 599 份按需单企详情 `details/{us\|hk}/*.json`）、长期复利四驱动沙盘与浏览器端按需懒加载 SQLite 3.45 WASM 实验室 |
| **口袋算账工具箱** | `/tools/` | Reverse DCF 预期反推、单店保本生死线、跨币种财报单位换算与复利计算器 |
| **系列 04 · 《城市之王》** | `/game/` | 香港 18 区 54 铺经营模拟策略游戏 |

---

## 本地预览

推荐使用本机 Python 3 静态服务器（页面依赖 `fetch()` 与 ES Modules，请勿直接 `file://` 双击打开）：

```powershell
python -m http.server 4173 --bind 127.0.0.1 --directory "C:\Dev\Master-KY.github.io"
```

访问路径：
- `http://127.0.0.1:4173/` — 报刊首页
- `http://127.0.0.1:4173/workbench/` — 14 家跨行业年报拆解与估值工作台
- `http://127.0.0.1:4173/vault/` — 599 企四轨财报数据库、复利沙盘与 SQL 车间
- `http://127.0.0.1:4173/tools/` — 口袋算账工具箱
- `http://127.0.0.1:4173/game/` — 城市之王

---

## Vault v2.0 双层静态架构与数据管线

```text
SEC EDGAR XBRL / Yahoo Finance / 14 Audited Workpapers (data/companies/*.json)
        │
        ▼  vault/pipeline/build_universe.py (四轨核算 + 跨币种 P/B 守卫 + SQLite 3.45 校验)
        ├── vault/data/index.json              (288 KB 列式紧凑索引，首屏唯一必需数据请求)
        ├── vault/data/details/{us,hk}/*.json  (599 份单企多年详情，点击抽屉时按需拉取 + 40 企 LRU 缓存)
        ├── vault/data/vault_clean_v2.csv      (1.85 MB，2,376 条多年期宽表，仅进 SQL 车间时按需懒加载)
        └── vault/data/quantime_catalog.json   (146 KB，递归黑名单零股价/零估值锚点，专供 Quantime 消费)
```

- **双层信任边界**：
  - **Tier 1（14 家精审旗舰）**：直接读取 `data/companies/*.json` 逐页经审计底稿，与工作台保持 `0.00000%` 原币营收零偏差，直连估值工作台。
  - **Tier 2（585 家自动化初筛）**：由 `SEC_EDGAR_XBRL` / `SEC_EDGAR_HYBRID` / `YFINANCE` 自动清洗入库，未逐页人工核对附注；单企档案抽屉显式标注数据源、质检等级与信任边界。
- **四轨会计分流**：
  - `GENERAL`（451 家）：完整毛利率、净现金、ROIC 与 `OCF / 净利润` 现金含金量分级。
  - `FINANCIAL`（83 家）：银行、保险、交易所与多元金融不强套实体毛利率、净现金或 ROIC（严格置 `NULL`），聚焦 ROE 与资本充足度口径。
  - `REIT`（28 家）：不强算 ROIC，聚焦资产负债率、OCF 债务覆盖与分派可持续性。
  - `UTILITY`（37 家）：侧重受监管公用事业盈利稳定性、OCF 偿债覆盖与分红稳健度。
- **物理隔离红线**：
  - `raw_cache/`、`*.sqlite` 与 `*.db` 均由 `.gitignore` 严格忽略，绝不提交进 Git 仓库。
  - `quantime_catalog.json` 经递归键名黑名单拦截，严禁包含任何股价、市值、P/E、P/B、P/FCF、股息率或 `fair_value` 字段。
  - `.github/workflows/deploy-pages.yml` 仅执行轻量行情刷新与静态发布，不承载重型 600 企财报抓取。

---

## 自动化验证套件（22 份零依赖 Python 校验脚本）

所有校验脚本仅依赖 Python 3.12 标准库，只读访问源数据并在 `:memory:` SQLite 中完成重放：

```powershell
# 1. Vault v2.0 管线 7 大组验收（规模/覆盖、14 家 Tier 1 零误差、双层体积、四轨 NULL、Quantime 黑名单、SQLite 真实回放、v1 回归）
python research/scripts/validate_vault_v2_pipeline.py

# 2. Vault 前端与 v1 基线 8 大组验收（含零 DOM 引擎静态结构、228 组双语键对称与全库禁用词扫描）
python research/scripts/validate_vault.py

# 3. 跨行业三轨估值模型与 Market Pulse / 字段标签契约测试
python research/scripts/test_cross_industry.py

# 4. 口袋工具箱与双语静态扫描
python research/scripts/test_tools.py

# 5. 14 家旗舰独立 CPA 勾稽体检（逐家独立验证）
Get-ChildItem research/scripts/validate_*.py | ForEach-Object { python $_.FullName }
```

本地缓存重算 Vault v2（离线秒级刷新，自动同步最新 `status: "live"` Tier 1 旗舰）：

```powershell
python vault/pipeline/build_universe.py
```

---

## 目录结构

```text
Master-KY.github.io/
├── index.html                            # 流动报刊首页（四系列总入口 + Top 5 剪报预览）
├── workbench/index.html                  # 系列 01：14 家旗舰深度拆解与三轨估值工作台
├── vault/
│   ├── index.html                        # 系列 02：599 企四轨数据库 + 复利沙盘 + SQL 车间
│   ├── vault.css                         # 报刊档案风样式 + 抽屉 + SQL 实验室样式
│   ├── locales.json                      # 简/英 228 组对称词典（繁中自动转换）
│   ├── js/
│   │   ├── vault-engine.js               # 零 DOM 纯引擎（列式解码、四轨筛选、CSV 解析、复利公式）
│   │   └── vault-page.js                 # 页面控制器（双层抽屉 LRU、懒加载 sql.js WASM / 降级执行）
│   ├── sql/                              # schema_v2.sql, views_v2.sql (+ v1 baseline)
│   ├── pipeline/                         # build_universe.py, constituent_sync.py, xbrl_tag_map.json, audit_report.md
│   └── data/                             # index.json, quantime_catalog.json, vault_clean_v2.csv, details/{us,hk}/*.json
├── tools/                                # 口袋算账工具箱
├── game/                                 # 系列 04：城市之王
├── assets/                               # 共享 CSS、三轨估值引擎、图表与三语框架
├── data/                                 # companies.json、14 份精审公司数据包、market-pulse.json
└── research/
    ├── raw-notes/                        # 14 份官方年报逐页精审研究底稿
    └── scripts/                          # 22 份自动化构建与 CPA/工程校验脚本
```

---

## 免责声明

本项目仅用于个人学术研究与数字作品展示。所有估值模型、复利推演与 SQL 查询结果均属情景算术或历史财报整理，不构成任何投资建议、目标价承诺或收益保证。
