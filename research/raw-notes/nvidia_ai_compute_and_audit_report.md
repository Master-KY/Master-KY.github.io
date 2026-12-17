# NVIDIA（NVDA.US）AI 算力全栈护城河与 US GAAP CPA 审计底稿

> 研究范围：FY2024（截至 2024-01-28）、FY2025（截至 2025-01-26）、FY2026（截至 2026-01-25）  
> 会计准则：US GAAP；租赁：ASC 842；金额单位：除特别说明外均为 USD million  
> 市场快照：Yahoo Finance，NVDA 于 2026-12-16 的美元收盘价 US$123.28  
> 配套数据：`cool01/data/companies/NVDA.US.json`  
> 独立校验：`python cool01/research/scripts/validate_nvda.py`  
> 本底稿仅作财务研究与情景测算，不构成投资建议。

---

## 0. 核心结论（Executive Assessment）

1. **CUDA、NVLink、网络与机柜级协同设计构成全栈护城河，但 FY2026 已有 89.7% 收入来自数据中心，单一引擎集中度不可忽视。** FY2024–FY2026 数据中心收入由 US$47,525M 升至 US$193,737M；GAAP 经营利润由 US$32,972M 升至 US$130,387M。
2. **轻资产不等于轻周期。** FY2026 资本开支仅占收入 2.8%，官方 FCF 达 US$96,575M；但表外制造、供应与产能承诺已达约 US$95.2B，相当于当年销售成本的 1.52x，触发红灯。
3. **FY2026 GAAP 毛利率由 75.0% 降至 71.1%，既有 Blackwell 整机柜爬坡成本，也有 H20 出口管制冲击。** 年度存货及采购承诺计提约 US$7.2B，其中 H20 US$4.5B 已包含在内，不得重复相加。
4. **客户与应收账款集中度同步上升。** FY2026 前两大直接客户贡献 22% + 14% = 36% 收入；期末三家大客户占应收账款 25% + 18% + 13% = 56%。直接客户并不等于终端云厂。
5. **“新加坡收入”是开票地而非物理交付或终端需求。** FY2025 新加坡按开票地占 18%，但实际运往新加坡不足总收入 2%。FY2026 已改按直接客户总部所在地披露，不再提供可比的新加坡开票金额，因此相关历史数组保留 `null`，绝不以新口径补旧口径。
6. **Marketable securities 并非纯债务证券。** FY2025/FY2026 资产负债表该科目分别含公开上市权益证券 US$381M / US$12,886M；工作台固定净现金保留报表全额，同时单列剔除上市股权后的分析净现金。其他资产中的上市股权及所有非上市股权均不进入现金桥。
7. **官方 FCF 与 SBC 后现金转化必须分开。** FY2026 官方 FCF 为 US$96,575M，减去 SBC US$6,386M 后为 US$90,189M，仅相当于 GAAP 净利润的 0.75x，触发黄灯。自 Q1 FY2027 起公司 Non-GAAP 不再剔除 SBC，并已重列历史比较数。
8. **六项排雷为 0 绿、3 黄、3 红。** 红灯是供应承诺、直接客户集中度、云服务与非上市股权敞口；黄灯是存货及采购承诺减值、SBC 后现金转化、DSO。
9. **审慎 FCFF 情景得到每股 US$93.72，而不是把过去三年爆发增长线性外推。** 企业价值 US$2,246,362.9M，固定口径净现金 US$51,144.0M，股权价值 US$2,297,506.9M；较参考股价 US$123.28 低 24.0%。终值现值占企业价值约 75.5%，估值对 WACC 与长期利润率高度敏感。
10. **管理层样本评分为 90.9 分。** 14 条承诺中 11 条到期，10 条兑现或超额兑现，Q1 FY2026 毛利率因 H20 冲击未达指引而保留 `missed`；3 条 `ongoing` 不进入分母。

---

## 1. 官方证据、财年与拆股口径

### 1.1 Tier-1 主源

| 文件 | Accession / 日期 | 本底稿用途 |
|---|---|---|
| NVIDIA FY2026 Form 10-K | `0001045810-26-000021`，2026-02-25 | 三年利润表与现金流量表、FY2025/FY2026 资产负债表、全部关键附注 |
| NVIDIA FY2025 Form 10-K | `0001045810-25-000023`，2025-02-26 | FY2024 资产负债表、新加坡开票附注、历史承诺与回购 |
| NVIDIA FY2024 Form 10-K | `0001045810-24-000029`，2024-02-21 | FY2023 周转与 ROE 基数、FY2024 承诺及分部 |
| Q4 FY2024 / FY2025 / FY2026 官方业绩公告 | 各年官方 IR / SEC Exhibit 99.1 | Non-GAAP 年度调节、官方 FCF、季度指引 |
| FY2027 Q1–Q3 官方 10-Q / 业绩公告 | 2026 年发布 | 仅核验 SBC 改革、Rubin 与后续指引，不混入历史年度数组 |
| Yahoo Finance NVDA 历史行情 | 2026-12-16 | 最近交易日美元收盘价 US$123.28 |

### 1.2 财年及 10 拆 1 统一

- 财年严格采用 `FY2024 / FY2025 / FY2026`，不得误用 FY2023–FY2025。
- 2024 年 6 月完成 10-for-1 股票拆细。FY2026 Form 10-K Item 5 印刷 p.33 明确所有股数、股权奖励与每股金额均追溯调整。
- FY2024 原始 10-K 的拆股前期末股数与 EPS 不进入本数据包；统一采用后续文件追溯后的期末股数 24,643M、加权平均摊薄股数 24,940M 与摊薄 EPS US$1.19。
- FY2026 估值分母为全年加权平均摊薄股数 24,514M；期末实际流通股数 24,304M 仅作运营 KPI，两者不得混用。

