# 汇丰控股（0005.HK）银行业研究与 CPA 审计底稿

> 研究区间：FY2023–FY2025；金额除另有注明外均为百万美元。  
> 会计准则：IFRS Accounting Standards；报表币种：USD；港股交易币种：HKD。  
> 核心资料：HSBC Holdings plc Annual Report and Accounts 2023、2024、2025 及官方业绩公告。  
> 市场快照：0005.HK 于 2026 年 12 月 11 日收报 123.40 港元；汇率采用 HKMA 2025 年 12 月 31 日月末 USD/HKD 7.78375。市场数据仅用于估值对照，不混入历史财务序列。

## 一、结论先行

汇丰这轮转型不是普通制造或消费企业的“收入增长—经营杠杆”故事，而是负债成本、信用损失、监管资本与每股有形净资产共同驱动的银行故事。FY2025 营业总收入由 FY2023 的 66,058 增至 68,274，净利息收入先降后升，非利息收入占比由 45.8% 升至 49.0%；同期客户存款由 1,611,647 增至 1,786,828，客户贷款净额／客户存款由 58.2% 降至 55.3%。这说明资金基础继续扩大，但低贷存比本身只是流动性与存款盈余的线索，不能单独证明全部存款都是低成本 CASA。

回报质量必须同时看两套口径。FY2025 reported RoTE 为 13.3%，剔除须予注意项目后为 17.2%；本底稿的历史主表统一采用 reported 口径，剔除重大项目的数据只用于管理层承诺核验和估值情景解释，绝不把两套数字拼成一条“更好看”的利润序列。FY2025 reported 成本收入比升至 53.4%，营业支出中的重组、法律拨备及其他一次性因素不能被轻描淡写地剔除。

基准估值采用五年剩余收益模型，而不是 FCFF：以 FY2025 有形普通股权益 165,153 为起点，reported RoTE 由 13.3% 线性过渡至 14.0%，股权成本 10.5%，普通股派息率 50%，永续增长率 2.5%。独立复算得到股权价值约 248,699.1 百万美元、每股 112.94 港元、隐含 P/TBV 1.51 倍；相对 123.40 港元参考价低 8.5%。参考价对应约 1.65 倍 FY2025 P/TBV 和 12.9 倍归属普通股股东利润 P/E，市场计入了比本情景更强的可持续回报预期。本估值是研究情景，不是投资评级或目标价承诺。

## 二、审计范围、符号与口径控制

1. **报表主序列**：FY2025 年报 p.262 提供 FY2023–FY2025 三年合并利润表，p.268 提供三年合并现金流量表；FY2024–FY2025 资产负债表见 FY2025 年报 p.264，FY2023 比较数见 FY2024 年报 p.343。费用、ECL、普通股股息与回购现金流在数据包中按正数绝对值保存，计算时按经济含义加减。
2. **贷款勾稽**：FY2023 客户贷款总额与准备见 FY2024 年报 p.142；FY2024–FY2025 见 FY2025 年报 p.112。客户贷款总额减贷款损失准备等于客户贷款净额。
3. **回报口径**：reported RoTE 与 RoTE excluding notable items 分列，来源为 FY2025 年报 p.93。FY2025 年报重列了剔除重大项目的比较口径，因此不将旧年报的 16.0% 与新年报的 17.2% 直接拼成未重列序列。
4. **官方 RoE**：采用 FY2025 年报 p.93 公司平均权益口径。两点年末平均权益只作独立交叉检查，不覆盖官方值。
5. **每股净资产**：TNAV 与 BVPS 使用期末普通股股数，不使用 EPS 的加权平均摊薄股数。FY2025 期末基本流通股为 17,140 百万股；全年加权平均摊薄股数 17,547 百万股仅用于 EPS 分析，见 FY2025 年报 pp.72、94、303。
6. **派息口径**：FY2024 DPS 0.87 美元包含普通股息 0.66 美元及加拿大出售相关特别股息 0.21 美元。官方 50% 派息率剔除特别股息并采用目标口径 EPS；FY2024 为 0.66／1.31＝50.4%，FY2025 为 0.75／1.51＝49.7%，四舍五入均为 50%。见 FY2025 年报 pp.13、96。
7. **信用成本**：排雷模块按任务指定公式，以 ECL 除以上年末与本年末客户贷款总额的两点平均值计算。公司另披露 FY2025 官方 39bps，包含持作出售贷款并采用公司平均贷款口径；本底稿的两点年末平均复算为 39.7bps，两者并列而不混用。
8. **兼容字段**：`fxRateRmbToHkd` 是既有架构的兼容键，本标的实际含义为 USD/HKD；`latestMarketSnapshot.dilutedSharesMillion` 实际存放与 TNAV 一致的期末基本流通股数。`cashAndEquivalents`、`termDepositsAndShortTermInvestments`、`bankBorrowingsTotal` 与 `leaseLiabilitiesTotal_IFRS16` 均保留有限数字，以维持既有只读估值管线的数据契约。

