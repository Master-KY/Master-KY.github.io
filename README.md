# HKYHUGH — Cool Stuff 个人数字作品收藏夹 (`cool01`)

这是一个持续生长的个人数字作品收藏夹（Digital Collection & Lab），收录商业拆解、文字模拟小游戏、趣味商业数据库与大白话知识短片。

当前已正式上线 **系列 01：《看懂一家公司》（`Inside a Company`）** —— 首发标杆案例为 **泡泡玛特（`9992.HK`）**：以消费心理学与品类扩圈拆解高毛利定价权，用 FY2022–FY2024 官方年报还原 IFRS 16 门店租赁现金流质量，并通过六项 CPA 附注排雷（5 绿 · 1 黄关注）、管理层 Say–Do 兑现度追踪以及「FCFF DCF + 同业 P/E、EV/EBITDA 倍数走廊」完整展示一家公司的真实底牌。

项目采用原生 HTML、CSS、ES Modules 与 Python 标准库，零构建、无前端运行时依赖。个人主页与公司数据、计算引擎、交互视图三层解耦，全部展示文字支持中文 / English 即时切换。

## 本地预览

推荐使用本机已安装的 Python 3（零依赖一键启动）：

```powershell
cd "G:\我的雲端硬碟\Cool Stuff\cool01"
python -m http.server 7100 --bind 127.0.0.1
```

（如安装了 Node.js 18+，也可运行 `npm run dev -- --host 127.0.0.1 --port 7100`。）

浏览器打开 `http://127.0.0.1:7100/`。由于页面通过 `fetch()` 动态加载独立双语 JSON 数据包，请通过本地静态服务器访问，不要直接双击 `file://` 打开 HTML。

- `/`：个人作品集首页
- `/workbench/`：泡泡玛特交互研究工作台

## 自动校验

```bash
# 三表勾稽、六项排雷独立复算、管理层评分及双语完整性
python research/scripts/validate_9992.py

# DCF、排雷阈值与管理层评分引擎单元测试
node research/scripts/test_engines.mjs

# 从已审计提取底稿重新生成公司数据包
python research/scripts/build_9992.py
```

校验脚本只使用 `json`、`math`、`pathlib`，可在任意工作目录调用。任何关键勾稽或双语检查失败都会以退出码 `1` 结束。修改原始提取底稿后，应先重新构建，再重新运行两项测试。

## 目录结构

```text
cool01/
├── index.html                         # 个人作品集入口
├── workbench/index.html               # 估值、排雷与兑现度工作台
├── assets/
│   ├── css/main.css                   # 响应式机构终端视觉系统
│   └── js/
│       ├── engines/                   # 纯 DCF、排雷、信誉评分引擎
│       └── ui/                        # 图表、i18n 与交互视图
├── data/
│   ├── companies.json                 # 多公司索引
│   ├── schema.template.json           # 新公司数据模板与字段约定
│   └── companies/9992.HK.json         # 完整双语公司数据包
├── research/
│   ├── kimi-prompts/01_popmart_mission.md
│   ├── raw-notes/
│   │   ├── popmart_psychology_and_audit_report.md
│   │   ├── fy2022_extraction.json
│   │   ├── fy2023_extraction.json
│   │   ├── fy2024_extraction.json
│   │   ├── management_and_behavior_evidence.json
│   │   └── source-pdfs/               # 三份官方年报原文
│   └── scripts/
│       ├── build_9992.py
│       ├── validate_9992.py
│       └── test_engines.mjs
├── scripts/dev-server.mjs             # Node 内置模块静态服务器
└── package.json
```

## 数据与会计口径

1. **期间和单位**：历史数据覆盖 FY2022–FY2024，按此顺序排列；金额为人民币百万元，费用以正数列示，百分比及百分点通常保留 1 位小数。
2. **未披露不估算**：FY2024 未按“自主及独家 IP”精确口径披露占比，因此对应值为 `null`。FY2023 的 76.5% 是 Artist IPs 合并口径，不能机械视为完全同名指标。
3. **IFRS 16 现金还原**：租赁付款采用融资现金流中的本金及利息总额，不把损益表的利息费用当作现金利息。`leaseAdjustedOCF = OCF − 租赁本息付款`；自由现金流再扣除 PP&E 与无形资产资本开支。
4. **周转指标**：DIO 使用平均净存货 / 销售成本 × 365；DSO 使用平均贸易应收款 / 集团总收入 × 365。FY2021 比较基期来自 FY2022 年报比较列。DSO 会被较高的 DTC 占比稀释，不能替代批发账龄与期后回款检查。
5. **IP 集中度**：Top 1 与 Top 5 均由各年前五大 IP 收入和总收入独立复算。FY2024 集中度上升，不能写成“持续下降”。海外门店数含合营，FY2022 还含加盟，不与直营店渠道口径混用。
6. **证据等级**：T1 为公司公告、年报等官方披露；T2 为权威媒体对业绩会的报道，不等于官方逐字稿。承诺可以是 T2，但实际结果仍单独回溯 T1 官方披露。
7. **行为解释边界**：随机奖励、情绪轻奢与收集完形用于提出假说，不把同步变化冒充因果。`1/144` 只用于条件概率演算，期望不是保底，不同系列概率可能不同。
8. **市场与估值假设**：参考价快照日期为 2026-12-12；数据源未返回货币字段，港元解释依 HKEX 交易口径。摊薄股数是 FY2024 加权平均摊薄股数，不是期末法定股本。人民币兑港元汇率与全部 DCF 参数均为可修改的情景假设。

## DCF 计算约定

引擎采用 FCFF：以基期收入为起点，收入按设定 CAGR 增长，EBIT 利润率从基期线性过渡至目标值。

```text
FCFF = EBIT × (1 − 税率) + 折旧摊销 − 资本开支 − 营运资金增加
企业价值 = 显性期 FCFF 现值 + 终值现值
股权价值 = 企业价值 + 现金及短期投资 − 银行借款 − 租赁负债
```

显性期与终值均使用年末折现。`WACC <= g` 时拒绝计算，敏感性矩阵对应单元格显示无效而不是 Infinity。下载的 JSON 包含当前假设、逐年预测、估值结果与免责声明。

## 官方证据入口

- [FY2022 官方年报](https://prod-out-res.popmart.com/cms/ANNUAL_REPORT_2022_e5c3886181.pdf?updated_at=2023-04-21T11%3A24%3A00.017Z)
- [FY2023 官方年报](https://prod-out-res.popmart.com/cms/ANNUAL_REPORT_2023_c2e4bab1ae.pdf)
- [FY2024 官方年报](https://prod-out-res.popmart.com/cms/ANNUAL_REPORT_2024_976e7e443e.pdf)

逐字段页码见 `data/companies/9992.HK.json` 的 `fieldSources`、`citations`、`forensicChecks[].source` 与 `evidenceSources`；完整推导、管理层承诺证据等级和未解决事项见研究底稿。

本项目仅用于学术研究与个人作品展示，不构成投资建议。DCF 输出由使用者假设驱动，不代表目标价或收益承诺。