**出处：**FY2026 Form 10-K Item 5 p.33、Item 8 pp.51、54。

---

## 2. 双套收入分类与 GAAP 分部利润勾稽

### 2.1 专业市场收入（华尔街核心追踪口径）

| 字段 | FY2024 | FY2025 | FY2026 |
|---|---:|---:|---:|
| Data Center Compute | 38,950 | 102,196 | 162,361 |
| Data Center Networking | 8,575 | 12,990 | 31,376 |
| **Data Center 合计** | **47,525** | **115,186** | **193,737** |
| Gaming | 10,447 | 11,350 | 16,042 |
| Professional Visualization | 1,553 | 1,878 | 3,191 |
| Automotive | 1,091 | 1,694 | 2,349 |
| OEM and Other | 306 | 389 | 619 |
| **营业总收入** | **60,922** | **130,497** | **215,938** |
| **Data Center 收入占比** | **78.0%** | **88.3%** | **89.7%** |

三年均满足：

```text
Data Center Compute + Data Center Networking = Data Center
Data Center + Gaming + ProViz + Automotive + OEM & Other = Revenue
```

FY2026 五项专业市场收入勾稽：

```text
193,737 + 16,042 + 3,191 + 2,349 + 619 = 215,938
```

**出处：**FY2026 Form 10-K，Part IV Item 15(a)(1)，Note 16 – Segment Information，印刷 p.79。

### 2.2 GAAP 报告分部与未分配项目

| 字段 | FY2024 | FY2025 | FY2026 |
|---|---:|---:|---:|
| Compute & Networking 收入 | 47,405 | 116,193 | 193,479 |
| Graphics 收入 | 13,517 | 14,304 | 22,459 |
| **分部收入合计 = 总收入** | **60,922** | **130,497** | **215,938** |
| Compute & Networking 分部经营利润 | 32,016 | 82,875 | 130,141 |
| Graphics 分部经营利润 | 5,846 | 5,085 | 9,156 |
| 分部经营利润合计 | 37,862 | 87,960 | 139,297 |
| All Other：SBC | (3,549) | (4,737) | (6,386) |
| All Other：未分配经营费用 | (728) | (1,171) | (1,997) |
| All Other：收购相关及其他成本 | (613) | (599) | (527) |
| **GAAP 合并经营利润** | **32,972** | **81,453** | **130,387** |

FY2026 勾稽：

```text
130,141 + 9,156 - 6,386 - 1,997 - 527 = 130,387
```

**审计重点：**分部经营利润 US$139,297M 不是 GAAP 合并 EBIT；估值必须使用已扣 SBC、研发与未分配费用的 GAAP EBIT US$130,387M。

**出处：**FY2026 Form 10-K Note 16 pp.78–79、Consolidated Statements of Income p.51。

---

## 3. 三年核心财务总表

| 指标 | FY2024 | FY2025 | FY2026 |
|---|---:|---:|---:|
| Revenue | 60,922 | 130,497 | 215,938 |
| Data Center Revenue | 47,525 | 115,186 | 193,737 |
| Data Center Share | 78.0% | 88.3% | 89.7% |
| Cost of Revenue | 16,621 | 32,639 | 62,475 |
| GAAP Gross Profit | 44,301 | 97,858 | 153,463 |
| GAAP Gross Margin | 72.7% | 75.0% | 71.1% |
| Non-GAAP Gross Margin | 73.8% | 75.5% | 71.3% |
| Inventory & Purchase Obligation Provisions（约数） | 2,200 | 3,700 | 7,200 |
| R&D | 8,675 | 12,914 | 18,497 |
| SG&A | 2,654 | 3,491 | 4,579 |
| GAAP EBIT | 32,972 | 81,453 | 130,387 |
| GAAP EBIT Margin | 54.1% | 62.4% | 60.4% |
| Non-GAAP Operating Income | 37,134 | 86,789 | 137,300 |
| GAAP Net Income | 29,760 | 72,880 | 120,067 |
| Non-GAAP Net Income | 32,312 | 74,265 | 116,997 |
| SBC | 3,549 | 4,737 | 6,386 |
| Official FCF | 26,947 | 60,724 | 96,575 |
| FCF − SBC（分析口径） | 23,398 | 55,987 | 90,189 |
| Share Buybacks（现金付款） | 9,533 | 33,706 | 40,086 |
| Net Cash（工作台固定口径） | 14,928 | 32,940 | 51,144 |
| Supply & Purchase Obligations（约数） | 16,100 | 30,800 | 95,200 |
| Multi-Year Cloud Service Agreements（约数） | 3,500 | 10,900 | 27,000 |
| Non-Marketable Equity Securities | 1,321 | 3,387 | 22,251 |
| Diluted GAAP EPS（拆股后） | US$1.19 | US$2.94 | US$4.90 |
| Diluted Non-GAAP EPS（原始年度口径） | US$1.30 | US$2.99 | US$4.77 |

### 3.1 利润表恒等式

```text
Revenue - Cost of Revenue = Gross Profit
Gross Profit - R&D - SG&A = GAAP EBIT
GAAP EBIT / Revenue = GAAP EBIT Margin
GAAP EBIT + Interest Income - Interest Expense + Other Income, Net = Pre-tax Income
Pre-tax Income - Income Tax = GAAP Net Income
```

FY2026 示例：

