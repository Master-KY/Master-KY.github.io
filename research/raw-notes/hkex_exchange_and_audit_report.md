# 香港交易所（0388.HK）金融基礎設施壟斷與 HKFRS CPA 審計底稿
# HKEX (0388.HK): Financial-Infrastructure Moat and HKFRS CPA Audit Workpaper

**研究期間／Scope：** FY2023–FY2025 經審計完整財年；2026 年公告僅用於管理層承諾進度。／Audited full years FY2023–FY2025; 2026 announcements are used only for management-commitment progress.

**貨幣及單位／Currency and unit：** 除另有說明外，均為百萬港元；ADT、IPO 集資額及平均基金規模為十億港元，北向 ADT 為十億元人民幣。／HKD million unless stated otherwise; ADT, IPO funds raised and average fund sizes are HKD billion, except Northbound ADT in RMB billion.

**市場快照／Market snapshot：** Yahoo Finance Chart API 顯示 2026-12-22 最近完整交易日收盤為 HK$353.40；2026-12-23 盤中價不作收盤依據。／Yahoo Finance Chart API reports a latest completed-session close of HK$353.40 on 2026-12-22; the 2026-12-23 intraday quote is not used as a close.

**研究性質／Research status：** 本文件為財務研究及會計勾稽底稿，非投資建議。／This document is financial research and an accounting-reconciliation workpaper, not investment advice.

---

## 一、執行摘要與審計結論／Executive Summary and Audit Conclusion

**中文。** 香港交易所的經濟本質是固定成本交易平台，而不是持有 HK$580.8B 自由資產的金融機構。FY2025 收入及其他收益增至 HK$29,161M、股東應佔溢利增至 HK$17,754M，官方 EBITDA 利潤率達 79%；同期標題 ADT 增長 90% 至 HK$249.8B。盈利彈性來自成交流量、上市與數據收費，以及公司與客戶資金收益，但客戶保證金、結算所基金及 CCP 對沖頭寸必須與股東資金嚴格分離。

**English.** HKEX is economically a fixed-cost trading platform, not a financial institution with HK$580.8B of freely deployable assets. FY2025 revenue and other income reached HK$29,161M, attributable profit reached HK$17,754M and the official EBITDA margin reached 79%, while Headline ADT rose 90% to HK$249.8B. Earnings leverage comes from trading activity, listing and data fees, and income on corporate and client funds; client margins, Clearing House Funds and CCP offsetting positions must remain strictly separated from shareholder resources.

**中文。** 六項排雷結果為 **2 綠、3 黃、1 紅**。紅燈來自客戶及結算相關資產佔合併總資產 76.88%；三項黃燈分別為交易及結算費依賴 59.58%、兩類 NII 依賴 17.53%、商譽及其他無形資產佔股東權益 34.29%；兩項綠燈為 EBITDA／總收入 78.17% 與日常 FCF／已付股息 174.13%。

**English.** The six forensic checks produce **two green, three yellow and one red**. Red reflects client and clearing-related assets at 76.88% of consolidated assets. Yellow applies to trading and clearing fee dependence at 59.58%, combined NII dependence at 17.53%, and goodwill plus other intangibles at 34.29% of attributable equity. Green applies to EBITDA/total revenue at 78.17% and recurring FCF/dividends paid at 174.13%.

**中文。** 以五年收入 CAGR 5.0%、目標 EBIT 率 68.0%、WACC 8.6% 及永續增長 3.0% 計算，官方 EBIT 起點的 FCFF 情景為每股 HK$291.00；剔除 Corporate Funds NII 的調整情景為每股 HK$288.67，均低於參考收盤 HK$353.40。這表示在指定跨周期假設下，市場價格包含更高的增長、利潤率或更低折現率預期，不構成單獨交易結論。

**English.** Using five-year revenue CAGR of 5.0%, a 68.0% target EBIT margin, 8.6% WACC and 3.0% terminal growth, the FCFF scenario based on official EBIT produces HK$291.00 per share; removing Corporate Funds NII produces HK$288.67. Both are below the HK$353.40 reference close. Under the specified through-cycle assumptions, the market therefore embeds higher growth, higher margins or a lower discount rate; this is not a standalone trading conclusion.

### 1.1 證據等級與頁碼規則／Evidence Tier and Page Convention

**中文。** 所有財務原數均取自 `HKEX Annual Report 2023`、`HKEX Annual Report 2024` 或 `HKEX Annual Report 2025`。頁碼均為官方印刷頁碼，而非 PDF 瀏覽器頁碼。FY2025 全年、FY2024 全年及 FY2023 全年業績公告用於交叉核對；2026 年中報與第三季公告不進入三年財務數組。

**English.** All reported financial figures come from `HKEX Annual Report 2023`, `HKEX Annual Report 2024` or `HKEX Annual Report 2025`. Page references are official printed pages, not PDF-viewer pages. FY2025, FY2024 and FY2023 final-results announcements provide cross-checks; 2026 interim and third-quarter announcements never enter the three-year financial arrays.

**中文。** 官方披露優先於指令書中的近似描述。三項重要修正為：FY2023 官方利率衝擊是 ±75bp，而非只討論 ±25/±50bp；FY2025 集團商譽 HK$13,274M 中，商品分部為 HK$13,219M、數據及連接分部為 HK$55M，不能全部稱為單一 LME 法律實體商譽；總部投資現金流出是 HK$3,148M，而非籠統的 HK$3.6B 以上。

**English.** Official disclosures override approximate prompt descriptions. Three corrections matter: the FY2023 disclosed rate shock is ±75bp rather than only ±25/±50bp; FY2025 group goodwill of HK$13,274M comprises HK$13,219M in Commodities and HK$55M in Data and Connectivity, so it cannot all be attributed to LME as a standalone legal entity; and the headquarters investing cash outflow is HK$3,148M rather than a generic figure above HK$3.6B.

---

## 二、三年經審計財務報表／Three-Year Audited Financial Statements

### 2.1 合併利潤表／Consolidated Income Statement

| 項目／Item | FY2023 | FY2024 | FY2025 |
|---|---:|---:|---:|
| 收入及其他收益／Revenue and other income | 20,516 | 22,374 | 29,161 |
| 核心業務收入／Core business revenue | 18,941 | 20,559 | 27,103 |
| 保證金及結算所基金 NII／Margin and Clearing House Funds NII | 3,472 | 3,179 | 3,241 |
| 扣除該 NII 後核心收入／Core revenue excluding that NII | 15,469 | 17,380 | 23,862 |
| 公司資金 NII／Corporate Funds NII | 1,487 | 1,748 | 1,870 |
| 基金會捐款收入／HKEX Foundation donation income | 88 | 67 | 188 |
| 交易相關支出／Transaction-related expenses | 247 | 332 | 297 |
| 營運開支／Operating expenses | 5,441 | 5,761 | 6,068 |
| EBITDA | 14,828 | 16,281 | 22,796 |
| 官方 EBITDA 利潤率／Official EBITDA margin | 73% | 74% | 79% |
| 折舊、攤銷及減值／Depreciation, amortisation and impairment | 1,443 | 1,402 | 1,568 |
| 經營溢利（EBIT）／Operating profit (EBIT) | 13,385 | 14,879 | 21,228 |
| EBIT／總收入／EBIT/total revenue | 65.24% | 66.50% | 72.80% |
| 融資成本／Finance costs | 135 | 114 | 96 |
| 合營及聯營業績／JV and associate results | 82 | 88 | 26 |
| 稅前溢利／Profit before taxation | 13,332 | 14,853 | 21,158 |
| 稅項／Taxation | 1,351 | 1,698 | 3,321 |
| 合併年度溢利／Consolidated profit | 11,981 | 13,155 | 17,837 |
| 非控股權益應佔溢利／NCI profit | 119 | 105 | 83 |
| 股東應佔溢利／Attributable profit | 11,862 | 13,050 | 17,754 |
| 攤薄 EPS（港元）／Diluted EPS (HKD) | 9.36 | 10.29 | 14.01 |
| 股份薪酬／Share-based compensation | 399 | 390 | 361 |
| 平均權益 ROE／ROE on average attributable equity | 23.47% | 24.81% | 31.70% |