## 三、三年核心账本

### 3.1 利润表与经营指标

| 指标 | FY2023 | FY2024 | FY2025 | 主要出处 |
|---|---:|---:|---:|---|
| 营业总收入 | 66,058 | 65,854 | 68,274 | FY2025 年报 p.262 |
| 净利息收入 NII | 35,796 | 32,733 | 34,794 | 同上 |
| 非利息净收入 | 30,262 | 33,121 | 33,480 | Revenue－NII，复算 |
| 净费用及佣金收入 | 11,845 | 12,301 | 13,343 | FY2025 年报 p.262 |
| 营业支出 | 32,070 | 33,043 | 36,428 | 同上，正数列示 |
| 拨备前营业利润 PPOP | 33,988 | 32,811 | 31,846 | Revenue－Opex，复算 |
| ECL 信用减值损失 | 3,447 | 3,414 | 3,850 | 同上，正数列示 |
| 除税前利润 | 30,348 | 32,309 | 29,907 | 同上 |
| 税后净利润 | 24,559 | 24,999 | 23,131 | 同上 |
| 归属普通股股东利润 | 22,432 | 22,917 | 21,102 | 同上 |
| 净息差 NIM | 1.66% | 1.56% | 1.59% | FY2025 年报 p.69 |
| 成本收入比 | 48.5% | 50.2% | 53.4% | FY2025 年报 pp.13、262 |
| Reported RoTE | 14.6% | 14.6% | 13.3% | FY2025 年报 p.93 |
| RoTE excluding notable items | 16.0% | 15.6% | 17.2% | 同上，最新重列口径 |
| 官方 RoE | 13.6% | 13.6% | 12.3% | 同上 |

FY2025 收入同比增长 3.7%，但营业支出增长 10.2%，使 PPOP 由 32,811 降至 31,846；ECL 同时升至 3,850，除税前利润降至 29,907。单看剔除重大项目的 RoTE 17.2% 会忽略这条 reported 利润桥，因此本底稿把“核心经营改善”和“当期会计损失”同时保留。

### 3.2 资产负债表、资本与股东回报