```text
215,938 - 62,475 = 153,463
153,463 - 18,497 - 4,579 = 130,387
130,387 / 215,938 = 60.3817% ≈ 60.4%
130,387 + 2,300 - 259 + 9,022 = 141,450
141,450 - 21,383 = 120,067
```

**出处：**FY2026 Form 10-K p.51；Non-GAAP 指标见各年 Q4 官方业绩公告年度调节表，SEC HTML 无印刷页码，不能编造页码。

---

## 4. 毛利率、Blackwell 爬坡与 H20 出口管制减值

### 4.1 年度计提与净影响

| 项目 | FY2024 | FY2025 | FY2026 |
|---|---:|---:|---:|
| 存货及采购承诺计提（MD&A 约数） | 2,200 | 3,700 | 7,200 |
| 已减值存货销售及采购义务结算产生的转回 | 540 | 689 | 1,500 |
| 对毛利率的净不利影响 | 2.7% | 2.3% | 2.6% |
| 其中 H20 出口管制相关计提 | 未披露 | 未披露 | 4,500 |

- FY2026 Q1 美国出口许可要求导致 H20 需求下降，公司确认 US$4.5B 过剩存货及采购义务计提。
- H20 US$4.5B 已嵌入全年约 US$7.2B，不得再次加到 US$7.2B 之上。
- FY2026 GAAP 毛利率 71.1%，较 FY2025 的 75.0% 下降 3.9 个百分点；Blackwell 从板卡向整机柜系统迁移改变初期成本结构，出口管制则属于政策冲击，两者不可混为单一“结构性毛利率中枢”。
- 官方 MD&A 总额仅精确至 US$0.1B，因此 `2200 / 3700 / 7200` 是单位换算后的约数，不冒充百万美元级精确披露。
- Note 9 的存货单项计提与采购义务费用因各自四舍五入及披露分类，与 MD&A 总额可能存在约数差；本数据包排雷采用指令指定的 MD&A 年度总额。

**出处：**FY2024/FY2025/FY2026 Form 10-K Item 7 – Gross Profit and Gross Margin，印刷 pp.40、42、41；H20 见 FY2026 Item 1 p.10 与 Item 7 p.41；Note 9 pp.67–68。

---

## 5. 表外供应承诺、云算力与战略投资

### 5.1 “影子存货”与云服务协议

| 项目 | FY2024 | FY2025 | FY2026 |
|---|---:|---:|---:|
| 制造、供应与产能承诺（约数） | 16,100 | 30,800 | 95,200 |
| 多年度云服务协议（约数） | 3,500 | 10,900 | 27,000 |
| 流动预付供应协议款 | 约 2,500 | 约 3,300 | 未单独披露 |
| 非流动预付供应协议款 | 2,458 | 1,747 | 未单独披露 |
| 预付供应协议款合计 | 约 4,958 | 约 5,047 | 未单独披露 |
| 附条件投资承诺 | 未单独披露 | 未单独披露 | 11,400 |
| 其他承诺（新列示口径） | 不可比 | 不可比 | 3,400 |

FY2026 多年度云服务协议付款时间表：

| 年度 | FY2027 | FY2028 | FY2029 | FY2030 | FY2031 | FY2032 及以后 |
|---|---:|---:|---:|---:|---:|---:|
| 承诺付款 | 7,000 | 6,000 | 5,000 | 5,000 | 2,000 | 2,000 |

**会计边界：**

1. 预付供应协议款已确认为资产，不得再与表外采购承诺相加，否则重复计算风险。
2. FY2026 未单独披露预付款，不代表余额为零；JSON 使用 `null`。
3. FY2026 供应承诺 US$95.2B 是重大审计事项的一部分，需求假设与技术迭代会同时影响存货及采购承诺减值；它不是已发生损失，也不是资产负债表存货。
4. 云服务协议主要用于支持研发，部分云容量可能由 CSP 缩减、终止或转售，从而降低公司承诺；压力测试需要核对实际取消权，而非默认全部不可撤销。

**出处：**FY2024 Note 13 p.72、FY2025 Note 12 p.72、FY2026 Note 12 p.70；预付款见 FY2024 Note 10 p.69、FY2025 Note 9 p.70；重大审计事项见 FY2026 审计报告 pp.49–50。

### 5.2 战略权益投资

| 项目 | FY2024 | FY2025 | FY2026 |
|---|---:|---:|---:|
| 公开上市权益证券公允价值合计 | 225 | 381 | 17,726 |
| 其中：计入 Marketable securities | 0 | 381 | 12,886 |
| 其中：计入 Other assets | 225 | 0 | 4,840 |
| 非上市权益证券账面值 | 1,321 | 3,387 | 22,251 |

FY2026 非上市股权滚动：

```text
期初 3,387 + 净新增 17,444 + 未实现收益 2,369
- 重分类至上市证券 848 - 减值及未实现损失 101 = 22,251
```

非上市股权采用 measurement alternative 的账面值，并非公允价值；FY2026 的显著增长既包括新增投资，也包括估值变动，不能全部解释为当期现金出资。

**出处：**FY2024 Note 9 p.67、FY2025 Note 8 p.68、FY2026 Note 7 p.65 与 Note 8 p.66。

---

## 6. 客户集中度与地区口径审计

### 6.1 直接客户收入与应收账款

| 项目 | FY2024 | FY2025 | FY2026 |
|---|---:|---:|---:|
| 最大直接客户收入占比 | 13% | 12% | 22% |
| 其他达到 10% 的直接客户 | 无 | 11% + 11% | 14% |
| **全部披露大客户收入合计** | **13%** | **34%** | **36%** |
| 期末大客户应收账款占比 | 24% + 11% | 17% + 16% | 25% + 18% + 13% |
| **期末大客户应收账款合计** | **35%** | **33%** | **56%** |