**來源／Source：** `HKEX Annual Report 2023` 合併利潤表，官方印刷第 133 頁；`HKEX Annual Report 2024` 合併利潤表，官方印刷第 140 頁；`HKEX Annual Report 2025` 合併利潤表，官方印刷第 141 頁；三份年報主要財務數據均為官方印刷第 8–9 頁。／`HKEX Annual Report 2023`, Consolidated Income Statement, printed p.133; `HKEX Annual Report 2024`, Consolidated Income Statement, printed p.140; `HKEX Annual Report 2025`, Consolidated Income Statement, printed p.141; Key Financials in all three reports, printed pp.8–9.

**中文勾稽。** `核心業務收入＋公司資金 NII＋捐款收入＝收入及其他收益`；`扣除保證金及結算所基金 NII 後核心收入＋該 NII＝核心業務收入`；`收入及其他收益－交易相關支出－營運開支＝EBITDA`；`EBITDA－折舊、攤銷及減值＝經營溢利`；`稅前溢利－稅項＝合併年度溢利`；`合併年度溢利－NCI＝股東應佔溢利`，三年均無差額。

**English reconciliation.** Core business revenue plus Corporate Funds NII plus donation income equals revenue and other income. Fee-based core revenue plus Margin and Clearing House Funds NII equals core business revenue. Revenue less transaction-related expenses and operating expenses equals EBITDA. EBITDA less depreciation, amortisation and impairment equals operating profit. Profit before tax less taxation equals consolidated profit, and consolidated profit less NCI equals attributable profit, with no residual in any year.

**中文口徑。** 官方 EBITDA 利潤率的分母是「收入及其他收益減交易相關支出」，所以 FY2025 為 79%。排雷第五項按指令使用總收入作分母，得到 78.17%。官方經營溢利包含 Corporate Funds NII；FY2025 折舊、攤銷及減值 HK$1,568M 包含 HK$55M 商譽減值，不能改寫為純折舊攤銷。

**English convention.** The official EBITDA-margin denominator is revenue and other income less transaction-related expenses, producing 79% in FY2025. Forensic check five uses total revenue as instructed, producing 78.17%. Official operating profit includes Corporate Funds NII. FY2025 depreciation, amortisation and impairment of HK$1,568M includes HK$55M of goodwill impairment and must not be relabelled as pure D&A.

### 2.2 五大分部與經營槓桿／Five Segments and Operating Leverage

| 分部／Segment | FY2023 收入／Revenue | FY2023 EBITDA | FY2024 收入／Revenue | FY2024 EBITDA | FY2025 收入／Revenue | FY2025 EBITDA |
|---|---:|---:|---:|---:|---:|---:|
| 現貨／Cash | 8,164 | 7,027 | 9,422 | 8,169 | 14,704 | 13,398 |
| 股本證券及金融衍生產品／Equity and Financial Derivatives | 6,502 | 5,403 | 6,204 | 4,990 | 6,863 | 5,597 |
| 商品／Commodities | 2,188 | 980 | 2,788 | 1,574 | 3,171 | 1,822 |
| 數據及連接／Data and Connectivity | 2,073 | 1,635 | 2,126 | 1,692 | 2,270 | 1,834 |
| 公司項目／Corporate Items | 1,589 | (217) | 1,834 | (144) | 2,153 | 145 |
| 合計／Total | 20,516 | 14,828 | 22,374 | 16,281 | 29,161 | 22,796 |

**來源／Source：** `HKEX Annual Report 2023` 附注 4，官方印刷第 143 頁；`HKEX Annual Report 2024` 附注 4，官方印刷第 150 頁；`HKEX Annual Report 2025` 附注 4，官方印刷第 151–152 頁。／`HKEX Annual Report 2023`, note 4, printed p.143; `HKEX Annual Report 2024`, note 4, printed p.150; `HKEX Annual Report 2025`, note 4, printed pp.151–152.

**中文。** 五項分部收入及 EBITDA 均逐年精確加總至集團總額。FY2025 現貨分部貢獻收入 HK$14,704M 及 EBITDA HK$13,398M，是 ADT 上升轉化為盈利的主要渠道；公司項目 EBITDA 由負轉正，亦受 Corporate Funds 收益影響。高利润不代表無周期：衍生品分部 FY2024 收入與 EBITDA 均曾下降。

**English.** Segment revenue and EBITDA sum exactly to group totals in every year. In FY2025, Cash contributed HK$14,704M of revenue and HK$13,398M of EBITDA, making it the principal channel through which higher ADT became profit. Corporate Items EBITDA also turned positive, influenced by Corporate Funds income. High margins do not remove cyclicality: Derivatives revenue and EBITDA both declined in FY2024.

### 2.3 資產負債表與資金屬性／Balance Sheet and Ownership of Funds

| 項目／Item | FY2023 | FY2024 | FY2025 |
|---|---:|---:|---:|
| 公司資金現金及等價物／Corporate Funds cash and equivalents | 10,286 | 15,045 | 20,676 |
| 公司資金 FVOCI＋攤餘成本債務資產／Corporate Funds FVOCI + amortised-cost debt assets | 17,565 | 14,277 | 16,845 |
| 外部組合／External Portfolio | 6,568 | 7,229 | 1,376 |
| 非上市股權／Unlisted equity securities | 393 | 329 | 496 |
| 公司資金總額／Total Corporate Funds | 34,812 | 36,880 | 39,393 |
| 合併現金及等價物／Consolidated cash and equivalents | 125,107 | 134,365 | 182,724 |
| 保證金及結算所基金金融資產／Margin and Clearing House Funds financial assets | 189,422 | 197,182 | 283,363 |
| 衍生金融工具資產／Derivative financial assets | 58,127 | 67,747 | 160,608 |
| A 股預付款及抵押／A-share prepayments and collateral | 2,733 | 2,175 | 2,549 |
| 商譽／Goodwill | 13,371 | 13,297 | 13,274 |
| 其他無形資產／Other intangible assets | 5,908 | 6,308 | 6,664 |
| 固定資產／Fixed assets | 1,553 | 1,504 | 1,822 |
| 使用權資產／Right-of-use assets | 1,484 | 1,174 | 3,134 |
| 合併總資產／Consolidated total assets | 341,179 | 381,629 | 580,775 |
| 保證金及結算參與者負債／Margin and clearing participant liabilities | 198,120 | 215,981 | 303,234 |
| 銀行借款／Bank borrowings | 0 | 0 | 0 |
| 非控股權益書面認沽期權負債／Written put options to NCI | 447 | 452 | 398 |
| 租賃負債／Lease liabilities | 1,604 | 1,294 | 851 |
| 合併總負債／Consolidated total liabilities | 289,383 | 327,222 | 522,046 |
| 股東應佔權益／Attributable equity | 51,344 | 53,852 | 58,147 |
| 總權益／Total equity | 51,796 | 54,407 | 58,729 |

**來源／Source：** 三份年報合併財務狀況表，官方印刷第 135、142、143 頁；附注 21–25 公司資金，2023 年第 157–164 頁、2024 及 2025 年第 165–173 頁；附注 30 商譽，第 173、183、183 頁；附注 38–39 租賃與借款，第 182–183、192–193、192–193 頁；`HKEX Annual Report 2025` 財務回顧（B）及附注 33、37，第 76、188、191 頁。／Consolidated Statements of Financial Position in the three reports, printed pp.135, 142 and 143; notes 21–25 on Corporate Funds, pp.157–164 for 2023 and pp.165–173 for 2024 and 2025; note 30 on goodwill, pp.173, 183 and 183; notes 38–39 on leases and borrowings, pp.182–183, 192–193 and 192–193; `HKEX Annual Report 2025`, Financial Review (B) and notes 33 and 37, pp.76, 188 and 191.