| 指标 | FY2023 | FY2024 | FY2025 | 主要出处 |
|---|---:|---:|---:|---|
| 客户贷款总额 | 949,609 | 940,373 | 999,091 | FY2024 p.142；FY2025 p.112 |
| 贷款损失准备 | 11,074 | 9,715 | 10,692 | 同上 |
| 客户贷款净额 | 938,535 | 930,658 | 988,399 | 总额－准备；资产负债表勾稽 |
| 金融投资 | 442,763 | 493,166 | 567,211 | FY2024 p.343；FY2025 p.264 |
| 总资产 | 3,038,677 | 3,017,048 | 3,233,034 | 同上 |
| 客户存款 | 1,611,647 | 1,654,955 | 1,786,828 | 同上 |
| 普通股股东权益 | 167,610 | 165,903 | 177,509 | FY2025 年报 p.94 |
| 有形普通股权益 TCE | 155,710 | 154,295 | 165,153 | 同上 |
| 风险加权资产 RWA | 854,114 | 838,254 | 888,647 | FY2025 年报 p.72 |
| CET1 比率 | 14.8% | 14.9% | 14.9% | 监管资本披露 |
| 经营现金流净流入 | 39,111 | 65,305 | 29,766 | FY2025 年报 p.268 |
| 普通股现金股息 | 10,492 | 15,348 | 11,581 | FY2025 年报 p.302，Note 8 |
| 普通股回购现金支出 | 5,812 | 11,348 | 9,091 | FY2025 年报 p.268 |
| TNAV／TBVPS（美元） | 8.19 | 8.61 | 9.64 | FY2025 年报 p.94 |
| BVPS（美元） | 8.82 | 9.26 | 10.36 | 同上 |
| DPS（美元） | 0.61 | 0.87 | 0.75 | FY2025 年报 pp.13、96 |

经营现金流不是银行估值的 FCFF 替代品：客户存款、贷款和交易资产变动会显著影响银行经营现金流，利息支出也已在利润口径内。普通股股息与回购现金支出也不等于当年宣告的全部资本返还计划，必须分别核对现金流、权益变动和回购完成公告。

## 四、三大商业驱动如何映射到银行账本

### 4.1 香港与英国存款基础 × NIM 盈利机器

银行的负债不是普通企业的单纯融资项，而是经营原料。客户存款由 FY2023 的 1,611,647 增至 FY2025 的 1,786,828，净贷存比则由 58.2% 降至 55.3%；同期 NII 为 35,796、32,733、34,794，NIM 为 1.66%、1.56%、1.59%。FY2024 利率与资产负债结构变化令 NII 下滑，FY2025 有所恢复，但仍未回到 FY2023 水平，说明“存款多”不等于“利率周期免疫”。

CPA 判断边界：低 LDR 支持流动性充裕与资产再配置空间的论点，却不能单独证明香港和英国全部负债都是低成本活期存款，更不能替代分地区、分产品的存款成本与 CASA 占比证据。完整压力测试还要结合利率下降 100bps 的 NII 敏感度、结构性对冲和存款迁移。Banking NII 是管理层银行账簿口径，FY2025 为 44,084，不等于 IFRS reported NII 34,794；二者不得混算。

### 4.2 战略瘦身 × 亚洲财富管理非息飞轮

非利息净收入由 FY2023 的 30,262 增至 FY2025 的 33,480，占收入比重由 45.8% 升至 49.0%；净费用及佣金收入由 11,845 增至 13,343，占收入约 19.5%。这为降息周期提供了部分对冲，但非息收入也包含交易、保险和出售相关项目，不能全部视为稳定、可重复的手续费年金。

FY2025 财富业务费用及其他收入为 9,390（约 9,400），固定汇率同比增长 24%，是中期双位数平均增长目标的积极进展；但单年强劲增长不足以证明整个中期目标已完成。战略出售加拿大、法国零售与阿根廷等业务能够释放资本并简化管理，却也会改变收入、费用、RWA 和比较口径。研究时必须同时观察财富收入、非息收入结构、RWA 效率和出售项目，不能只把收入上涨全部归因于“轻资本飞轮”。

### 4.3 高 RoTE × 分红回购的每股复利引擎

FY2023–FY2025 普通股现金股息合计 37,421，回购现金支出合计 26,251；同期 TNAV 由 8.19 美元升至 9.64 美元。50% 普通股派息政策、多轮回购与股本下降共同提升每股指标，但回购只有在外部价格低于长期内在价值、且不削弱资本与流动性时才创造经济价值。