- 直接客户包括 AIB、分销商、ODM、OEM、CSP、AI 模型商及系统集成商。
- 间接客户通过直接客户采购，包括超大规模云厂、Neocloud、模型商、企业与公共部门。
- FY2026 原文只称“一名直接客户”和“另一名直接客户”，不赋予 A/B 字母，也不推定其与往年客户身份的连续性。
- 应收账款 56% 集中度并不等于信用损失已经发生，但使后续回款、客户信用与单一资本开支周期成为关键审计点。

**出处：**FY2024 Note 17 p.79 与 Note 10 p.68；FY2025 Note 16 p.80 与 Note 9 p.69；FY2026 Note 16 p.78 与 Note 9 p.67。

### 6.2 开票地与总部所在地严格分列

**按客户开票地（旧口径）：**

| 地区 | FY2024 收入 | FY2025 收入 | FY2026 |
|---|---:|---:|---:|
| United States | 26,966 | 61,257 | 不再按此口径披露 |
| Singapore | 6,831 | 23,684 | 不再按此口径披露 |
| Taiwan | 13,405 | 20,573 | 不再按此口径披露 |
| China incl. Hong Kong | 10,306 | 17,108 | 不再按此口径披露 |
| Other | 3,414 | 7,875 | 不再按此口径披露 |
| **合计** | **60,922** | **130,497** | — |

FY2025 原文核心意思：

> 新加坡按客户开票地占全年收入 18%；客户用新加坡集中开票，而产品几乎总是运往其他地区；实际运往新加坡不足全年收入 2%。

**按直接客户总部所在地（FY2026 新口径，前期重列）：**

| 地区 | FY2024 | FY2025 | FY2026 |
|---|---:|---:|---:|
| United States | 31,533 | 77,482 | 149,617 |
| Taiwan | 14,912 | 23,600 | 42,345 |
| China incl. Hong Kong | 12,330 | 25,048 | 19,677 |
| Other | 2,147 | 4,367 | 4,299 |
| **合计** | **60,922** | **130,497** | **215,938** |

FY2026 公司另估计：来自台湾总部客户的数据中心收入中，76% 最终归属于美国及欧洲终端客户。由此可见：

```text
直接客户总部 ≠ 开票地 ≠ 物理交付地 ≠ 终端需求地
```

**出处：**FY2025 Form 10-K Note 16 p.79；FY2026 Form 10-K Note 16 p.78。

---

## 7. 纯粹企业净现金桥与 Marketable Securities 核查

### 7.1 工作台固定净现金

```text
Net Cash = Cash and Cash Equivalents
         + Marketable Securities
         - Short-term Debt - Long-term Debt
         - Current Operating Lease Liabilities
         - Non-current Operating Lease Liabilities
```

| 组件 | FY2024 | FY2025 | FY2026 |
|---|---:|---:|---:|
| Cash and Cash Equivalents | 7,280 | 8,589 | 10,605 |
| Marketable Securities（报表全额） | 18,704 | 34,621 | 51,951 |
| Short-term Debt | 1,250 | 0 | 999 |
| Long-term Debt | 8,459 | 8,463 | 7,469 |
| Current Operating Lease Liabilities | 228 | 288 | 372 |
| Non-current Operating Lease Liabilities | 1,119 | 1,519 | 2,572 |
| **Net Cash（固定口径）** | **14,928** | **32,940** | **51,144** |
| 减：Marketable Securities 内上市股权 | 0 | 381 | 12,886 |
| **Net Cash（剔除该上市股权的分析口径）** | **14,928** | **32,559** | **38,258** |

FY2026 固定口径：

```text
10,605 + 51,951 - 999 - 7,469 - 372 - 2,572 = 51,144
```

### 7.2 Marketable Securities 内部构成结论

| 组件 | FY2024 | FY2025 | FY2026 |
|---|---:|---:|---:|
| US Treasury debt | 8,209 | 14,968 | 21,709 |
| Corporate debt | 7,921 | 16,455 | 15,154 |
| US Government agency debt | 2,244 | 2,777 | 2,161 |
| Certificates of deposit | 216 | 0 | 0 |
| Foreign government bonds | 114 | 40 | 41 |
| Publicly-held equity securities | 0 | 381 | 12,886 |
| **Marketable Securities 合计** | **18,704** | **34,621** | **51,951** |

**结论：**FY2024 该科目全部为债务证券；FY2025/FY2026 已包含公开上市权益证券。为兼容只读前端，本数据包保留资产负债表全额，但绝不把它描述为“纯现金”或“纯债务证券”。

**隔离规则：**

1. Other assets 中的上市股权不计入工作台净现金。
2. 全部非上市战略股权不计入工作台净现金，也不另作 SOTP 加价。
3. DCF 主情景使用固定口径净现金 US$51,144M，另披露剔除 Marketable securities 内上市股权后净现金 US$38,258M；两者差异为每股约 US$0.53。
4. ASC 842 流动租赁负债包含于 Accrued and other current liabilities，必须从租赁附注提取，不得填零。

**出处：**FY2024 Note 8/9 pp.65–67、FY2025 Note 7/8 pp.66–68、FY2026 Note 7 p.65；资产负债表 p.53；租赁见 FY2024 Note 3 p.60、FY2025 Note 17 p.81、FY2026 Note 17 p.79；债务见各年债务附注。

---