**中文。** 合併現金 HK$182,724M 不是公司自有現金。淨現金橋只採 Corporate Funds 的現金、FVOCI 與攤餘成本債務金融資產；後兩者包含非流動債券及其他金融資產，因此該構建欄不是官方單一「短期投資」報表行。外部組合及非上市股權保留在公司資金總額對賬中，但不加進淨現金。資產負債表 `Borrowings` HK$398M 是 OTC Clear 非控股權益書面認沽期權等，不是銀行借款，故銀行借款為零。

**English.** Consolidated cash of HK$182,724M is not corporate cash. The net-cash bridge uses only Corporate Funds cash, FVOCI and amortised-cost debt financial assets. The latter two include non-current bonds and other financial assets, so the constructed field is not an official single short-term-investments line. The External Portfolio and unlisted equities remain in the total Corporate Funds reconciliation but are excluded from net cash. Balance-sheet Borrowings of HK$398M represent items including written put options to OTC Clear non-controlling interests, not bank debt; bank borrowings are therefore zero.

### 2.4 現金流、總部購置與股息／Cash Flow, Headquarters and Dividends

| 項目／Item | FY2023 | FY2024 | FY2025 |
|---|---:|---:|---:|
| 經營活動現金流入淨額／Net operating cash inflow | 11,500 | 12,774 | 25,627 |
| 日常固定及無形資產現金購置／Recurring fixed and intangible purchases | 1,386 | 1,604 | 1,733 |
| 總部購置現金流出／Headquarters acquisition outflow | 0 | 0 | 3,148 |
| 日常自由現金流／Recurring FCF | 10,114 | 11,170 | 23,894 |
| 扣除總部後自由現金流／FCF after headquarters outflow | 10,114 | 11,170 | 20,746 |
| 已付股東股息／Dividends paid to shareholders | 10,316 | 10,416 | 13,722 |
| 宣派股息總額（未扣信託）／Gross declared dividends | 10,662 | 11,740 | 15,873 |
| 官方派息率／Official payout ratio | 90% | 90% | 90% |
| 每股股息（港元）／DPS (HKD) | 8.41 | 9.26 | 12.52 |
| 股份獎勵計劃購股支出／Share Award Scheme purchases | 448 | 481 | 512 |

**來源／Source：** 三份年報合併現金流量表，官方印刷第 137、144、145 頁；`HKEX Annual Report 2024` 附注 18–19，第 164 頁；`HKEX Annual Report 2025` 附注 18–19，第 164 頁、附注 52，第 208 頁；總部業務回顧及附注 27、31–32，第 70、175、186–187 頁。／Consolidated Statements of Cash Flows in the three reports, printed pp.137, 144 and 145; `HKEX Annual Report 2024`, notes 18–19, p.164; `HKEX Annual Report 2025`, notes 18–19, p.164 and note 52, p.208; headquarters Business Review and notes 27 and 31–32, pp.70, 175 and 186–187.

**中文。** FY2025 經營現金流 HK$25,627M 包含外部基金經理贖回淨額 HK$5,772M，不能全數解讀為核心業務經常性現金創造。總部總對價為 HK$6.3B，全部由 Corporate Funds 支付，2025–2027 年分階段完成；截至 2025 年末已完成 HK$2.5B 部分。投資現金流出 HK$3,148M 可精確調節為已資本化總部資產 HK$2,433M 加收購預付款 HK$715M。HK$2,433M 再分為土地使用權溢價 HK$2,332M、物業使用權資產 HK$34M 及固定資產 HK$67M。

**English.** FY2025 operating cash flow of HK$25,627M includes HK$5,772M of net External Portfolio redemptions and cannot be wholly interpreted as recurring core cash generation. The total headquarters consideration is HK$6.3B, funded entirely by Corporate Funds, with phased completion during 2025–2027; HK$2.5B had been completed by end-2025. The HK$3,148M investing outflow reconciles exactly to HK$2,433M of capitalised headquarters assets plus HK$715M of acquisition prepayments. The HK$2,433M comprises HK$2,332M of land lease premium, HK$34M of property right-of-use assets and HK$67M of fixed assets.

**中文。** 年度資本開支 HK$4,296M、已資本化資產 HK$2,433M、收購預付款 HK$715M 與投資現金流出 HK$3,148M 是不同口徑。日常 FCF 燈號只扣日常現金資本開支；另列扣除總部後 FCF HK$20,746M，避免把一次性總部支出隱藏或重複扣除。官方 90% 派息率剔除 HKEX Foundation 財務業績，不能單以宣派股息除以股東利潤取代。

**English.** Annual capital expenditure of HK$4,296M, capitalised assets of HK$2,433M, acquisition prepayments of HK$715M and the HK$3,148M investing outflow are distinct measures. The recurring FCF check deducts only recurring cash capital expenditure; FCF after the headquarters outflow is separately shown at HK$20,746M, preventing either concealment or double deduction. The official 90% payout ratio excludes HKEX Foundation's financial results and cannot be replaced by simply dividing declared dividends by attributable profit.

---

## 三、成交量、互聯互通與利率周期／Volumes, Stock Connect and the Rate Cycle

### 3.1 核心營運指標／Core Operating Indicators