FY2025 年末 CET1 为 14.9%，高于 14.0%–14.5% 管理区间；恒生私有化在 2026 年 1 月带来约 110bps 的 CET1 影响，公司表示恢复目标区间前不会启动新回购。这一后续事项恰好说明：回购不是无条件固定年金，资本返还必须服从 CET1 安全垫。评分时也不能把“up to”回购授权上限当作同额现金流。

## 五、银行业六项 CPA 排雷与压力测试

### 5.1 灯色总表

灯色完全由 JSON 中的 `direction` 与 `thresholds` 独立复算，不为迎合转型叙事而调成全绿。最新财年为 **3 绿、3 黄**。

| 排雷项 | FY2023 | FY2024 | FY2025 | 最新灯色 | 判定阈值 |
|---|---:|---:|---:|---|---|
| NIM 韧性 | 1.66% | 1.56% | 1.59% | 绿 | 越高越好；绿 ≥1.50%，黄 ≥1.30% |
| 信用成本（两点平均贷款口径） | 36.6bps | 36.1bps | 39.7bps | 黄 | 越低越好；绿 ≤35bps，黄 ≤50bps |
| Stage 3 不良率 | 2.03% | 2.41% | 2.44% | 黄 | 越低越好；绿 ≤2.0%，黄 ≤3.0% |
| CET1 资本比率 | 14.8% | 14.9% | 14.9% | 绿 | 越高越好；绿 ≥14.0%，黄 ≥13.0% |
| 成本收入比 | 48.5% | 50.2% | 53.4% | 黄 | 越低越好；绿 ≤50.0%，黄 ≤58.0% |
| 净贷存比 LDR | 58.2% | 56.2% | 55.3% | 绿 | 越低越好；绿 ≤75.0%，黄 ≤85.0% |

### 5.2 NIM：回升不等于消除降息风险

FY2025 复算为 `34,794 ÷ 2,190,078 × 100 = 1.5887%`，列示 1.59%。平均生息资产三年分别为 2,161,746、2,099,285、2,190,078；reported Banking NII 则为 44,095、43,738、44,084。后者属于银行账簿管理口径，不等于 IFRS reported NII，见 FY2025 年报 pp.69–70。

以 FY2025 年末静态资产负债表测算，所有币种利率即时平行下移 100bps，将使 2026 年 Banking NII 减少 **3,389**：美元 −1,184、港元 −606、英镑 −499、欧元 −129、其他币种 −971。上年相应敏感度为 2,886，扩大 503。该测试假设主要实体部分计息存款 50% pass-on、Global Treasury 不采取管理行动，且不假设活期存款转向定期；因此它是特定假设下的 Banking NII 压力测试，不是 reported NII 盈利预测。见 FY2025 年报 pp.164–165。

### 5.3 信用成本与 CRE：香港恶化，内地去风险但未出清

本底稿排雷公式为 `ECL ÷ 两点平均客户贷款总额 × 10,000`。FY2025 平均贷款为 `(940,373 + 999,091) ÷ 2 = 969,732`，故 `3,850 ÷ 969,732 × 10,000 = 39.71bps`，列示 39.7bps。官方固定汇率、公司平均贷款口径为 39bps，两者分母与汇率口径不同，不能互相覆盖。官方三年信用成本（不含持作出售贷款）分别为 33、35、39bps，见 FY2025 年报 p.95。

香港 CRE（剔除内地借款人）是最清晰的黄灯证据：

| 香港 CRE | FY2023 | FY2024 | FY2025 |
|---|---:|---:|---:|
| 客户贷款总额 | 36,817 | 33,201 | 30,624 |
| Stage 2 | 8,681 | 6,515 | 13,652 |
| Stage 3／credit impaired | 576 | 4,554 | 6,306 |
| ECL allowance | 296 | 405 | 1,077 |
| 当年 ECL charge | 同口径未披露 | 100 | 700 |