## 8. 官方 FCF、SBC 与 Non-GAAP 调节

### 8.1 官方自由现金流

```text
Official FCF = Operating Cash Flow
             - Purchases related to PP&E and intangible assets
             - Principal payments on PP&E and intangible assets
```

| 项目 | FY2024 | FY2025 | FY2026 |
|---|---:|---:|---:|
| Operating Cash Flow | 28,090 | 64,089 | 102,718 |
| PP&E 及无形资产购买 | (1,069) | (3,236) | (6,042) |
| 相关本金付款 | (74) | (129) | (101) |
| **Official FCF** | **26,947** | **60,724** | **96,575** |
| 减：SBC（分析调整） | (3,549) | (4,737) | (6,386) |
| **FCF − SBC** | **23,398** | **55,987** | **90,189** |

ASC 842 下经营租赁现金流出已计入 OCF，不能像 IFRS 16 那样再次扣租赁付款。`FCF − SBC` 是本研究的现金经济成本分析，不是公司官方 Non-GAAP 指标。

**出处：**FY2026 Form 10-K p.55；Q4 FY2024/FY2025/FY2026 官方业绩公告 FCF 调节表。

### 8.2 GAAP → Non-GAAP 净利润桥

正号表示加回 GAAP 净利润，负号表示扣减。

| 项目 | FY2024 | FY2025 | FY2026 |
|---|---:|---:|---:|
| GAAP Net Income | 29,760 | 72,880 | 120,067 |
| SBC | +3,549 | +4,737 | +6,386 |
| Acquisition-related and other costs | +583 | +602 | +471 |
| Other operating adjustments, net | +30 | −3 | +56 |
| Equity-investment gains adjustment | −238 | −1,030 | −8,918 |
| Other non-operating adjustments | +4 | +4 | +16 |
| **Pre-tax adjustments** | **+3,928** | **+4,310** | **−1,989** |
| Income tax impact | −1,376 | −2,925 | −1,129 |
| OBBBA tax expense | — | — | +48 |
| **Non-GAAP Net Income** | **32,312** | **74,265** | **116,997** |

```text
FY2024: 29,760 + 3,549 + 583 + 30 - 238 + 4 - 1,376 = 32,312
FY2025: 72,880 + 4,737 + 602 - 3 - 1,030 + 4 - 2,925 = 74,265
FY2026: 120,067 + 6,386 + 471 + 56 - 8,918 + 16 - 1,129 + 48 = 116,997
```

FY2026 Non-GAAP 净利润低于 GAAP，主要因为剔除 US$8,918M 股权投资净收益；这说明不能默认 Non-GAAP 永远“美化”利润，必须逐年看调整方向。

### 8.3 Q1 FY2027 SBC 会计口径改革

FY2026 Q4 官方公告承诺：自 Q1 FY2027 起 Non-GAAP 纳入 SBC。Q1 FY2027 公告确认已实施，并重列历史 Non-GAAP：

| Q4 FY2026 Non-GAAP | 原始发布 | Q1 FY2027 重列 |
|---|---:|---:|
| Net Income | 39,552 | 38,969 |
| Diluted EPS | US$1.62 | US$1.59 |

因此 FY2024–FY2026 的“加回 SBC”年度数组与 FY2027 后的新口径不能直接串联。

**出处：**Q4 FY2026 与 Q1 FY2027 官方业绩公告，`Non-GAAP Measures` 及年度/季度调节表。

---

## 9. 周转、现金周期与 ROE 独立复算

### 9.1 公式

```text
DIO = Average Inventories / Cost of Revenue × 365
DSO = Average Accounts Receivable / Revenue × 365
DPO = Average Accounts Payable / Cost of Revenue × 365
CCC = DIO + DSO - DPO
ROE = GAAP Net Income / Average Shareholders' Equity × 100
```

FY2023 基数：应收账款 3,827、存货 5,159、应付账款 1,193、股东权益 22,101、收入 26,974。

**出处：**FY2024 Form 10-K pp.51–52。

### 9.2 结果

| 指标 | FY2024 | FY2025 | FY2026 |
|---|---:|---:|---:|
| DIO | 114.6 天 | 85.9 天 | 92.0 天 |
| DSO | 41.4 天 | 46.2 天 | 52.0 天 |
| DPO | 42.7 天 | 50.4 天 | 47.1 天 |
| CCC | 113.3 天 | 81.8 天 | 96.9 天 |
| Average-equity ROE | 91.5% | 119.2% | 101.5% |
| R&D / Revenue | 14.2% | 9.9% | 8.6% |
| SBC / Revenue | 5.8% | 3.6% | 3.0% |
| SBC / Buyback Cash Payments | 37.2% | 14.1% | 15.9% |
| Receivables Growth | 161.3% | 130.7% | 66.8% |
| Revenue Growth | 125.9% | 114.2% | 65.5% |

FY2026 DSO：

```text
[(23,065 + 38,466) / 2] / 215,938 × 365 = 52.0 days
```

FY2026 应收账款增速 66.8% 仅略高于收入增速 65.5%，不能单凭这一点断言渠道压货；但 DSO 三年连续上升、期末应收客户集中度 56%，足以维持黄灯并要求后续回款核验。

---

## 10. 六项半导体 CPA 排雷

### 10.1 结果汇总