| 指標／Indicator | FY2023 | FY2024 | FY2025 |
|---|---:|---:|---:|
| 標題 ADT（HK$B）／Headline ADT (HK$B) | 105.0 | 131.8 | 249.8 |
| 南向 ADT（HK$B）／Southbound ADT (HK$B) | 31.1 | 48.2 | 121.1 |
| 北向 ADT（RMBB）／Northbound ADT (RMBB) | 108.3 | 150.1 | 212.4 |
| 期貨及期權 ADV（千張）／Futures and options ADV ('000 contracts) | 1,354 | 1,551 | 1,663 |
| LME 收費 ADV（千手）／LME chargeable ADV ('000 lots) | 562 | 664 | 717 |
| IPO 集資額（HK$B）／IPO funds raised (HK$B) | 46.3 | 88.0 | 286.9 |

**來源／Source：** `HKEX Annual Report 2024` 主要市場統計及現貨／衍生品分部，官方印刷第 9、47、57–59 頁；`HKEX Annual Report 2025` 相同章節，官方印刷第 9、47、57–59 頁。／`HKEX Annual Report 2024`, Key Market Statistics and Cash/Derivatives segments, printed pp.9, 47 and 57–59; `HKEX Annual Report 2025`, corresponding sections, printed pp.9, 47 and 57–59.

**中文。** 南向及北向 ADT 均包括買入與賣出；南向 ADT 已包含於標題 ADT，不可重複相加。衍生品 ADV 採官方總期貨及期權圖表原數，因四捨五入不一定等於期貨交易所 ADV 與股票期權 ADV 的表列數之和。FY2025 IPO 集資額 HK$286.9B 是主板 HK$286.8B 加 GEM HK$0.1B 的算術合計。

**English.** Southbound and Northbound ADT include both buy and sell trades; Southbound ADT is already included in Headline ADT and must not be added again. Derivatives ADV uses the official total futures-and-options chart, which need not equal the displayed Futures Exchange and stock-options component sum because of rounding. FY2025 IPO funds raised of HK$286.9B is the arithmetic sum of Main Board HK$286.8B and GEM HK$0.1B.

### 3.2 四類保證金與結算所基金／Four Margin and Clearing House Fund Pools

| 資金池／Pool | 指標／Measure | FY2023 | FY2024 | FY2025 |
|---|---|---:|---:|---:|
| 香港保證金／HK Margin Funds | 平均規模／Average size | 109.0 | 109.1 | 144.4 |
|  | NII | 2,937 | 2,512 | 2,577 |
|  | 收益率／Yield | 2.69% | 2.30% | 1.78% |
| 香港結算所基金／HK Clearing House Funds | 平均規模／Average size | 12.5 | 15.8 | 22.4 |
|  | NII | 345 | 455 | 415 |
|  | 收益率／Yield | 2.77% | 2.87% | 1.86% |
| LME Clear 保證金／LME Clear Margin Funds | 平均規模／Average size | 79.6 | 69.1 | 69.6 |
|  | NII | 168 | 185 | 224 |
|  | 收益率／Yield | 0.21% | 0.27% | 0.32% |
| LME Clear 結算所基金／LME Clear Clearing House Funds | 平均規模／Average size | 10.1 | 10.2 | 8.8 |
|  | NII | 22 | 27 | 25 |
|  | 收益率／Yield | 0.22% | 0.27% | 0.28% |
| 合計／Total | 平均規模／Average size | 211.2 | 204.2 | 245.2 |
|  | NII | 3,472 | 3,179 | 3,241 |
|  | 收益率／Yield | 1.64% | 1.56% | 1.32% |

**來源／Source：** `HKEX Annual Report 2023` 財務回顧（B），官方印刷第 72 頁；`HKEX Annual Report 2024` 財務回顧（A），第 73–74 頁；`HKEX Annual Report 2025` 財務回顧（A），第 74–75 頁。／`HKEX Annual Report 2023`, Financial Review (B), printed p.72; `HKEX Annual Report 2024`, Financial Review (A), pp.73–74; `HKEX Annual Report 2025`, Financial Review (A), pp.74–75.

**中文。** 四類資金池的平均規模與 NII 逐年精確加總至官方合計。FY2025 平均規模增長至 HK$245.2B，但收益率由 FY2023 的 1.64% 降至 1.32%，NII 因而低於 FY2023。這說明「資金池變大」不能機械推導為「利息利潤上升」。

**English.** Average size and NII across the four pools sum exactly to official totals in each year. Average size increased to HK$245.2B in FY2025, but yield declined from 1.64% in FY2023 to 1.32%, leaving NII below FY2023. Larger pools therefore do not mechanically imply higher interest profit.

### 3.3 公司資金收益與利率敏感度／Corporate Funds Income and Rate Sensitivity

| 公司資金項目／Corporate Funds item | FY2023 | FY2024 | FY2025 |
|---|---:|---:|---:|
| 平均規模（HK$B）／Average size (HK$B) | 34.2 | 34.4 | 37.0 |
| 外部組合收益／External Portfolio income | 421 | 447 | 269 |
| 非上市股權收益或虧損／Unlisted equity income or loss | (253) | (62) | 167 |
| 現金及銀行存款收益／Cash and bank deposit income | 1,239 | 1,120 | 800 |
| 債務證券收益／Debt securities income | 66 | 256 | 507 |
| 匯兌收益或虧損／Exchange gains or losses | 14 | (13) | 127 |
| 總 NII／Total NII | 1,487 | 1,748 | 1,870 |
| 收益率／Return | 4.35% | 5.09% | 5.06% |

**來源／Source：** `HKEX Annual Report 2024` 公司項目，官方印刷第 68–69 頁；`HKEX Annual Report 2025` 公司項目，官方印刷第 68–69 頁。／`HKEX Annual Report 2024`, Corporate Items, printed pp.68–69; `HKEX Annual Report 2025`, Corporate Items, printed pp.68–69.

| 年度／Year | 官方衝擊／Official shock | 利率上升對稅後利潤影響／PAT effect of rate rise | 利率上升對其他權益組成影響／Other-equity effect of rate rise |
|---|---:|---:|---:|
| FY2023 | ±75bp | +242 | (85) |
| FY2024 | ±50bp | +149 | (111) |
| FY2025 | ±25bp | +15 | (126) |

**來源／Source：** 三份年報附注 53(a)(iv)，官方印刷第 204、214、213 頁。／Note 53(a)(iv) in the three annual reports, printed pp.204, 214 and 213.

**中文。** 上表是集團「投資基金以外的投資」利率風險披露，不是四類資金池 NII 的專項敏感度。利率下降時，稅後利潤影響符號相反，其他權益組成亦相反。年報沒有披露四類資金池各自或合計的獨立 ±25/±50bp NII 敏感度，故不以平均基金規模作線性估算。高利率可托底利潤，降息可支持成交，但兩者的時間與幅度不固定，不能宣稱完全自然對沖。

**English.** The table is the Group's interest-rate-risk disclosure for investments other than investment funds, not standalone NII sensitivity for the four pools. A rate decline reverses the sign of both profit-after-tax and other-equity effects. The reports do not disclose standalone ±25/±50bp NII sensitivity for the pools individually or in aggregate, so no linear estimate is made from average balances. High rates can support earnings and lower rates can support turnover, but timing and magnitude differ; the relationship is not a complete natural hedge.

---

## 四、客戶資金隔離與公司淨現金橋／Client-Funds Isolation and Corporate Net-Cash Bridge

### 4.1 合併總資產的雙邊虛增／Gross-Up Within Consolidated Assets

| 排雷組成／Gross-up component | FY2023 | FY2024 | FY2025 |
|---|---:|---:|---:|
| 保證金及結算所基金金融資產／Margin and Clearing House Funds financial assets | 189,422 | 197,182 | 283,363 |
| 衍生金融工具資產／Derivative financial assets | 58,127 | 67,747 | 160,608 |
| A 股預付款及抵押／A-share prepayments and collateral | 2,733 | 2,175 | 2,549 |
| 客戶及結算相關資產合計／Total client and clearing-related assets | 250,282 | 267,104 | 446,520 |
| 合併總資產／Consolidated total assets | 341,179 | 381,629 | 580,775 |
| 佔總資產／Share of total assets | 73.36% | 69.99% | 76.88% |

**中文。** FY2025 分子為 `247,555＋35,808＋160,608＋2,549＝446,520`，其中保證金金融資產 HK$247,555M 與結算所基金總資產 HK$35,808M 合為 HK$283,363M。排雷分子還包括 CCP 衍生金融工具與 A 股抵押，不能只用 HK$283,363M。這些資產對應參與者責任與結算安排，不是普通股股東可自由分配的資源。

**English.** The FY2025 numerator is `247,555 + 35,808 + 160,608 + 2,549 = 446,520`. Margin Funds financial assets of HK$247,555M and gross Clearing House Funds assets of HK$35,808M combine to HK$283,363M. The forensic numerator additionally includes CCP derivatives and A-share collateral, so HK$283,363M alone is insufficient. These assets support participant obligations and clearing arrangements; they are not resources freely distributable to ordinary shareholders.

**來源／Source：** `HKEX Annual Report 2025` 財務回顧（B）按資金劃分的重大金融資產及負債、附注 33 及 37，官方印刷第 76、188、191 頁；FY2023／FY2024 對應章節為第 71、178、181 頁及第 75、188、191 頁。／`HKEX Annual Report 2025`, Financial Review (B), Significant Financial Assets and Financial Liabilities by Funds, notes 33 and 37, printed pp.76, 188 and 191; corresponding FY2023/FY2024 disclosures are pp.71, 178, 181 and pp.75, 188, 191.

### 4.2 只屬股東的淨現金／Shareholder-Only Net Cash

| 淨現金橋／Net-cash bridge | FY2023 | FY2024 | FY2025 |
|---|---:|---:|---:|
| 公司資金現金及等價物／Corporate Funds cash and equivalents | 10,286 | 15,045 | 20,676 |
| 加：FVOCI＋攤餘成本債務資產／Add: FVOCI + amortised-cost debt assets | 17,565 | 14,277 | 16,845 |
| 減：銀行借款／Less: bank borrowings | 0 | 0 | 0 |
| 減：租賃負債／Less: lease liabilities | 1,604 | 1,294 | 851 |
| 公司淨現金／Corporate net cash | 26,247 | 28,028 | 36,670 |
| 公司資金總額對賬／Total Corporate Funds reconciliation | 34,812 | 36,880 | 39,393 |
| 合併現金（不進橋）／Consolidated cash excluded from bridge | 125,107 | 134,365 | 182,724 |

**中文。** 固定公式為 `cashAndEquivalents＋termDepositsAndShortTermInvestments－bankBorrowingsTotal－leaseLiabilitiesTotal_IFRS16`。FY2025 為 `20,676＋16,845－0－851＝36,670`。公司資金總額另以 `20,676＋16,845＋1,376＋496＝39,393` 對賬。受限現金與債務證券仍在 Corporate Funds 附注內，現金流量表期末現金則另有扣減受限現金的口徑，不可混用。

**English.** The fixed formula is `cashAndEquivalents + termDepositsAndShortTermInvestments - bankBorrowingsTotal - leaseLiabilitiesTotal_IFRS16`. FY2025 gives `20,676 + 16,845 - 0 - 851 = 36,670`. Total Corporate Funds separately reconcile as `20,676 + 16,845 + 1,376 + 496 = 39,393`. Restricted cash and debt securities remain within the Corporate Funds note, while period-end cash in the cash-flow statement separately deducts restricted cash; the two conventions are not interchangeable.

**中文。** 此橋選擇不計外部組合與非上市股權，並不包括客戶資金。債務金融資產中含非流動部分，這是為前端固定公式建立的明確構建口徑，而非將其偽稱為官方短期投資行。若採更狹隘僅流動資產口徑，應另作情景，不得覆寫三年一致的公司資金橋。

**English.** This bridge excludes the External Portfolio, unlisted equities and all client funds. Debt financial assets include non-current components; this is an explicitly constructed input for the fixed front-end formula, not a claim that the official statement presents them all as short-term investments. A narrower current-assets-only approach belongs in a separate scenario and must not overwrite the consistent three-year Corporate Funds bridge.

---

## 五、商譽、LME 減值與鎳事件治理／Goodwill, LME Impairment and Nickel-Event Governance

### 5.1 無形資產與測試假設／Intangible Assets and Testing Assumptions

| 項目／Item | FY2023 | FY2024 | FY2025 |
|---|---:|---:|---:|
| 集團商譽／Group goodwill | 13,371 | 13,297 | 13,274 |
| 商品分部商譽／Commodities segment goodwill | 13,262 | 13,192 | 13,219 |
| 數據及連接分部商譽／Data and Connectivity goodwill | 109 | 105 | 55 |
| 其他無形資產／Other intangible assets | 5,908 | 6,308 | 6,664 |
| 商譽＋其他無形資產／Goodwill + other intangibles | 19,279 | 19,605 | 19,938 |
| 佔股東權益／Share of attributable equity | 37.55% | 36.41% | 34.29% |
| 商品未來五年平均 EBITDA 率假設／Commodities average next-five-year EBITDA margin | 55% | 56% | 61% |
| 商品永續增長假設／Commodities terminal growth | 3% | 3% | 3% |
| 商品折現率假設／Commodities discount rate | 8% | 8% | 8% |

**來源／Source：** `HKEX Annual Report 2023` 附注 30，官方印刷第 173–174 頁；`HKEX Annual Report 2024` 附注 30，第 183–184 頁；`HKEX Annual Report 2025` 附注 30，第 183–185 頁。／`HKEX Annual Report 2023`, note 30, printed pp.173–174; `HKEX Annual Report 2024`, note 30, pp.183–184; `HKEX Annual Report 2025`, note 30, pp.183–185.

**中文。** 商品分部包括 LME、LME Clear 及 QME；商譽與商標按經營分部監察，不能進一步硬分為單一 LME 法律實體。其他無形資產包括商標、客戶關係與軟件系統，集團軟件不可全部標作 LME 軟件。FY2025 商品分部使用價值高於賬面值，未確認商譽或商標減值；HK$55M 減值屬數據及連接分部的 BayConnect，而非商品分部。

**English.** Commodities comprises LME, LME Clear and QME. Goodwill and tradenames are monitored at operating-segment level and cannot be arbitrarily assigned to LME as a standalone legal entity. Other intangibles include tradenames, customer relationships and software systems; group software must not all be labelled LME software. In FY2025, Commodities value in use exceeded carrying amount and no goodwill or tradename impairment was recognised. The HK$55M impairment relates to BayConnect in Data and Connectivity, not Commodities.

**中文。** FY2023 的敏感度披露顯示，若 LME 交易及結算費較預測低 17%，或折現率升至 10%，可收回金額會低於賬面值；FY2024 對應為費用低 23% 或折現率升至 11%。FY2025 披露改為合理可能變動不影響無減值結論。假設改善值得記錄，但 8% 折現率及 3% 永續增長仍是重要估值判斷。

**English.** FY2023 sensitivity disclosed that a 17% shortfall in LME trading and clearing fees, or a 10% discount rate, would reduce recoverable amount below carrying amount; FY2024 corresponding thresholds were a 23% fee shortfall or an 11% discount rate. FY2025 instead states that reasonably possible changes would not alter the no-impairment conclusion. The improved headroom is relevant, but the 8% discount rate and 3% terminal growth remain significant valuation judgements.

### 5.2 鎳事件時間線與財務處理／Nickel-Event Timeline and Accounting Treatment

| 日期／Date | 事件與會計處理／Event and accounting treatment |
|---|---|
| 2023-11-29 | 英國高等法院在所有理由上判 LME 與 LME Clear 勝訴；FY2023 未作撥備，亦未確認成本回收應收款。／The English High Court found for LME and LME Clear on all grounds; no provision or cost-recovery receivable was recognised in FY2023. |
| 2024-10 | 上訴法院駁回 Elliott 上訴，其後最高法院拒絕上訴許可；FY2024 無需撥備。／The Court of Appeal dismissed Elliott's appeal and the Supreme Court subsequently refused permission to appeal; no FY2024 provision was required. |
| 2025-01-29 | 英國最高法院拒絕 Elliott 上訴許可，司法覆核結束；三項相關 HRA 申索其後全部撤回。／The UK Supreme Court refused Elliott permission to appeal, concluding the judicial review; all three related HRA claims were subsequently withdrawn. |
| 2025-03-20 | LME 與 FCA 達成和解，執法調查結束；FY2025 已付罰款 HK$90M。／LME reached a settlement with the FCA, closing the enforcement investigation; a HK$90M fine was paid in FY2025. |

**來源／Source：** `HKEX Annual Report 2023` 附注 49(d)，官方印刷第 196 頁；`HKEX Annual Report 2024` 附注 49(d)，第 206 頁；`HKEX Annual Report 2025` 業務回顧 LME、財務摘要及附注 49，第 8、66、205 頁。／`HKEX Annual Report 2023`, note 49(d), printed p.196; `HKEX Annual Report 2024`, note 49(d), p.206; `HKEX Annual Report 2025`, LME Business Review, Financial Highlights and note 49, pp.8, 66 and 205.

**中文。** 年報審閱段落披露港元罰款 HK$90M，但沒有披露英鎊金額，因此不自行換算或引用外部數字。FY2024 法律費用回收 HK$60M 與 FY2025 罰款 HK$90M 均屬鎳事件相關的非經常項目，分析營運開支趨勢時應單獨識別。

**English.** The reviewed annual-report passages disclose a HK$90M fine but no GBP amount, so no conversion or external figure is substituted. The FY2024 legal-cost recovery of HK$60M and FY2025 fine of HK$90M are non-recurring nickel-event items and should be separately identified when analysing operating-expense trends.

---

## 六、六項 CPA 排雷結果／Six CPA Forensic Checks

| 排雷／Check | FY2023 | FY2024 | FY2025 | 門檻／Threshold | FY2025 燈號／Status |
|---|---:|---:|---:|---|---|
| 客戶及結算相關資產／總資產／Client and clearing assets/total assets | 73.36% | 69.99% | 76.88% | 綠 ≤50%；黃 ≤75%／Green ≤50%; yellow ≤75% | **紅／Red** |
| 交易及結算費／總收入／Trading and clearing fees/revenue | 48.58% | 53.21% | 59.58% | 綠 ≤45%；黃 ≤60%／Green ≤45%; yellow ≤60% | **黃／Yellow** |
| 兩類 NII／總收入／Combined NII/revenue | 24.17% | 22.02% | 17.53% | 綠 ≤15%；黃 ≤25%／Green ≤15%; yellow ≤25% | **黃／Yellow** |
| 商譽及其他無形資產／股東權益／Goodwill and intangibles/equity | 37.55% | 36.41% | 34.29% | 綠 ≤25%；黃 ≤40%／Green ≤25%; yellow ≤40% | **黃／Yellow** |
| EBITDA／總收入／EBITDA/revenue | 72.28% | 72.77% | 78.17% | 綠 ≥72%；黃 ≥65%／Green ≥72%; yellow ≥65% | **綠／Green** |
| 日常 FCF／已付股息／Recurring FCF/dividends paid | 98.04% | 107.24% | 174.13% | 綠 ≥100%；黃 ≥85%／Green ≥100%; yellow ≥85% | **綠／Green** |

**中文。** 燈號完全按 FY2025 精確值及指定邊界判定，邊界值屬較好一燈。FY2023 日常 FCF 覆蓋率低於 100% 但高於 85%，顯示高派息覆蓋並非每年天然為綠；FY2025 大幅改善包含經營現金流與成交活動增長，但仍須注意外部組合贖回。

**English.** Status is determined solely from precise FY2025 values and the specified boundaries, with boundary values assigned to the better status. FY2023 recurring FCF coverage was below 100% but above 85%, demonstrating that high-payout coverage is not automatically green every year. FY2025 improved substantially with operating cash flow and trading activity, although External Portfolio redemptions still require attention.

**中文補充。** 若 FY2025 再扣總部現金流出 HK$3,148M，股息覆蓋率為 `20,746／13,722＝151.19%`，仍為綠燈。此補充口徑不取代指令指定的日常 CapEx 燈號，兩者並列以避免選擇性呈列。

**English supplement.** Deducting the FY2025 headquarters outflow of HK$3,148M gives dividend coverage of `20,746 / 13,722 = 151.19%`, still green. This supplemental measure does not replace the instructed recurring-CapEx status; presenting both avoids selective disclosure.

---

## 七、管理層承諾兌現審核／Management Commitment Verification

**評分規則／Scoring rule：** `exceeded/met＝100`，`partial＝50`，`missed/delayed＝0`；`ongoing/pending` 不進分子或分母。每項只按原始範圍評分，其後擴展不反向改寫原承諾。／`exceeded/met = 100`, `partial = 50`, `missed/delayed = 0`; `ongoing/pending` enter neither numerator nor denominator. Each item is assessed on its original scope, and later expansion does not rewrite the original commitment.

| ID | 承諾與目標／Commitment and target | 實際結果／Actual result | 狀態／Status | 核心官方證據／Principal official evidence |
|---|---|---|---|---|
| P01 | 2023 年落實股票擴容、交易日曆優化及 Synapse。／Deliver stock expansion, calendar enhancement and Synapse in 2023. | 分別於 2023-03-13、04-24、10-09 生效。／Effective on 13 March, 24 April and 9 October 2023. | **met／達成** | `HKEX Annual Report 2023`，Stock Connect，印刷第 50 頁。／Stock Connect, printed p.50. |
| P02 | 推進 REITs 納入互聯互通及南向人民幣櫃台。／Advance REIT inclusion and Southbound RMB counters. | 截至 2026-03-09 仍屬推進中的潛在優化，未確認正式實施。／Still described as potential enhancements on 9 March 2026, without confirmed implementation. | **ongoing／進行中** | `HKEX Annual Report 2024`，CEO Review，第 22 頁；`Stock Connect 2025 Review`，HTML 不分頁。／CEO Review, p.22; Stock Connect 2025 Review, unpaginated HTML. |
| P03 | 2025 年 1 月接受國債及政策性銀行債作北向互換通抵押品。／Accept CGBs and Policy Bank Bonds as Northbound Swap Connect collateral in January 2025. | 2025-01-13 生效；3 月擴至所有 OTC Clear 產品屬後續擴展。／Effective 13 January 2025; March expansion to all OTC Clear products was subsequent. | **met／達成** | `HKEX Annual Report 2024`，第 22 頁；HKEX 2025-03-19 新聞稿；`HKEX Annual Report 2025`，第 63 頁。／2024 report p.22; HKEX release dated 19 March 2025; 2025 report p.63. |
| P04 | 2024-09-23 實施惡劣天氣交易。／Implement Severe Weather Trading on 23 September 2024. | 按期實施；2025 年報確認七次惡劣天氣均維持開市。／Implemented on time; the 2025 report confirms markets stayed open through seven events. | **met／達成** | HKEX 2024-06-18 新聞稿；`HKEX Annual Report 2024`，第 52 頁；`HKEX Annual Report 2025`，第 22 頁。／HKEX release dated 18 June 2024; 2024 report p.52; 2025 report p.22. |
| P05 | 新上市申請最多兩輪意見及 40 營業日框架。／At most two comment rounds and a 40-business-day framework for new listings. | 2024 發出意見時間中位數由 45 降至 30 營業日，但非逐案合規證據。／Median comment time fell from 45 to 30 business days in 2024, but this is not case-level compliance evidence. | **met／達成** | HKEX／SFC 2024-10-18 聯合聲明；`HKEX Annual Report 2024`，IPO Processing，第 56 頁。／HKEX/SFC joint statement dated 18 October 2024; 2024 report, IPO Processing, p.56. |
| P06 | 建立並持續運作 18A／18C 上市渠道。／Establish and maintain Chapter 18A/18C listing pathways. | 18C 於 2023 引入，2024 首家上市；2025 有 21 家 Chapter 18 系列公司上市。／Chapter 18C launched in 2023 and produced its first listing in 2024; 21 Chapter 18 series companies listed in 2025. | **met／達成** | `HKEX Annual Report 2023`，第 50 頁；2024 年報第 53 頁；2025 年報第 22、53 頁。／2023 report p.50; 2024 report p.53; 2025 report pp.22 and 53. |
| P07 | 2025-05-06 推出 TECH 及 18A／18C 保密申請。／Launch TECH and confidential Chapter 18A/18C filing on 6 May 2025. | 兩項均按期推出；2026 擴展屬後續優化。／Both launched on time; 2026 expansion was a subsequent enhancement. | **met／達成** | HKEX／SFC 2025-05-06 聯合公告；`HKEX Annual Report 2025`，第 55 頁；2026 Q3 公告第 11 頁。／HKEX/SFC joint announcement dated 6 May 2025; 2025 report p.55; 2026 Q3 announcement p.11. |
| P08 | 暫定 2025 上半年刊發 IPO 價格發現及公開市場諮詢總結。／Tentatively publish IPO price-discovery and open-market conclusions in 1H 2025. | 2025-08-01 公布、08-04 生效，完成但晚於目標窗口。／Published 1 August and effective 4 August 2025: delivered after the target window. | **delayed／延遲** | `HKEX Annual Report 2024`，第 55 頁；HKEX 2025-08-01 新聞稿；2025 年報第 55 頁。／2024 report p.55; HKEX release dated 1 August 2025; 2025 report p.55. |
| P09 | FY2023–FY2025 維持 90% 派息率。／Maintain a 90% payout ratio through FY2023–FY2025. | 三年均為 90%；DPS 為 8.41、9.26、12.52 港元。／90% in all years; DPS was HK$8.41, HK$9.26 and HK$12.52. | **met／達成** | 三份年報主要財務數據，均為印刷第 9 頁；2025 年報附注 52，第 208 頁。／Key Financials in all three reports, printed p.9; 2025 report note 52, p.208. |
| P10 | 2025 年 3 月推出 LMEselect v10。／Launch LMEselect v10 in March 2025. | 2025-03-24 正式上線，同時推出 LMEsource v4。／Went live on 24 March 2025 together with LMEsource v4. | **met／達成** | `HKEX Annual Report 2024`，第 24 頁；`HKEX Annual Report 2025`，第 68 頁。／2024 report p.24; 2025 report p.68. |
| P11 | 2026 Q1 引入最低成交量門檻及自動化交叉盤方案。／Introduce minimum-volume thresholds and automated crossing in Q1 2026. | 門檻於 2026-03-30 生效；截至 Q3 未直接確認自動化交叉盤上線日。／Thresholds took effect 30 March 2026; Q3 did not directly confirm the automated-crossing launch date. | **partial／部分達成** | LME 2025-08-15 公告；`HKEX Annual Report 2025`，第 66 頁；2026 Q3 公告第 16 頁。／LME release dated 15 August 2025; 2025 report p.66; 2026 Q3 announcement p.16. |
| P12 | 推進香港成為營運中的 LME 倉庫交割點。／Progress Hong Kong into an operational LME warehouse delivery point. | 2025-07-15 投入運作；年底七家公司營運 14 個倉庫。／Went live 15 July 2025; seven companies operated 14 warehouses at year-end. | **met／達成** | `HKEX Annual Report 2024`，第 24 頁；`HKEX Annual Report 2025`，第 65 頁；2026 Q3 公告第 16 頁。／2024 report p.24; 2025 report p.65; 2026 Q3 announcement p.16. |
| P13 | 以內部資源購置總部，2025–2027 分階段完成。／Purchase headquarters with internal resources, phased through 2025–2027. | 2025 年底已完成部分樓層；整體目標未到期且尚未全部完成。／Some floors were completed by end-2025; the overall target remains immature and incomplete. | **ongoing／進行中** | HKEX 2025-04-24 收購公告；`HKEX Annual Report 2025`，第 70 頁；2026 Q3 公告第 21 頁。／HKEX acquisition announcement dated 24 April 2025; 2025 report p.70; 2026 Q3 announcement p.21. |
| P14 | 最遲 2028 推出內部開發 Orion Derivatives Platform。／Launch the internally developed Orion Derivatives Platform by 2028. | 2025 已有簡介會、規格及離線測試工具；2026 仍屬開發項目。／Town hall, specifications and offline testing tools were delivered in 2025; development continued in 2026. | **ongoing／進行中** | `HKEX Annual Report 2025`，第 24、68 頁；2026 Q3 公告第 14、21 頁。／2025 report pp.24 and 68; 2026 Q3 announcement pp.14 and 21. |

**中文評分。** 九項 `met`、一項 `partial`、一項 `delayed`，三項 `ongoing` 不計分，因此總分為 `(9×100＋1×50＋1×0)／11＝86.36%`，保存為 **86.4%**。P05 的 `met` 僅代表披露中位數達到框架水平，不能外推為每宗申請均在 40 日內；P11 因第二項組件缺少正式上線證據，只評 `partial`。

**English score.** Nine items are `met`, one `partial` and one `delayed`; three `ongoing` items are unscored. The result is `(9 × 100 + 1 × 50 + 1 × 0) / 11 = 86.36%`, stored as **86.4%**. P05 is `met` only at the disclosed median level and does not prove every application met 40 days. P11 is `partial` because formal launch evidence for the second component is absent.

---

## 八、FCFF 基準估值與雙層利息口徑／FCFF Base Valuation and Two-Layer Interest Treatment

### 8.1 假設與公式／Assumptions and Formula

| 假設／Assumption | 數值／Value |
|---|---:|
| 基期收入／Base revenue | HK$29,161M |
| 官方基期 EBIT 率／Official base EBIT margin | 72.7959% |
| 調整基期 EBIT 率／Adjusted base EBIT margin | 66.3832% |
| 五年收入 CAGR／Five-year revenue CAGR | 5.0% |
| 毛利率展示參數／Gross-margin display parameter | 76.0% |
| 目標 EBIT 率／Target EBIT margin | 68.0% |
| 有效稅率／Effective tax rate | 15.7% |
| CapEx／收入／CapEx/revenue | 6.5% |
| D&A／收入／D&A/revenue | 5.4% |
| NWC 變動／收入增量／NWC change/revenue delta | 0.0% |
| WACC | 8.6% |
| 永續增長／Terminal growth | 3.0% |
| 公司淨現金／Corporate net cash | HK$36,670M |
| 期末淨股數／Period-end net shares | 1,264.044M |
| 參考股價／Reference share price | HK$353.40 |

**中文。** 第 t 年收入為 `基期收入×(1＋CAGR)^t`；EBIT 率由基期線性過渡至第五年目標；`FCFF＝EBIT×(1－稅率)＋D&A－CapEx－NWC 變動`。每年以年末因子折現，終值為 `第五年 FCFF×(1＋g)／(WACC－g)`，並使用第五年同一折現因子。`企業價值＝顯性期 FCFF 現值＋終值現值`，`股權價值＝企業價值＋公司淨現金`。毛利率 76% 是引擎要求的展示輸入，但不直接參與 FCFF 公式。

**English.** Year-t revenue equals base revenue times `(1 + CAGR)^t`. EBIT margin transitions linearly from the base to the fifth-year target. `FCFF = EBIT × (1 - tax rate) + D&A - CapEx - NWC change`. Each year uses year-end discounting. Terminal value equals fifth-year FCFF times `(1 + g) / (WACC - g)` and uses the same fifth-year discount factor. Enterprise value equals explicit FCFF PV plus terminal-value PV; equity value adds corporate net cash. The 76% gross-margin input is required for engine display but does not directly enter FCFF.

### 8.2 官方 EBIT 起點的年度預測／Annual Projection from Official EBIT

| 年度／Year | 收入／Revenue | EBIT 率／EBIT margin | EBIT | NOPAT | D&A | CapEx | FCFF | 折現因子／Discount factor | FCFF 現值／PV |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 30,619.1 | 71.8367% | 21,995.7 | 18,542.4 | 1,653.4 | 1,990.2 | 18,205.6 | 0.9208 | 16,763.9 |
| 2 | 32,150.0 | 70.8775% | 22,787.1 | 19,209.5 | 1,736.1 | 2,089.8 | 18,855.9 | 0.8479 | 15,987.8 |
| 3 | 33,757.5 | 69.9183% | 23,602.7 | 19,897.1 | 1,822.9 | 2,194.2 | 19,525.7 | 0.7807 | 15,244.7 |
| 4 | 35,445.4 | 68.9592% | 24,442.8 | 20,605.3 | 1,914.1 | 2,303.9 | 20,215.4 | 0.7189 | 14,533.3 |
| 5 | 37,217.6 | 68.0000% | 25,308.0 | 21,334.6 | 2,009.8 | 2,419.1 | 20,925.2 | 0.6620 | 13,852.3 |

| 估值結果／Valuation result | 官方 EBIT 情景／Official EBIT case | 剔除公司資金 NII 情景／Ex-Corporate Funds NII case |
|---|---:|---:|
| 基期 EBIT 率／Base EBIT margin | 72.7959% | 66.3832% |
| 顯性期 FCFF 現值／Explicit-period FCFF PV | 76,381.9 | 73,432.9 |
| 終值／Terminal value | 384,875.1 | 384,875.1 |
| 終值現值／Terminal-value PV | 254,783.2 | 254,783.2 |
| 企業價值／Enterprise value | 331,165.0 | 328,216.1 |
| 公司淨現金／Corporate net cash | 36,670.0 | 36,670.0 |
| 股權價值／Equity value | 367,835.0 | 364,886.1 |
| 每股價值（港元）／Value per share (HKD) | **291.00** | **288.67** |
| 終值現值佔企業價值／Terminal PV as share of EV | 76.94% | 77.63% |
| 相對 HK$353.40 差異／Difference to HK$353.40 | (17.7%) | (18.3%) |

**中文。** 官方情景保留包含 Corporate Funds NII 的 EBIT，以嚴格匹配前端引擎的標準輸入。調整情景從基期 EBIT 剔除 FY2025 Corporate Funds NII HK$1,870M：`(21,228－1,870)／29,161＝66.3832%`，降低與公司淨現金橋重複計息的風險。兩者第五年均收斂至 68% 目標，因此終值相同，差異來自顯性期利潤路徑。兩層並列比單獨硬改官方歷史 EBIT 更能保留報表恒等式與口徑透明度。

**English.** The official case retains EBIT including Corporate Funds NII to match the front-end engine's standard inputs. The adjusted case removes FY2025 Corporate Funds NII of HK$1,870M from base EBIT: `(21,228 - 1,870) / 29,161 = 66.3832%`, reducing the risk of counting interest twice alongside the corporate net-cash bridge. Both converge to the 68% target in year five, so terminal value is identical and the difference arises from the explicit-period profit path. Presenting both preserves accounting identities and transparency rather than overwriting official historical EBIT.

**中文。** 約 77% 企業價值來自終值，估值對 WACC 與永續增長高度敏感。5% 收入 CAGR 是跨周期研究假設，不是管理層指引；2025 年 30% 收入增長與 90% ADT 增長不作線性外推。客戶保證金及結算所基金絕不進入淨現金橋。

**English.** Approximately 77% of enterprise value comes from terminal value, making the result highly sensitive to WACC and terminal growth. The 5% revenue CAGR is a through-cycle research assumption, not management guidance; FY2025's 30% revenue growth and 90% ADT growth are not extrapolated linearly. Client Margin and Clearing House Funds never enter the net-cash bridge.

---

## 九、證據缺口與不可推算事項／Evidence Gaps and Non-Estimable Items

1. **資金池敏感度／Pool sensitivity：** 年報未披露四類資金池各自或合計的獨立 ±25/±50bp NII 敏感度，不以平均規模線性估算。／The reports do not disclose standalone ±25/±50bp NII sensitivity for the four pools; no linear estimate is made from average balances.
2. **LME 單體無形資產／Standalone LME intangibles：** 商譽及商標按商品分部監察，且商品包括 LME、LME Clear、QME；沒有可核證的 LME 單一法律實體全部無形資產分配。／Goodwill and tradenames are monitored at Commodities level, covering LME, LME Clear and QME; no verifiable allocation of all intangibles to LME as a standalone legal entity exists.
3. **FCA 英鎊罰款／FCA fine in GBP：** 所核年報段落只披露港元 HK$90M，不自行換算英鎊。／The reviewed annual-report passages disclose only HK$90M; no GBP conversion is invented.
4. **IPO 逐案時限／Case-level IPO timing：** 40 營業日框架的公開證據是中位數，不是完全符合規定申請群組的逐案或最大值分佈。／Public evidence for the 40-business-day framework is a median, not case-level or maximum distributions for Applications Fully Meeting Requirements.
5. **2026 數據邊界／2026 boundary：** 2026 年公告只用於承諾進度與未到期項目，不把任何 2026 財務金額混入 FY2023–FY2025 數組。／2026 announcements are used only for commitment progress and immature targets; no 2026 financial amount enters FY2023–FY2025 arrays.

---

## 十、主要官方文件登記／Principal Official Source Register

1. **HKEX Annual Report 2025**：FY2025 經審計三表、FY2024 比較數、營運、資金池、商譽、總部及股息。／FY2025 audited statements, FY2024 comparatives, operations, fund pools, goodwill, headquarters and dividends.  
   https://www.hkexgroup.com/-/media/HKEX-Group-Site/ssd/Investor-Relations/Regulatory-Reports/documents/2026/260316ar_e.pdf
2. **HKEX Annual Report 2024**：FY2024 經審計三表、FY2023 比較數及營運與資金池披露。／FY2024 audited statements, FY2023 comparatives and operating and fund-pool disclosures.  
   https://www.hkexgroup.com/-/media/HKEX-Group-Site/ssd/Investor-Relations/Regulatory-Reports/documents/2025/250317ar_e.pdf
3. **HKEX Annual Report 2023**：FY2023 經審計三表及 FY2022 權益基期。／FY2023 audited statements and FY2022 equity baseline.  
   https://www.hkexgroup.com/-/media/HKEX-Group-Site/ssd/Investor-Relations/Regulatory-Reports/documents/2024/240318ar_e_WCAG.pdf
4. **HKEX FY2025 Final Results Announcement**：全年核心指標交叉核對。／Cross-check of full-year headline metrics.  
   https://www.hkex.com.hk/News/News-Release/2026/260226news
5. **HKEX FY2024 Final Results Announcement**：全年核心指標交叉核對。／Cross-check of full-year headline metrics.  
   https://www.hkex.com.hk/News/News-Release/2025/250227news
6. **HKEX FY2023 Final Results Announcement**：全年核心指標交叉核對。／Cross-check of full-year headline metrics.  
   https://www.hkex.com.hk/News/News-Release/2024/2402292news
7. **HKEX 2026 Q3 Results**：僅用於管理層承諾進度。／Used only for management-commitment progress.  
   https://www.hkex.com.hk/-/media/HKEX-Market/News/News-Release/2026/261106news/261106news_e.pdf
8. **Yahoo Finance 0388.HK Chart API**：2026-12-22 最近完整交易日收盤 HK$353.40。／Latest completed-session close of HK$353.40 on 2026-12-22.  
   https://query1.finance.yahoo.com/v8/finance/chart/0388.HK?range=5d&interval=1d&events=history

---

## 十一、最終審計意見／Final Audit Perspective

**中文。** 香港交易所具備高轉換成本的市場網絡、強成交經營槓桿及高現金分派能力，但其會計分析必須先排除客戶資金雙邊虛增。FY2025 創紀錄盈利與現金流證明平台在成交上行期的轉化能力，不能證明該增長可永久持續。合理研究框架應同時保留官方 EBIT 口徑、剔除公司資金利息的調整情景、日常與總部後 FCF，以及商品分部減值假設。

**English.** HKEX has a high-switching-cost market network, strong volume operating leverage and substantial cash-distribution capacity, but accounting analysis must first remove client-funds gross-up. Record FY2025 earnings and cash flow demonstrate conversion capacity during a volume upswing, not perpetual growth. A sound research framework should retain the official EBIT convention, an adjusted scenario excluding Corporate Funds interest, FCF before and after the headquarters outflow, and explicit Commodities impairment assumptions.

**中文。** 本底稿與 `data/companies/0388.HK.json` 及 `research/scripts/validate_hkex.py` 構成單一數據鏈。所有三年財務數組、六項排雷、管理層評分與 FCFF 應由驗證器重算後方可交付。

**English.** This workpaper, `data/companies/0388.HK.json` and `research/scripts/validate_hkex.py` form one data chain. All three-year financial arrays, six forensic checks, management scoring and FCFF must be recalculated by the validator before delivery.