总敞口下降并未阻止资产质量恶化：Stage 3 两年增长逾十倍，FY2025 Stage 2 也翻倍以上。Credit-impaired 加权平均 LTV 由 58% 升至 71%，LTV 超过 70% 的敞口由 1.2 十亿美元升至 1.9 十亿美元；95% 有抵押并不等于无损失，仍须测试估值折扣、处置周期和利率封顶。见 FY2024 年报 pp.178–179、FY2025 年报 pp.71、142–143。

内地 CRE 则呈去风险方向：总风险敞口由 12,147 降至 5,802，当年 ECL charge 由 1,000 降至 200，credit-impaired 由 3,202 降至 1,653；但 FY2025 Stage 3 allowance 仍由 824 升至 882，不能宣布风险完全出清。见 FY2023 年报 p.149、FY2024 年报 p.180、FY2025 年报 pp.71、144。

### 5.4 Stage 3：不良率上升，专属覆盖率仍低于 FY2023

| 指标 | FY2023 | FY2024 | FY2025 |
|---|---:|---:|---:|
| Stage 3 客户贷款 | 19,273 | 22,615 | 24,389 |
| Stage 3 ECL 准备 | 6,950 | 6,040 | 7,097 |
| Stage 3 不良率 | 2.03% | 2.41% | 2.44% |
| Stage 3 准备／Stage 3 贷款 | 36.1% | 26.7% | 29.1% |
| 总客户贷款准备／Stage 3 贷款 | 57.46% | 42.96% | 43.84% |

FY2025 `24,389 ÷ 999,091 × 100 = 2.4411%`，列示 2.44%。覆盖率 A 只使用 Stage 3 专属准备；覆盖率 B 的分子还包括 Stage 1、Stage 2 准备，只是补充分析口径，不能冒充公司命名的 Stage 3 覆盖率。Stage 2 客户贷款余额由 120,871 降至 80,936 是正面信号，但香港 CRE 的反向迁徙要求继续观察，而非只看集团 Stage 2 总量。见 FY2024 年报 p.144、FY2025 年报 pp.112、127。

### 5.5 CET1：年末绿灯须扣除后续事项阅读

FY2025 `132,593 ÷ 888,647 × 100 = 14.9208%`，列示 14.9%。CET1 资本同比增加 7,682，但 RWA 增加 50,393，说明比率稳定同时伴随资本消耗扩张。三年 CET1 capital 分别为 126,501、124,911、132,593。年末值高于管理区间，但恒生私有化在 2026 年 1 月造成约 110bps CET1 影响，公司恢复目标区间前不启动新回购；因此年末绿灯不是无条件继续回购的许可。见 FY2024 年报 pp.204–205、FY2025 年报 pp.3、12、158–159 及 FY2025 年度业绩公告。

### 5.6 成本收入比与流动性：一黄一绿，均须看口径

FY2025 `36,428 ÷ 68,274 × 100 = 53.3705%`，列示 53.4%，属于黄灯。费用包含法律拨备 1,432、组织简化重组等 1,030、出售／结束／收购相关成本 502；收入亦含法国保留贷款组合储备循环损失 1,500。剔除项目后的成本目标可以核验管理执行，但不能覆盖 reported 效率恶化。见 FY2025 年报 pp.13–14、68、71、95、329。

FY2025 `988,399 ÷ 1,786,828 × 100 = 55.3050%`，列示 55.3%，属于绿灯。三年 LCR 为 136%、138%、137%，均为此前 12 个月平均值；FY2025 平均 HQLA 为 702.1 十亿美元、平均净流出为 512.1 十亿美元。香港业务客户存款三年为 485,039、507,389、543,381，英国业务为 330,480、330,012、364,323，属于业务分部而非国家口径。香港实体定期存款占比为 38%、39%、36%，集团没有披露连续三年香港及英国 CASA 绝对余额，故不能用低 LDR 反推精确 CASA。见 FY2025 年报 pp.72–78、158、264 及年度固收投资者演示。

## 六、管理层承诺与言行核验