| ID | 指标 | FY2024 | FY2025 | FY2026 | 阈值 | 最新灯号 |
|---|---|---:|---:|---:|---|---|
| `semi_supply_commitment_overhang` | 供应承诺 / 销售成本 | 0.97x | 0.94x | **1.52x** | 绿 ≤0.80x；黄 ≤1.30x | **红** |
| `semi_customer_concentration` | 全部披露大客户收入合计 | 13.0% | 34.0% | **36.0%** | 绿 ≤20%；黄 ≤35% | **红** |
| `semi_inventory_provision_drag` | 存货及采购承诺计提 / 收入 | 3.61% | 2.84% | **3.33%** | 绿 ≤1.5%；黄 ≤3.5% | **黄** |
| `semi_sbc_adjusted_cash_conversion` | (FCF − SBC) / GAAP 净利润 | 0.79x | 0.77x | **0.75x** | 绿 ≥0.85x；黄 ≥0.70x | **黄** |
| `semi_receivables_dso_quality` | 平均应收 / 收入 × 365 | 41.4 天 | 46.2 天 | **52.0 天** | 绿 ≤45 天；黄 ≤60 天 | **黄** |
| `semi_cloud_and_equity_exposure` | (云协议 + 非上市股权) / 权益 | 11.22% | 18.01% | **31.31%** | 绿 ≤15%；黄 ≤30% | **红** |

灯号完全由 `latestValue + direction + thresholds` 计算，没有主观改灯。

### 10.2 FY2026 原数代入

```text
供应承诺敞口 = 95,200 / 62,475 = 1.52x
客户集中度 = 22% + 14% = 36%
减值侵蚀率 = 约 7,200 / 215,938 × 100 = 3.33%
SBC 后现金转化 = (96,575 - 6,386) / 120,067 = 0.75x
DSO = [(23,065 + 38,466) / 2] / 215,938 × 365 = 52.0 天
云与私募股权敞口 = (27,000 + 22,251) / 157,293 × 100 = 31.31%
```

### 10.3 风险解释

1. **供应承诺红灯：**Fabless 把产能风险放在附注而非固定资产；需求下修时，采购承诺可转化为供应商收费、取消罚款与减值。US$95.2B 不应被解释为确定损失，但必须纳入压力测试。
2. **客户集中红灯：**最大客户占比由 12% 升至 22%，应收账款前三大占 56%。需要穿透 ODM/OEM/CSP 与终端云厂的关系，并监控客户自研 ASIC 的议价影响。
3. **减值黄灯：**FY2026 总额包含 H20 US$4.5B；Blackwell、Blackwell Ultra、Rubin 的快速迭代使需求预测与旧架构存货减值成为持续审计重点。
4. **现金转化黄灯：**官方 FCF 强劲，但 SBC 是真实经济成本，应收与存货增长亦消耗现金；不能仅用加回 SBC 的 Non-GAAP 利润支持估值。
5. **DSO 黄灯：**平均余额法减轻年末交付波动，但不能证明账期没有放宽；应结合后续现金回款、信用损失准备及客户结构。
6. **云与私募股权红灯：**US$27.0B 云协议与 US$22.251B 非上市股权合计占权益 31.31%；上市股权 US$17.726B 还未计入该分子。该指标用于暴露循环资本风险，不是损失预测。

---

## 11. 商业驱动与护城河边界

### 11.1 CUDA 全栈软硬件锁定 × 年度架构飞轮

- CUDA 开发平台、领域库、框架、SDK 与 API 沉淀开发者工作流，迁移成本不只是重写代码，也包括模型调优、网络、运维与人才体系。
- NVLink、InfiniBand、Spectrum-X、Dynamo 与机柜级协同设计把产品从芯片升级为 AI 工厂；网络与软件共同提高平台定价权。
- FY2026 数据中心收入 US$193.7B，占 89.7%；GAAP EBIT US$130.4B，证明全栈模式已转化为财务结果。
- 风险边界是云厂自研 ASIC、AMD、开放软件与出口管制；H20 计提说明政策可直接穿透技术护城河。

**出处：**FY2026 Form 10-K Item 1 pp.4–8、Note 16 pp.78–79、p.51。

### 11.2 Fabless 轻资本杠杆 × 表外承诺双刃剑

- 台积电等晶圆代工、CoWoS 封装、HBM 与第三方组装让公司避免巨额晶圆厂资本开支。
- FY2026 CapEx / Revenue 为 2.8%，官方 FCF US$96.6B；但供应承诺达到 US$95.2B，是销售成本的 1.52x。
- 真正的周期分析应同时看“轻固定资产”和“重采购承诺”，而不是只看资产负债表存货。

**出处：**FY2026 Item 1 pp.7–8、Item 7 p.41、Note 12 p.70、p.55。

### 11.3 数据中心单引擎 × 回购与 AI 生态资本边界

- FY2026 数据中心收入占 89.7%，前两大直接客户占 36.0%；云厂 AI 资本开支与自研芯片路线会同时影响增长与利润率。
- 回购现金支出 US$40.086B，占官方 FCF 41.5%；股数下降有助于每股价值，但不能替代对集中度的审查。
- 云协议 US$27.0B、非上市股权 US$22.251B 与战略上市股权必须与主业 DCF 分开分析；不能把被投企业需求简单视为完全独立第三方需求。

**出处：**FY2026 Form 10-K Item 5 p.33、Item 8 pp.51、53、55、65–66、70、78。

---

## 12. FCFF DCF 周期审慎估值

### 12.1 基准假设

| 参数 | 基准值 | 审计逻辑 |
|---|---:|---|
| Projection Years | 5 年 | 显性预测期 |
| Revenue CAGR | 16.0% | 高基数下显著减速，不外推过去三年 65%–126% 增速 |
| Target Gross Margin | 70.0% | 仅作经营参照，不直接进入 FCFF |
| FY5 GAAP EBIT Margin | 53.0% | 从 60.4% 回归，保留研发与 SBC 经济成本 |
| Effective Tax Rate | 16.5% | 结合历史有效税率及全球税负演变 |
| CapEx / Revenue | 3.0% | 数据中心测试集群与研发设施投入 |
| D&A / Revenue | 1.5% | 轻资产但非零折旧 |
| ΔNWC / ΔRevenue | 8.0% | 应收与存货随增长占款 |
| WACC | 10.5% | 半导体高 Beta、客户集中与出口风险溢价 |
| Terminal Growth | 3.5% | 低于 WACC，保留合理终值利差 |
| Diluted Shares | 24,514M | FY2026 全年加权平均摊薄股数 |

### 12.2 公式

对每一年 `t = 1…5`：

```text
Revenue_t = FY2026 Revenue × (1 + 16.0%)^t
EBIT Margin_t = 60.4% + (53.0% - 60.4%) × t / 5
NOPAT_t = Revenue_t × EBIT Margin_t × (1 - 16.5%)
FCFF_t = NOPAT_t + D&A_t - CapEx_t - ΔNWC_t
DF_t = 1 / (1 + 10.5%)^t
TV_5 = FCFF_5 × (1 + 3.5%) / (10.5% - 3.5%)
EV = Σ PV(FCFF_t) + PV(TV_5)
Equity Value = EV + Net Cash
Per Share = Equity Value / 24,514M
```

终值与第 5 年 FCFF 使用同一折现因子，即年末折现；不是第 6 年折现，也不是年中折现。

### 12.3 显性期复算

| 年度 | Revenue | GAAP EBIT Margin | FCFF | Discount Factor | PV(FCFF) |
|---|---:|---:|---:|---:|---:|
| Year 1 | 250,488.1 | 58.92% | 116,714.3 | 0.904977 | 105,623.8 |
| Year 2 | 290,566.2 | 57.44% | 131,797.8 | 0.818984 | 107,940.3 |
| Year 3 | 337,056.8 | 55.96% | 148,720.1 | 0.741162 | 110,225.7 |
| Year 4 | 390,985.8 | 54.48% | 167,683.5 | 0.670735 | 112,471.2 |
| Year 5 | 453,543.6 | 53.00% | 188,907.9 | 0.607000 | 114,667.1 |

### 12.4 估值结果

| 项目 | USD mn |
|---|---:|
| 显性期 FCFF 现值 | 550,928.0 |
| 终值（第 5 年末，未折现） | 2,793,138.8 |
| 终值现值 | 1,695,434.9 |
| **企业价值 EV** | **2,246,362.9** |
| 加：工作台固定口径净现金 | 51,144.0 |
| **股权价值** | **2,297,506.9** |
| **每股价值（USD）** | **93.72** |
| 参考股价（2026-12-16） | 123.28 |
| 情景差异 | **−24.0%** |

- 终值现值约占 EV 的 75.5%，结论对长期 FCFF、WACC 与 g 高度敏感。
- 若从净现金中剔除 Marketable securities 内 US$12,886M 上市股权，股权价值下降相同金额，每股约减少 US$0.53 至约 US$93.20。
- 非上市股权 US$22,251M 与 Other assets 内上市股权 US$4,840M 不另加 SOTP 溢价，避免把高波动战略投资当作无风险现金。
- 本结果是研究情景，不是目标价、评级或投资建议。

---

## 13. 管理层言行核验

评分规则：`exceeded / met = 100`，`partial = 50`，`missed / delayed = 0`；`ongoing / pending` 不计分。

| ID | 承诺与目标 | 实际结果 | 状态 |
|---|---|---|---|
| P01 | Q1 FY2025 收入 US$24.0B ±2%，GM 76.3%／77.0% ±50bps | 收入 US$26.044B；GM 78.4%／78.9% | exceeded |
| P02 | FY2025 全年毛利率处于 70% 中段 | GAAP／Non-GAAP 75.0%／75.5% | met |
| P03 | 掩膜调整后 Q4 FY2025 Blackwell 量产并达数十亿美元收入 | Q4 Blackwell 收入 US$11.0B，开始生产系统出货 | exceeded |
| P04 | Q4 FY2025 收入 US$37.5B ±2%，GM 73.0%／73.5% | 收入 US$39.331B；GM 73.0%／73.5% | exceeded |
| P05 | Q1 FY2026 收入 US$43.0B ±2% | 收入 US$44.062B | exceeded |
| P06 | Q1 FY2026 GM 70.6%／71.0% ±50bps | 实际 60.5%／61.0%，受 H20 US$4.5B 计提影响 | **missed** |
| P07 | 年度架构节奏并推动 Blackwell Ultra | Blackwell Ultra 已发布并放量，GB300 于 Q2 FY2026 开始生产出货 | met |
| P08 | Rubin 于 FY2027 下半年开始生产出货 | Q3 FY2027 已开始向客户生产出货 | met |
| P09 | 2024 年新增 US$50B 无到期日回购授权 | FY2025 回购成本 US$34.0B，总剩余授权 US$38.7B | ongoing |
| P10 | 2025 年新增 US$60B 无到期日回购授权 | FY2026 回购成本 US$40.4B，总剩余授权 US$58.5B | ongoing |
| P11 | Q1 FY2027 起 Non-GAAP 纳入 SBC | 已实施，并重列历史 Non-GAAP | met |
| P12 | Q1 FY2027 收入 US$78.0B ±2%，GM 74.9%／75.0% | 收入 US$81.615B；GM 74.9%／75.0% | exceeded |
| P13 | Q3 FY2027 收入 US$108.0B ±2%，GM 均 74.0% ±50bps | 收入 US$115.844B；GM 74.8%／74.9% | exceeded |
| P14 | Q4 FY2027 收入 US$130.0B ±3%，GM 均 71%–72% | 尚无实际结果；含额外一周且不假设中国数据中心计算收入 | ongoing |