评分规则：已到期 `met`／`exceeded` 各 100 分，`partial` 50 分，`missed`／`delayed` 0 分；`ongoing`／`pending` 不进入分母。12 条已到期承诺中 4 条 exceeded、8 条 met，平均分 100.0；4 条持续目标不提前判成功。满分表示所选已到期承诺兑现，不代表未来经营没有风险。

| 承诺 | 目标 | 官方实际结果 | 状态 | 出处 |
|---|---|---|---|---|
| FY2024 RoTE | 剔除须予注意项目后 mid-teens | 原披露 16.0%；FY2025 重列 15.6%，均在区间内 | met | FY2023 pp.2、25；FY2024 pp.25–26；FY2025 p.93 |
| FY2025 RoTE | 剔除须予注意项目后 mid-teens | 17.2%；reported 为 13.3% | exceeded | FY2024 p.2；FY2025 pp.12、93 |
| FY2024 派息 | 目标口径 50% | 0.66／1.31＝50.4%；另有 0.21 特别股息 | met | FY2023 p.2；FY2024 p.26；FY2025 p.96 |
| FY2025 派息 | 目标口径 50% | 0.75／1.51＝49.7%，官方列示 50% | met | FY2024 p.3；FY2025 pp.12、96 |
| 2025 年 2 月回购 | 最高 2,000，1Q25 前完成 | 2025-04-25 完成，早于 04-29 公告 | met | FY2024 p.2；FY2025 p.241 |
| 1Q25 回购 | 最高 3,000，中期业绩前完成 | 2025-07-25 完成，早于 07-30 公告 | met | 1Q25 p.1；FY2025 p.241 |
| 2025 中期回购 | 最高 3,000，3Q25 前完成 | 2025-10-24 完成，早于 10-28 公告 | met | 2025 中期报告 p.1；FY2025 p.241 |
| FY2024 Banking NII | 至少 41,000 | 43,700 | exceeded | FY2023 p.2；FY2024 p.2 |
| FY2025 Banking NII | 约 42,000 | 44,084 | exceeded | FY2024 p.2；FY2025 p.13 |
| FY2025 目标口径费用 | 同比约 +3% | 32,478 增至 33,464，官方列示 +3% | met | FY2024 p.2；FY2025 pp.12、95 |
| FY2025 简化计划节省 | 当年损益表约 300 | 当年约 600；年化节省另为 1,200 | exceeded | FY2024 p.2；FY2025 pp.3、71 |
| FY2025 ECL 指引 | 官方口径 30–40bps | 39bps，处于区间 | met | FY2024 p.2；FY2025 pp.13、95 |
| FY2026–FY2028 RoTE | 每年剔除重大项目后至少 17% | 9M26 年化 18.8%，全年及后续年度未结束 | ongoing | FY2025 p.3；3Q26 p.1 |
| CET1 中期管理 | 14.0%–14.5% | FY2025 14.9%；3Q26 13.9%，持续观察 | ongoing | FY2024 p.3；FY2025 p.12；3Q26 p.1 |
| 2026 年化成本节降 | 最新目标 2,000 | 3Q26 已采取行动年化节省 1,900 | ongoing | FY2024 p.2；3Q26 p.3 |
| 财富业务中期增长 | 费用及其他收入平均年增速双位数 | FY2025 9,390（约 9,400）、固定汇率 +24%；中期均值未完成验证 | ongoing | FY2024 p.3；FY2025 pp.8、10–11 |

## 七、剩余收益估值与敏感性

### 6.1 为什么银行不用 FCFF

银行的客户存款和借款同时是负债与经营投入，利息支出已经进入营业利润；贷款、金融投资和监管资本也不能按普通企业营运资金与资本开支处理。把无杠杆 FCFF、WACC 和企业价值减净债务的桥机械套到银行，会重复或遗漏融资经济含义。剩余收益模型直接从普通股股东可得回报出发：

\[
V_0=TBV_0+\sum_{t=1}^{N}\frac{(RoTE_t-K_e)TBV_{t-1}}{(1+K_e)^t}
+\frac{(RoTE_N-K_e)TBV_N}{(K_e-g)(1+K_e)^N}
\]

本模型中的账面值、回报率和每股分母全部采用有形普通股口径，避免把商誉及无形资产当作可分配价值。

### 6.2 基准情景

| 假设 | 数值 | 审计解释 |
|---|---:|---|
| 期初有形普通股权益 | 165,153 | FY2025 TCE，与 TNAV 同口径 |
| 起始 RoTE | 13.3% | FY2025 reported RoTE |
| 第 5 年可持续 RoTE | 14.0% | 五年线性过渡；低于剔除重大项目后的 17.2% |
| 股权成本 Ke | 10.5% | 研究者中性假设，覆盖利率、信用与全球系统重要性银行风险 |
| 普通股派息率 | 50.0% | 对齐公司目标；回购不当作永久固定派息 |
| 永续增长率 g | 2.5% | 严格低于 Ke |
| 显性预测期 | 5 年 | 年末折现 |
| 期末基本流通股 | 17,140 百万股 | 与 TNAV 分母一致 |
| USD/HKD | 7.78375 | HKMA 2025-12-31 月末报价 |

逐年复算结果为：显性期剩余收益现值约 22,433.9，终值现值约 61,112.2，股权价值约 248,699.1；除以 17,140 百万股并乘 7.78375，得到每股 112.94 港元。模型隐含 P/TBV 为 1.51 倍，较参考价 123.40 港元低 8.5%。参考价隐含 FY2025 P/TBV 约 1.65 倍、P/E 约 12.9 倍。P/TBV 1.0–1.5 倍与 P/E 8.0–11.5 倍只作为研究情景区间，不是实时可比公司统计。

### 6.3 敏感性阅读方法

剩余收益估值最敏感的不是收入 CAGR，而是可持续 RoTE 相对 Ke 的差额。若长期 RoTE 仅等于 Ke，超额收益消失，估值向有形账面值收敛；若 RoTE 长期低于 Ke，增长越快反而可能消耗更多价值。Ke 与 g 的差同时决定终值，且 g 必须严格小于 Ke。使用者应在工作台联动测试 Ke、g、目标 RoTE 与派息率，不应只引用 112.94 港元单点结果。

## 八、官方证据索引

- HSBC Annual Report and Accounts 2025：<https://www.hsbc.com/-/files/hsbc/investors/hsbc-results/2025/annual/pdfs/hsbc-holdings-plc/260225-annual-report-and-accounts-2025.pdf>
- HSBC Annual Report and Accounts 2024：<https://www.hsbc.com/-/files/hsbc/investors/hsbc-results/2024/annual/pdfs/hsbc-holdings-plc/250219-annual-report-and-accounts-2024.pdf>
- HSBC Annual Report and Accounts 2023：<https://www.hsbc.com/-/files/hsbc/investors/hsbc-results/2023/annual/pdfs/hsbc-holdings-plc/240226-annual-report-and-accounts-2023.pdf>
- HSBC Annual Results 2025：<https://www.hsbc.com/news-and-views/news/media-releases/2026/hsbc-holdings-plc-annual-results-2025>
- HSBC 1Q 2025 Earnings Release：<https://www.hsbc.com/-/files/hsbc/investors/hsbc-results/2025/1q/pdfs/hsbc-holdings-plc/250429-1q-2025-earnings-release.pdf>
- HSBC Interim Report 2025：<https://www.hsbc.com/-/files/hsbc/investors/hsbc-results/2025/interim/pdfs/hsbc-holdings-plc/250730-hsbc-holdings-plc-interim-report-2025.pdf>
- HSBC 3Q 2026 Earnings Release：<https://www.hsbc.com/-/files/hsbc/investors/hsbc-results/2026/3q/pdfs/hsbc-holdings-plc/261027-3q-2026-earnings-release.pdf>
- Yahoo Finance 0005.HK 历史行情：<https://finance.yahoo.com/quote/0005.HK/history/>
- HKMA 月末汇率接口：<https://api.hkma.gov.hk/public/market-data-and-statistics/monthly-statistical-bulletin/er-ir/hkd-fer-endperiod?offset=0>