```text
到期条目 = 11
exceeded = 6（P01、P03、P04、P05、P12、P13）
met = 4（P02、P07、P08、P11）
missed = 1（P06）
ongoing = 3（P09、P10、P14）
overallScorePct = 10 / 11 × 100 = 90.9%
```

**关键审计判断：**P06 不能用“剔除 H20 后 Non-GAAP 毛利率 71.3%”改写 as-reported miss；P09/P10 无到期日，不能机械把授权额度当作一年必须用完；P08 开始生产出货不等于全面放量。

**主要出处：**各季度官方业绩公告 Outlook 与实际 Summary；Q2/Q4 FY2025 CFO Commentary；FY2025/FY2026 Form 10-K Item 5 p.33；Q4 FY2026 与 Q1–Q3 FY2027 官方材料。

---

## 14. 数据限制与不可跨越的审计边界

1. FY2026 地区披露改为直接客户总部所在地，无法提供与 FY2024/FY2025 完全可比的开票地及新加坡金额；`null` 是正确表达，不是数据遗漏。
2. FY2026 未单独披露预付供应协议款流动与非流动金额；不得用资产负债表其他科目倒挤。
3. 供应承诺、云协议及年度减值总额存在 US$0.1B 级约数；单位换算不提高披露精度。
4. FY2024 未单独披露 H20 相关费用，因为该事项发生于 FY2026；数组中的 `null` 不代表历史上存在零费用断言。
5. 非上市股权账面值不是公允价值；战略投资不在 DCF 中另加溢价，避免无依据重估。
6. FY2027 材料仅用于管理层承诺核验，不进入 FY2024–FY2026 历史财务数组。
7. Non-GAAP 数据来自官方业绩公告而非经审计 Form 10-K 主表；SEC HTML 无印刷页码时明确标注章节，不伪造页码。
8. DCF 是显式假设下的情景价值，终值占比较高；不应把单点结果理解成确定目标价。

---

## 15. 官方链接

- FY2024 Form 10-K：<https://www.sec.gov/Archives/edgar/data/1045810/000104581024000029/nvda-20240128.htm>
- FY2025 Form 10-K：<https://www.sec.gov/Archives/edgar/data/1045810/000104581025000023/nvda-20250126.htm>
- FY2026 Form 10-K：<https://www.sec.gov/Archives/edgar/data/1045810/000104581026000021/nvda-20260125.htm>
- Q4 FY2024 官方业绩公告：<https://investor.nvidia.com/news/press-release-details/2024/NVIDIA-Announces-Financial-Results-for-Fourth-Quarter-and-Fiscal-2024/>
- Q4 FY2025 官方业绩公告：<https://investor.nvidia.com/news/press-release-details/2025/NVIDIA-Announces-Financial-Results-for-Fourth-Quarter-and-Fiscal-2025/>
- Q4 FY2026 官方业绩公告：<https://investor.nvidia.com/news/press-release-details/2026/NVIDIA-Announces-Financial-Results-for-Fourth-Quarter-and-Fiscal-2026/default.aspx>
- Q1 FY2025：<https://investor.nvidia.com/news/press-release-details/2024/NVIDIA-Announces-Financial-Results-for-First-Quarter-Fiscal-2025/>
- Q2 FY2025 CFO Commentary：<https://www.sec.gov/Archives/edgar/data/1045810/000104581024000262/q2fy25cfocommentary.htm>
- Q2 FY2025 Form 10-Q：<https://www.sec.gov/Archives/edgar/data/1045810/000104581024000264/nvda-20240728.htm>
- Q3 FY2025：<https://investor.nvidia.com/news/press-release-details/2024/NVIDIA-Announces-Financial-Results-for-Third-Quarter-Fiscal-2025/default.aspx>
- Q4 FY2025 CFO Commentary：<https://www.sec.gov/Archives/edgar/data/1045810/000104581025000021/q4fy25cfocommentary.htm>
- Q1 FY2026：<https://investor.nvidia.com/news/press-release-details/2025/NVIDIA-Announces-Financial-Results-for-First-Quarter-Fiscal-2026/>
- Q2 FY2026 CFO Commentary：<https://www.sec.gov/Archives/edgar/data/1045810/000104581025000207/q2fy26cfocommentary.htm>
- Q1 FY2027：<https://investor.nvidia.com/news/press-release-details/2026/NVIDIA-Announces-Financial-Results-for-First-Quarter-Fiscal-2027/default.aspx>
- Q2 FY2027：<https://investor.nvidia.com/news/press-release-details/2026/NVIDIA-Announces-Financial-Results-for-Second-Quarter-Fiscal-2027/>
- Q3 FY2027 Form 10-Q：<https://www.sec.gov/Archives/edgar/data/1045810/000104581026000101/nvda-20261025.htm>
- Q3 FY2027：<https://investor.nvidia.com/news/press-release-details/2026/NVIDIA-Announces-Financial-Results-for-Third-Quarter-Fiscal-2027/>
- Yahoo Finance NVDA 历史行情：<https://finance.yahoo.com/quote/NVDA/history/>

完整逐字段出处、双语标签及来源范围同时见 `NVDA.US.json` 的 `fieldSources`、`citations` 与 `evidenceSources`。