---

# English Executive Summary

HSBC's FY2023-FY2025 record is a banking transformation built on deposit funding, credit losses, regulatory capital and tangible book value per share, not a conventional corporate FCFF story. Reported revenue increased from USD 66,058 million to USD 68,274 million, while net interest income moved from USD 35,796 million to USD 32,733 million and then USD 34,794 million. Non-interest income reached 49.0% of FY2025 revenue and net fee and commission income rose to USD 13,343 million. Customer accounts increased to USD 1,786,828 million and net loans/customer deposits declined to 55.3%. A low loan-to-deposit ratio supports the liquidity thesis, but is not standalone proof that all deposits are low-cost CASA.

Reported and adjusted performance must remain separate. FY2025 reported RoTE was 13.3%, versus 17.2% excluding notable items. Reported operating expenses rose 10.2% in FY2025, pre-provision operating profit fell to USD 31,846 million, ECL increased to USD 3,850 million and profit before tax declined to USD 29,907 million. The primary financial statement series is therefore reported; excluding-notable-items figures are used only for guidance assessment and explicitly labelled scenario analysis.

Twelve due management commitments were assessed as four exceeded and eight met, producing a status-based score of 100.0. Four ongoing targets are excluded from the denominator: annual RoTE of at least 17% for 2026-2028, the 14.0%-14.5% CET1 management range, the upgraded USD 2.0 billion annualized simplification-savings target, and medium-term double-digit growth in wealth fees and other income. FY2024 ordinary DPS of USD 0.66 is separated from the USD 0.21 special dividend; target-basis payout calculations use EPS of USD 1.31 in FY2024 and USD 1.51 in FY2025.

The five-year residual-income scenario starts with FY2025 tangible ordinary equity of USD 165,153 million and reported RoTE of 13.3%, transitions linearly to 14.0%, and applies a 10.5% cost of equity, 50% ordinary payout and 2.5% terminal growth. Using 17,140 million period-end basic shares and USD/HKD 7.78375 gives equity value of approximately USD 248,699.1 million and HKD 112.94 per share, or 1.51x P/TBV. This is 8.5% below the HKD 123.40 close on 11 December 2026, which implies approximately 1.65x FY2025 P/TBV and 12.9x P/E on profit attributable to ordinary shareholders. The scenario is a research framework rather than an investment rating or guaranteed target price.

The six forensic tests produce three green and three yellow signals. NIM of 1.59%, CET1 of 14.9% and net loans/customer deposits of 55.3% are green. Two-point-average credit cost of 39.7bps, a Stage 3 ratio of 2.44% and a reported cost-income ratio of 53.4% are yellow. Stage 3-specific allowance coverage recovered to 29.1% but remained below FY2023's 36.1%. Hong Kong CRE excluding Mainland borrowers is the principal credit concern: Stage 3 increased from USD 576 million in FY2023 to USD 6,306 million in FY2025, while FY2025 Stage 2 reached USD 13,652 million. Mainland China CRE exposure and annual ECL declined materially, but residual Stage 3 allowances preclude a clean-bill conclusion.

A 100bps immediate parallel downward rate shock across all currencies on the FY2025 year-end static balance sheet would reduce 2026 Banking NII by USD 3,389 million, up from a USD 2,886 million sensitivity in the prior-year disclosure. This is a Banking NII scenario with specified pass-on and no-management-action assumptions, not a reported-NII forecast. Average LCR of 137% and the low LDR provide liquidity comfort, but neither proves an undisclosed absolute CASA balance. The CET1 assessment must also reflect the approximately 110bps subsequent impact from the Hang Seng privatization and HSBC's stated pause on new buy-backs until restoration to the target range.
