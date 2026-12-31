import { currentLanguage, localize, t, tr } from "./i18n.js";
import { runDCF } from "../engines/dcf.js";
import { evaluateForensics } from "../engines/forensics.js";

const $ = (sel) => document.querySelector(sel);
const $$ = (sel) => [...document.querySelectorAll(sel)];
const esc = (val) => String(val ?? "").replace(/[&<>"']/g, (ch) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[ch]));
const finite = (v) => typeof v === "number" && Number.isFinite(v);

// Recognizable brand identity emblems + explicitly labeled 3-year audited evidence (zero mystery unlabeled shapes!)
const COMPANY_VISUAL_META = {
  "9992.HK": {
    metric: "66.8%",
    metricLabel: { zh: "FY24 整体毛利率", en: "FY24 Gross Margin" },
    modelTag: "FCFF DCF",
    trendNote: { zh: "FY22 57.5% → FY24 66.8%", en: "FY22 57.5% → FY24 66.8%" },
    forensicNote: { zh: "排雷 5绿 1黄", en: "Forensics 5G 1Y" },
    dots: ["g", "g", "g", "g", "g", "y"],
    shortHook: {
      zh: "盲盒随机奖励飞轮 × 66.8% 高毛利与租金还原现金流",
      en: "Variable-reward blind boxes × 66.8% margin & lease-adjusted cash"
    },
    brandBadgeSvg: `<svg class="brand-emblem-svg" viewBox="0 0 56 56" aria-hidden="true"><rect x="2" y="2" width="52" height="52" rx="12" fill="#D91F2A" stroke="rgba(255,255,255,0.28)" stroke-width="1.5"/><path d="M16 21 L22 14 L28 19 L34 14 L40 21 Z" fill="#FACC15"/><rect x="14" y="23" width="28" height="20" rx="4" fill="#FFFFFF"/><text x="28" y="36.5" text-anchor="middle" fill="#D91F2A" font-family="Inter,Arial,sans-serif" font-size="10.5" font-weight="900" letter-spacing="0.4">POP</text></svg>`,
    proofTitle: { zh: "经审计整体毛利率三级跳 (0–100%)", en: "Audited 3-Year Gross Margin (0–100%)" },
    proofBars: [
      { label: { zh: "FY2022", en: "FY2022" }, val: "57.5%", cap: "/ 100%", pct: 57.5, tone: "muted" },
      { label: { zh: "FY2023", en: "FY2023" }, val: "61.3%", cap: "/ 100%", pct: 61.3, tone: "mid" },
      { label: { zh: "FY2024", en: "FY2024" }, val: "66.8%", cap: "/ 100%", pct: 66.8, tone: "accent" }
    ]
  },
  "AAPL.US": {
    metric: "−86.2d",
    metricLabel: { zh: "负现金转换周期", en: "Negative Cash Cycle" },
    modelTag: "FCFF DCF",
    trendNote: { zh: "服务毛利率高达 75.4%", en: "75.4% Services Gross Margin" },
    forensicNote: { zh: "排雷 5绿 1黄", en: "Forensics 5G 1Y" },
    dots: ["g", "g", "g", "g", "g", "y"],
    shortHook: {
      zh: "22 亿活跃设备生态 × 75.4% 服务毛利与缩股回购引擎",
      en: "2.2B active devices × 75.4% Services margin & buyback engine"
    },
    brandBadgeSvg: `<svg class="brand-emblem-svg" viewBox="0 0 56 56" aria-hidden="true"><rect x="2" y="2" width="52" height="52" rx="12" fill="#1E293B" stroke="rgba(255,255,255,0.28)" stroke-width="1.5"/><path d="M31 12 C31 9, 34 7, 36.5 7 C36.5 10, 34 12, 31 12 Z" fill="#E2E8F0"/><path d="M28 16 C23 16, 18.5 20, 18.5 26.5 C18.5 34, 23 40, 26.5 40 C28 40, 29 39, 30.5 39 C32 39, 33 40, 34.5 40 C37.5 40, 40.5 35.5, 41 32.5 C37.5 31, 37 26, 40.5 23.5 C38.8 20.5, 36 19, 33.5 19 C31.2 19, 29.5 16, 28 16 Z" fill="#F8FAFC"/></svg>`,
    proofTitle: { zh: "FY25 软硬件毛利分野与负现金周期", en: "FY25 Margin Split & Negative Cash Cycle" },
    proofBars: [
      { label: { zh: "硬件毛利", en: "Products GM" }, val: "36.8%", cap: "/ 100%", pct: 36.8, tone: "muted" },
      { label: { zh: "服务毛利", en: "Services GM" }, val: "75.4%", cap: "/ 100%", pct: 75.4, tone: "accent" },
      { label: { zh: "现金周期", en: "Cash Cycle" }, val: "−86.2d", cap: "/ −100d", pct: 86.2, tone: "teal" }
    ]
  },
  "0005.HK": {
    metric: "17.2%",
    metricLabel: { zh: "核心有形股本回报 RoTE", en: "Core RoTE (Ex-Notables)" },
    modelTag: "Residual Income",
    trendNote: { zh: "账面 13.3% → 核心 17.2%", en: "Reported 13.3% → Core 17.2%" },
    forensicNote: { zh: "排雷 3绿 3黄", en: "Forensics 3G 3Y" },
    dots: ["g", "g", "g", "y", "y", "y"],
    shortHook: {
      zh: "香港存款护城河 × 银行超额收益估值与商业地产排雷",
      en: "HK deposit moat × Residual Income valuation & HK CRE audit"
    },
    brandBadgeSvg: `<svg class="brand-emblem-svg" viewBox="0 0 56 56" aria-hidden="true"><rect x="2" y="2" width="52" height="52" rx="12" fill="#FFFFFF" stroke="rgba(219,0,17,0.45)" stroke-width="1.8"/><polygon points="18,18 38,18 28,28" fill="#DB0011"/><polygon points="18,38 38,38 28,28" fill="#DB0011"/><polygon points="18,18 18,38 9,28" fill="#DB0011"/><polygon points="38,18 38,38 47,28" fill="#DB0011"/></svg>`,
    proofTitle: { zh: "FY25 有形股本回报与资本缓冲 (0–25%)", en: "FY25 RoTE Bridge & CET1 Cushion (0–25%)" },
    proofBars: [
      { label: { zh: "账面 RoTE", en: "Reported RoTE" }, val: "13.3%", cap: "/ 25%", pct: 53.2, tone: "muted" },
      { label: { zh: "核心 RoTE", en: "Core RoTE" }, val: "17.2%", cap: "/ 25%", pct: 68.8, tone: "accent" },
      { label: { zh: "核心资本 CET1", en: "CET1 Ratio" }, val: "14.9%", cap: "/ 25%", pct: 59.6, tone: "teal" }
    ]
  },
  "6862.HK": {
    metric: "3.9x",
    metricLabel: { zh: "日均翻台经营杠杆", en: "Table-Turn Leverage" },
    modelTag: "FCFF DCF",
    trendNote: { zh: "保本线 ~3.0x → 实际 3.9x", en: "~3.0x Breakeven → 3.9x Live" },
    forensicNote: { zh: "排雷 5绿 1黄", en: "Forensics 5G 1Y" },
    dots: ["g", "g", "g", "g", "g", "y"],
    shortHook: {
      zh: "翻台率 3.9 次生死线 × 门店租赁还原 FCF 与高派息体检",
      en: "3.9x table-turn leverage × lease-adjusted FCF & 86% payout check"
    },
    brandBadgeSvg: `<svg class="brand-emblem-svg" viewBox="0 0 56 56" aria-hidden="true"><rect x="2" y="2" width="52" height="52" rx="12" fill="#C81E1E" stroke="rgba(255,255,255,0.28)" stroke-width="1.5"/><circle cx="28" cy="29" r="14" fill="none" stroke="#FDE68A" stroke-width="2.5"/><path d="M28 15 C32 21, 24 27, 28 43" fill="none" stroke="#FDE68A" stroke-width="2.2"/><text x="28" y="13" text-anchor="middle" fill="#FFFFFF" font-family="Inter,Arial,sans-serif" font-size="8.5" font-weight="900">Hi</text></svg>`,
    proofTitle: { zh: "门店日均翻台率 vs 保本线 (0–5.0x)", en: "Daily Table Turns vs Survival (0–5.0x)" },
    proofBars: [
      { label: { zh: "保本底线", en: "Survival Line" }, val: "~3.0x", cap: "/ 5.0x", pct: 60.0, tone: "muted" },
      { label: { zh: "FY24 翻台", en: "FY24 Turns" }, val: "4.1x", cap: "/ 5.0x", pct: 82.0, tone: "mid" },
      { label: { zh: "FY25 翻台", en: "FY25 Turns" }, val: "3.9x", cap: "/ 5.0x", pct: 78.0, tone: "accent" }
    ]
  },
  "1299.HK": {
    metric: "58.5%",
    metricLabel: { zh: "新业务价值率 VONB", en: "VONB Margin" },
    modelTag: "Appraisal Value",
    trendNote: { zh: "FY23 52.6% → FY25 58.5%", en: "FY23 52.6% → FY25 58.5%" },
    forensicNote: { zh: "排雷 6项全绿", en: "Forensics 6G" },
    dots: ["g", "g", "g", "g", "g", "g"],
    shortHook: {
      zh: "最优秀代理 × CSM 利润池与精算评估价值复利",
      en: "Premier Agency × CSM profit pool and actuarial compounding"
    },
    brandBadgeSvg: `<svg class="brand-emblem-svg" viewBox="0 0 56 56" aria-hidden="true"><rect x="2" y="2" width="52" height="52" rx="12" fill="#D31145" stroke="rgba(255,255,255,0.28)" stroke-width="1.5"/><path d="M13 36 L24 16 L31 28 L36 20 L44 36 Z" fill="#FFFFFF"/><text x="28" y="47" text-anchor="middle" fill="#FDE68A" font-family="Inter,Arial,sans-serif" font-size="9.5" font-weight="900" letter-spacing="1.2">AIA</text></svg>`,
    proofTitle: { zh: "新业务价值率 VONB 三年抬升 (0–100%)", en: "3-Year VONB Margin Expansion (0–100%)" },
    proofBars: [
      { label: { zh: "FY2023", en: "FY2023" }, val: "52.6%", cap: "/ 100%", pct: 52.6, tone: "muted" },
      { label: { zh: "FY2024", en: "FY2024" }, val: "54.5%", cap: "/ 100%", pct: 54.5, tone: "mid" },
      { label: { zh: "FY2025", en: "FY2025" }, val: "58.5%", cap: "/ 100%", pct: 58.5, tone: "accent" }
    ]
  },
  "0700.HK": {
    metric: "56.2%",
    metricLabel: { zh: "FY25 整体毛利率", en: "FY25 Gross Margin" },
    modelTag: "FCFF + SOTP",
    trendNote: { zh: "FY23 48.1% → FY25 56.2%", en: "FY23 48.1% → FY25 56.2%" },
    forensicNote: { zh: "排雷 1绿 5黄", en: "Forensics 1G 5Y" },
    dots: ["g", "y", "y", "y", "y", "y"],
    shortHook: {
      zh: "微信生态变现 × AI 资本开支与万亿投资 SOTP",
      en: "Weixin monetisation × AI CapEx & investment portfolio SOTP"
    },
    brandBadgeSvg: `<svg class="brand-emblem-svg" viewBox="0 0 56 56" aria-hidden="true"><rect x="2" y="2" width="52" height="52" rx="12" fill="#07C160" stroke="rgba(255,255,255,0.28)" stroke-width="1.5"/><ellipse cx="24" cy="24" rx="11" ry="9" fill="#FFFFFF"/><ellipse cx="34" cy="31" rx="9.5" ry="7.8" fill="#064E3B" stroke="#FFFFFF" stroke-width="1.5"/><circle cx="20.5" cy="23" r="1.4" fill="#07C160"/><circle cx="27.5" cy="23" r="1.4" fill="#07C160"/><circle cx="31.5" cy="30.5" r="1.2" fill="#FFFFFF"/><circle cx="36.5" cy="30.5" r="1.2" fill="#FFFFFF"/></svg>`,
    proofTitle: { zh: "高毛利转型与核心 EBIT 率 (0–100%)", en: "Gross Margin Mix & Core EBIT (0–100%)" },
    proofBars: [
      { label: { zh: "FY23 毛利", en: "FY23 GM" }, val: "48.1%", cap: "/ 100%", pct: 48.1, tone: "muted" },
      { label: { zh: "FY25 毛利", en: "FY25 GM" }, val: "56.2%", cap: "/ 100%", pct: 56.2, tone: "accent" },
      { label: { zh: "核心 EBIT", en: "Core EBIT" }, val: "32.6%", cap: "/ 100%", pct: 32.6, tone: "teal" }
    ]
  },
  "NVDA.US": {
    metric: "71.1%",
    metricLabel: { zh: "FY26 GAAP 毛利率", en: "FY26 GAAP Gross Margin" },
    modelTag: "FCFF DCF",
    trendNote: { zh: "数据中心占比 89.7%", en: "89.7% Data Center Share" },
    forensicNote: { zh: "排雷 3黄 3红", en: "Forensics 3Y 3R" },
    dots: ["y", "y", "y", "r", "r", "r"],
    shortHook: {
      zh: "CUDA 全栈壁垒 × 千亿表外供应承诺与客户集中审计",
      en: "CUDA full-stack moat × US$95.2B supply locks & concentration audit"
    },
    brandBadgeSvg: `<svg class="brand-emblem-svg" viewBox="0 0 56 56" aria-hidden="true"><rect x="2" y="2" width="52" height="52" rx="12" fill="#111827" stroke="#76B900" stroke-width="2"/><rect x="15" y="15" width="26" height="26" rx="4" fill="none" stroke="#76B900" stroke-width="2.2"/><rect x="22" y="22" width="12" height="12" rx="2" fill="#76B900"/><path d="M21 10 V15 M28 10 V15 M35 10 V15 M21 41 V46 M28 41 V46 M35 41 V46 M10 21 H15 M10 28 H15 M10 35 H15 M41 21 H46 M41 28 H46 M41 35 H46" stroke="#A3E635" stroke-width="1.8" stroke-linecap="round"/></svg>`,
    proofTitle: { zh: "数据中心收入占比与表外锁单红灯", en: "Data Center Share & Off-BS Supply Lock" },
    proofBars: [
      { label: { zh: "FY24 算力占比", en: "FY24 DC Share" }, val: "78.0%", cap: "/ 100%", pct: 78.0, tone: "muted" },
      { label: { zh: "FY26 算力占比", en: "FY26 DC Share" }, val: "89.7%", cap: "/ 100%", pct: 89.7, tone: "accent" },
      { label: { zh: "表外承诺/成本", en: "Supply / COGS" }, val: "1.52x", cap: "/ 2.0x", pct: 76.0, tone: "alert" }
    ]
  },
  "0066.HK": {
    metric: "HK$84.8B",
    metricLabel: { zh: "未来三年资本开支", en: "2026–28 CapEx" },
    modelTag: "FCFF + SOTP",
    trendNote: { zh: "卖楼占基本利润 66.2%", en: "66.2% Property Profit Share" },
    forensicNote: { zh: "排雷 2黄 4红", en: "Forensics 2Y 4R" },
    dots: ["r", "r", "y", "y", "r", "r"],
    shortHook: {
      zh: "铁路加物业闭环 × HKAS 40 重估与 235 亿永续债穿透审计",
      en: "Rail + Property model × HKAS 40 & HK$23.5B perpetual-debt audit"
    },
    brandBadgeSvg: `<svg class="brand-emblem-svg" viewBox="0 0 56 56" aria-hidden="true"><rect x="2" y="2" width="52" height="52" rx="12" fill="#AC2E44" stroke="rgba(255,255,255,0.32)" stroke-width="1.5"/><path d="M16 17 C22 17, 22 39, 16 39 M40 17 C34 17, 34 39, 40 39 M28 15 V41 M18 28 H38" fill="none" stroke="#FFFFFF" stroke-width="3.2" stroke-linecap="round"/></svg>`,
    proofTitle: { zh: "FY25 物业依赖、穿透杠杆与车务利润 (0–100%)", en: "FY25 Property Reliance, Debt & Rail EBIT (0–100%)" },
    proofBars: [
      { label: { zh: "卖楼利润占比", en: "Property Share" }, val: "66.2%", cap: "/ 100%", pct: 66.2, tone: "alert" },
      { label: { zh: "穿透净负债率", en: "Adj. Net Debt/Eq" }, val: "37.5%", cap: "/ 100%", pct: 37.5, tone: "mid" },
      { label: { zh: "香港车务 EBIT", en: "HK Rail Margin" }, val: "−1.1%", cap: "/ 100%", pct: 3.0, tone: "alert" }
    ]
  },
  "LLY.US": {
    metric: "83.0%",
    metricLabel: { zh: "FY25 GAAP 毛利率", en: "FY25 GAAP Gross Margin" },
    modelTag: "FCFF DCF",
    trendNote: { zh: "替尔泊肽占比 56.0%", en: "56.0% Tirzepatide Share" },
    forensicNote: { zh: "排雷 2黄 4红", en: "Forensics 2Y 4R" },
    dots: ["r", "r", "y", "r", "r", "y"],
    shortHook: {
      zh: "替尔泊肽双星 83% 毛利 × 返利预提、外购研发与扩产审计",
      en: "83% GLP-1 margin × US$17.4B rebates, acquired IPR&D & CIP audit"
    },
    brandBadgeSvg: `<svg class="brand-emblem-svg" viewBox="0 0 56 56" aria-hidden="true"><rect x="2" y="2" width="52" height="52" rx="12" fill="#D52B1E" stroke="rgba(255,255,255,0.32)" stroke-width="1.5"/><rect x="13" y="21" width="30" height="14" rx="7" fill="none" stroke="#FFFFFF" stroke-width="2.2"/><path d="M28 21 V35" stroke="#FFFFFF" stroke-width="2"/><text x="28" y="47" text-anchor="middle" fill="#FDE68A" font-family="Georgia,serif" font-style="italic" font-size="10.5" font-weight="700">Lilly</text></svg>`,
    proofTitle: { zh: "FY25 单分子集中度、扩产与返利 (0–100%)", en: "FY25 Concentration, CIP & Rebates (0–100%)" },
    proofBars: [
      { label: { zh: "替尔泊肽占比", en: "Tirzepatide %" }, val: "56.0%", cap: "/ 100%", pct: 56.0, tone: "alert" },
      { label: { zh: "在建工程/PPE", en: "CIP / Net PPE" }, val: "52.7%", cap: "/ 100%", pct: 52.7, tone: "alert" },
      { label: { zh: "返利负债/收入", en: "Rebates / Rev" }, val: "26.7%", cap: "/ 100%", pct: 26.7, tone: "mid" }
    ]
  },
  "COST.US": {
    metric: "11.1%",
    metricLabel: { zh: "FY26 商品毛利率", en: "FY26 Merchandise GM" },
    modelTag: "FCFF DCF",
    trendNote: { zh: "会员费占营业利润 50.6%", en: "50.6% Membership EBIT Share" },
    forensicNote: { zh: "排雷 3绿 2黄 1红", en: "Forensics 3G 2Y 1R" },
    dots: ["y", "g", "y", "g", "g", "r"],
    shortHook: {
      zh: "11.1% 极低商品毛利 × 会员费引擎与 LIFO 存货储备审计",
      en: "11.1% merchandise margin × membership engine & LIFO reserve audit"
    },
    brandBadgeSvg: `<svg class="brand-emblem-svg" viewBox="0 0 56 56" aria-hidden="true"><rect x="2" y="2" width="52" height="52" rx="12" fill="#005DAA" stroke="rgba(255,255,255,0.32)" stroke-width="1.5"/><rect x="9" y="15" width="38" height="10" rx="2.5" fill="#E31837"/><rect x="9" y="30" width="38" height="5" rx="2" fill="#FFFFFF" opacity="0.92"/><rect x="9" y="38" width="24" height="4" rx="2" fill="#93C5FD"/><text x="28" y="23" text-anchor="middle" fill="#FFFFFF" font-family="Inter,Arial,sans-serif" font-size="7.6" font-weight="900" letter-spacing="0.6">COSTCO</text></svg>`,
    proofTitle: { zh: "FY26 低商品毛利、会员费与负营运资金 (0–150%)", en: "FY26 Margin, Membership & Negative NWC (0–150%)" },
    proofBars: [
      { label: { zh: "商品毛利率", en: "Merchandise GM" }, val: "11.1%", cap: "/ 150%", pct: 7.4, tone: "muted" },
      { label: { zh: "会员费/EBIT", en: "Fees / EBIT" }, val: "50.6%", cap: "/ 150%", pct: 33.7, tone: "mid" },
      { label: { zh: "应付/存货", en: "AP / Inventory" }, val: "116.9%", cap: "/ 150%", pct: 77.9, tone: "teal" }
    ]
  },
  "0388.HK": {
    metric: "79%",
    metricLabel: { zh: "FY25 官方 EBITDA 率", en: "FY25 EBITDA Margin" },
    modelTag: "FCFF DCF",
    trendNote: { zh: "标题 ADT HK$249.8B (+90%)", en: "Headline ADT HK$249.8B (+90%)" },
    forensicNote: { zh: "排雷 2绿 3黄 1红", en: "Forensics 2G 3Y 1R" },
    dots: ["r", "y", "y", "y", "g", "g"],
    shortHook: {
      zh: "79% EBITDA 率垄断杠杆 × 客户保证金双边虚增严格隔离",
      en: "79% EBITDA monopoly leverage × strict client-margin fund isolation"
    },
    brandBadgeSvg: `<svg class="brand-emblem-svg" viewBox="0 0 56 56" aria-hidden="true"><rect x="2" y="2" width="52" height="52" rx="12" fill="#0B2E59" stroke="#22C55E" stroke-width="1.6"/><path d="M12 34 C19 18, 37 18, 44 34" fill="none" stroke="#22C55E" stroke-width="3" stroke-linecap="round"/><path d="M12 24 C19 40, 37 40, 44 24" fill="none" stroke="#FFFFFF" stroke-width="2.2" stroke-linecap="round" opacity="0.88"/><text x="28" y="47" text-anchor="middle" fill="#E2E8F0" font-family="Inter,Arial,sans-serif" font-size="8.2" font-weight="900" letter-spacing="1.1">HKEX</text></svg>`,
    proofTitle: { zh: "FY25 EBITDA 杠杆、客户保证金与派息覆盖 (0–200%)", en: "FY25 EBITDA, Client Funds & Payout Cover (0–200%)" },
    proofBars: [
      { label: { zh: "EBITDA 率", en: "EBITDA Margin" }, val: "78.2%", cap: "/ 200%", pct: 39.1, tone: "teal" },
      { label: { zh: "客户资金/总资产", en: "Client / Assets" }, val: "76.9%", cap: "/ 200%", pct: 38.5, tone: "alert" },
      { label: { zh: "FCF/股息", en: "FCF / Dividend" }, val: "174.1%", cap: "/ 200%", pct: 87.1, tone: "accent" }
    ]
  },
  "GS.US": {
    metric: "15.0%",
    metricLabel: { zh: "FY25 普通股 ROE", en: "FY25 Common ROE" },
    modelTag: "Residual Income",
    trendNote: { zh: "BVPS US$357.60 · CET1 14.3%", en: "BVPS US$357.60 · CET1 14.3%" },
    forensicNote: { zh: "排雷 3绿 3黄", en: "Forensics 3G 3Y" },
    dots: ["g", "y", "y", "g", "g", "y"],
    shortHook: {
      zh: "华尔街投行做市与资管转型 × 薪酬比、Level 3 与超额收益模型",
      en: "Wall Street IB & AWM shift × comp ratio, Level 3 & Residual Income"
    },
    brandBadgeSvg: `<svg class="brand-emblem-svg" viewBox="0 0 56 56" aria-hidden="true"><rect x="2" y="2" width="52" height="52" rx="12" fill="#4B79A1" stroke="rgba(255,255,255,0.42)" stroke-width="1.6"/><rect x="8" y="8" width="40" height="40" rx="6" fill="none" stroke="rgba(255,255,255,0.55)" stroke-width="1.2"/><text x="28" y="34" text-anchor="middle" fill="#FFFFFF" font-family="Georgia,'Times New Roman',serif" font-size="21" font-weight="700" letter-spacing="0.5">GS</text></svg>`,
    proofTitle: { zh: "FY25 普通股 ROE、CET1 与薪酬收入比 (0–40%)", en: "FY25 ROE, Std. CET1 & Comp Ratio (0–40%)" },
    proofBars: [
      { label: { zh: "普通股 ROE", en: "Common ROE" }, val: "15.0%", cap: "/ 40%", pct: 37.5, tone: "accent" },
      { label: { zh: "标准化 CET1", en: "Std. CET1" }, val: "14.3%", cap: "/ 40%", pct: 35.8, tone: "teal" },
      { label: { zh: "薪酬收入比", en: "Comp Ratio" }, val: "32.4%", cap: "/ 40%", pct: 81.0, tone: "mid" }
    ]
  },
  "TSM.US": {
    metric: "59.9%",
    metricLabel: { zh: "FY25 毛利率", en: "FY25 Gross Margin" },
    modelTag: "FCFF DCF",
    trendNote: { zh: "≤7nm 先进制程 74% · CapEx 33.4%", en: "74% ≤7nm Nodes · 33.4% CapEx" },
    forensicNote: { zh: "排雷 4绿 1黄 1红", en: "Forensics 4G 1Y 1R" },
    dots: ["y", "r", "g", "g", "g", "g"],
    shortHook: {
      zh: "74% 先进制程良率垄断 × 重资本折旧与 78% 客户集中审计",
      en: "74% leading-edge yield moat × heavy CapEx & 78% client concentration"
    },
    brandBadgeSvg: `<svg class="brand-emblem-svg" viewBox="0 0 56 56" aria-hidden="true"><rect x="2" y="2" width="52" height="52" rx="12" fill="#8B1D24" stroke="rgba(255,255,255,0.38)" stroke-width="1.5"/><circle cx="28" cy="24" r="14" fill="none" stroke="#FFFFFF" stroke-width="1.8"/><path d="M18 19 H38 M15 24 H41 M18 29 H38 M23 11 V37 M28 10 V38 M33 11 V37" stroke="rgba(255,255,255,0.55)" stroke-width="1"/><text x="28" y="48" text-anchor="middle" fill="#FDE68A" font-family="Inter,Arial,sans-serif" font-size="8.4" font-weight="900" letter-spacing="1.2">TSMC</text></svg>`,
    proofTitle: { zh: "FY25 先进制程、资本开支与客户集中度 (0–100%)", en: "FY25 Advanced Nodes, CapEx & Client Risk (0–100%)" },
    proofBars: [
      { label: { zh: "先进制程 ≤7nm", en: "≤7nm Wafer %" }, val: "74.0%", cap: "/ 100%", pct: 74.0, tone: "teal" },
      { label: { zh: "资本开支/收入", en: "CapEx / Rev" }, val: "33.4%", cap: "/ 100%", pct: 33.4, tone: "mid" },
      { label: { zh: "前十大客户", en: "Top-10 Clients" }, val: "78.0%", cap: "/ 100%", pct: 78.0, tone: "alert" }
    ]
  },
  "CB.US": {
    metric: "85.7%",
    metricLabel: { zh: "FY25 综合成本率", en: "FY25 Combined Ratio" },
    modelTag: "Residual Income",
    trendNote: { zh: "核心 ROTE 20.5% · TBVPS US$126.22", en: "20.5% Core ROTE · US$126.22 TBVPS" },
    forensicNote: { zh: "排雷 4绿 1黄 1红", en: "Forensics 4G 1Y 1R" },
    dots: ["g", "g", "y", "g", "r", "g"],
    shortHook: {
      zh: "85.7% 铁血承保负成本浮存金 × 商誉剥离后的 P/TBV 估值模型",
      en: "85.7% underwriting float × tangible-equity P/TBV Residual Income"
    },
    brandBadgeSvg: `<svg class="brand-emblem-svg" viewBox="0 0 56 56" aria-hidden="true"><rect x="2" y="2" width="52" height="52" rx="12" fill="#1C2541" stroke="#38BDF8" stroke-width="1.5"/><path d="M28 10 L42 16 V28 C42 36 35.5 42 28 45 C20.5 42 14 36 14 28 V16 Z" fill="none" stroke="#FFFFFF" stroke-width="2"/><text x="28" y="31" text-anchor="middle" fill="#38BDF8" font-family="Georgia,serif" font-size="11.5" font-weight="700" letter-spacing="0.6">CB</text></svg>`,
    proofTitle: { zh: "FY25 承保纪律、核心回报与商誉敞口 (0–100%)", en: "FY25 CAY Discipline, Core ROTE & Goodwill (0–100%)" },
    proofBars: [
      { label: { zh: "CAY ex-Cat", en: "CAY ex-Cat CR" }, val: "81.9%", cap: "/ 100%", pct: 81.9, tone: "teal" },
      { label: { zh: "核心经营 ROTE", en: "Core ROTE" }, val: "20.5%", cap: "/ 100%", pct: 20.5, tone: "accent" },
      { label: { zh: "商誉无形/权益", en: "Goodwill / Eq" }, val: "35.9%", cap: "/ 100%", pct: 35.9, tone: "alert" }
    ]
  }
};

// Optional future research mirrors (automatically excludes any ticker already live in companies.json)
const PIPELINE_CANDIDATES = [
  {
    ticker: "MCD.US",
    market: "NYSE · FRANCHISE",
    name: { zh: "麦当劳 McDonald's", en: "McDonald's Corp." },
    note: { zh: "95% 特许经营收租与负股东权益杠杆 · 镜像海底捞直营重运营模式", en: "95% franchised real-estate model & negative equity · mirror to Haidilao" }
  },
  {
    ticker: "ASML.US",
    market: "NASDAQ · EUV",
    name: { zh: "阿斯麦 ASML", en: "ASML Holding N.V." },
    note: { zh: "全球唯一 EUV 光刻机垄断 · 向上延伸英伟达与台积电半导体产业链", en: "Sole EUV lithography monopoly · upstream anchor above TSMC & NVIDIA" }
  },
  {
    ticker: "V.US",
    market: "NYSE · PAYMENT RAIL",
    name: { zh: "维萨 Visa", en: "Visa Inc." },
    note: { zh: "全球支付清算过路费网络 · 66%+ 营业利润率镜像港交所金融基础设施", en: "Global payment-rail tollbooth · 66%+ EBIT margin mirror to HKEX" }
  }
];

const HERO_FEATURED_LIMIT = 5;
const HALL01_FEATURED_TICKERS = ["TSM.US", "CB.US", "GS.US", "0388.HK"];

function inferSectorBucket(company) {
  const tk = company?.ticker || "";
  if (tk === "0005.HK" || tk === "1299.HK" || tk === "0388.HK" || tk === "GS.US" || tk === "CB.US") return "finance";
  if (tk === "AAPL.US" || tk === "0700.HK" || tk === "NVDA.US" || tk === "TSM.US") return "tech";
  if (tk === "9992.HK" || tk === "6862.HK" || tk === "COST.US") return "consumer";
  if (tk === "LLY.US") return "healthcare";
  if (tk === "0066.HK") return "infra";
  const text = `${company?.sector?.en || ""} ${company?.sector?.zh || ""}`.toLowerCase();
  if (/pharma|health|biotech|med|医疗|制药|生物/.test(text)) return "healthcare";
  if (/infra|util|rail|industr|基建|公用|轨道|工业/.test(text)) return "infra";
  if (/bank|insur|finan|exchange|银行|保险|金融|交易/.test(text)) return "finance";
  if (/tech|semi|internet|ai|cloud|科技|半导体|互联网/.test(text)) return "tech";
  return "consumer";
}

const galleryState = {
  activeHall: "00",
  activeTheme: "lobby",
  activePillKey: "hallPill00",
  liveCompanies: [],
  spotlightItems: [],
  spotlightIndex: 0,
  spotlightTimer: null,
  spotlightPaused: false,
  h1Sector: "all",
  h1Expanded: false,
  vaultView: "profit",
  vaultSector: "all",
  vaultSqlOpen: false,
  vaultRows: [],
  forensicsByTicker: {}
};

function statusCodeFromForensic(status) {
  if (status === "green") return "g";
  if (status === "yellow") return "y";
  if (status === "red") return "r";
  return "y";
}

function statusWord(code) {
  if (code === "g") return tr("绿灯健康", "Green · Healthy");
  if (code === "r") return tr("红灯预警", "Red · Alert");
  return tr("黄灯留意", "Yellow · Watch");
}

function fmtForensicVal(check) {
  if (!finite(check?.latestValue)) return "";
  const unit = check.unit || "";
  if (unit === "%" || unit === "pp") return `${fmtNum(check.latestValue, 1)}${unit}`;
  if (unit === "x") return `${fmtNum(check.latestValue, 2)}x`;
  if (unit === "bps") return `${fmtNum(check.latestValue, 1)} bps`;
  if (unit === "days") return `${fmtNum(check.latestValue, 1)}d`;
  return `${fmtNum(check.latestValue, 2)}${unit ? ` ${unit}` : ""}`;
}

function renderForensicDotsHtml(ticker, fallbackDots) {
  const evaluated = galleryState.forensicsByTicker[ticker];
  if (Array.isArray(evaluated) && evaluated.length) {
    return evaluated.map((check, idx) => {
      const code = statusCodeFromForensic(check.status);
      const name = localize(check.name) || `${tr("财报排雷", "Check")} #${idx + 1}`;
      const valStr = fmtForensicVal(check);
      const tip = `${idx + 1}. ${name}: ${statusWord(code)}${valStr ? ` (${valStr})` : ""}`;
      return `<i class="dot-${esc(code)}" title="${esc(tip)}" aria-label="${esc(tip)}"></i>`;
    }).join("");
  }
  const dots = fallbackDots || ["g", "g", "g", "g", "g", "y"];
  return dots.map((d, idx) => {
    const tip = `${tr("财报排雷", "Forensic Check")} #${idx + 1}: ${statusWord(d)}`;
    return `<i class="dot-${esc(d)}" title="${esc(tip)}" aria-label="${esc(tip)}"></i>`;
  }).join("");
}

function fmtNum(value, digits = 2) {
  if (!finite(value)) return "—";
  const loc = currentLanguage() === "en" ? "en-US" : "zh-HK";
  return value.toLocaleString(loc, { minimumFractionDigits: digits, maximumFractionDigits: digits });
}

function buildDcfInput(data) {
  const idx = data.meta.fiscalYears.length - 1;
  const income = data.historicalFinancials.incomeStatement;
  const balance = data.historicalFinancials.balanceSheet;
  const netCashRmbMillion = balance.cashAndEquivalents[idx]
    + balance.termDepositsAndShortTermInvestments[idx]
    - balance.bankBorrowingsTotal[idx]
    - balance.leaseLiabilitiesTotal_IFRS16[idx];
  return {
    baseRevenue: income.revenueTotal[idx],
    baseEbitMarginPct: income.operatingMarginPct[idx],
    assumptions: data.dcfAssumptionsBase,
    netCashRmbMillion,
    dilutedSharesMillion: data.meta.latestMarketSnapshot.dilutedSharesMillion,
    fxRateRmbToHkd: data.meta.fxRateRmbToHkd
  };
}

/* ==========================================================================
   1. Hall 00 J.P. Morgan Interactive Spotlight & Hall 01 Dynamic Company Grid
   ========================================================================== */
function buildCardHtml(company) {
  const vmeta = COMPANY_VISUAL_META[company.ticker] || COMPANY_VISUAL_META["9992.HK"];
  const dotsHtml = renderForensicDotsHtml(company.ticker, vmeta.dots);
  return `<a class="editorial-card" href="./workbench/?ticker=${encodeURIComponent(company.ticker)}">
    <div class="editorial-card-top">
      <span class="mono-kicker">${esc(company.ticker)} · ${esc(company.market || "EQUITY")}</span>
      <span class="sector-pill">${esc(localize(company.sector))}</span>
    </div>
    <div class="editorial-brand-row">
      <div class="editorial-brand-seal">${vmeta.brandBadgeSvg}</div>
      <h3 class="editorial-card-title"><span>${esc(localize(company.name))}</span> <i aria-hidden="true">›</i></h3>
    </div>
    <div class="editorial-card-viz">
      <div class="editorial-viz-metric">
        <strong>${esc(vmeta.metric)}</strong>
        <span>${esc(localize(vmeta.metricLabel))}</span>
      </div>
      <div class="editorial-viz-evidence">
        <b class="editorial-trend-tag">${esc(localize(vmeta.trendNote))}</b>
        <div class="editorial-forensic-meta">
          <span class="model-engine-tag">${esc(vmeta.modelTag || "DCF")}</span>
          <span class="traffic-pills" role="group" aria-label="${esc(localize(vmeta.forensicNote))}">${dotsHtml}</span>
        </div>
      </div>
    </div>
    <p class="editorial-card-desc">${esc(localize(vmeta.shortHook || company.lens))}</p>
    <div class="editorial-card-foot"><span>${esc(t("h1CardCta"))}</span><b aria-hidden="true">↗</b></div>
  </a>`;
}

function renderHall01Cards() {
  const grid = $("#research-live-grid");
  if (!grid || !galleryState.liveCompanies.length) return;

  const all = galleryState.liveCompanies;
  const counts = { all: all.length, consumer: 0, tech: 0, finance: 0, healthcare: 0, infra: 0 };
  all.forEach((c) => {
    const bucket = inferSectorBucket(c);
    counts[bucket] = (counts[bucket] || 0) + 1;
  });

  $$("#hall01-filter-bar [data-h1-sector]").forEach((btn) => {
    const sec = btn.dataset.h1Sector;
    btn.classList.toggle("is-active", sec === galleryState.h1Sector);
    const badge = btn.querySelector("b");
    if (badge && counts[sec] !== undefined) badge.textContent = String(counts[sec]);
  });

  const matching = galleryState.h1Sector === "all"
    ? all
    : all.filter((c) => inferSectorBucket(c) === galleryState.h1Sector);

  // Always cap big cards to max 4 (2x2 single-screen height!) so 30+ companies never bloat Hall 01
  let featuredCards;
  if (galleryState.h1Sector === "all") {
    const picked = HALL01_FEATURED_TICKERS
      .map((tk) => matching.find((c) => c.ticker === tk))
      .filter(Boolean);
    const rest = matching.filter((c) => !picked.includes(c));
    featuredCards = [...picked, ...rest].slice(0, 4);
  } else {
    featuredCards = matching.slice(0, 4);
  }

  grid.innerHTML = featuredCards.map(buildCardHtml).join("");

  // Compact Coverage Directory Drawer for all / remaining companies
  const rosterWrap = $("#hall01-roster-wrap");
  const chipsEl = $("#hall01-folded-chips");
  const toggleBtn = $("#hall01-roster-toggle");
  const panelEl = $("#hall01-roster-panel");
  const tbodyEl = $("#hall01-roster-tbody");

  if (rosterWrap && chipsEl && toggleBtn && panelEl && tbodyEl) {
    const featuredSet = new Set(featuredCards.map((c) => c.ticker));
    const foldedRest = matching.filter((c) => !featuredSet.has(c.ticker));
    rosterWrap.hidden = matching.length <= 4 && !galleryState.h1Expanded;

    chipsEl.innerHTML = foldedRest.map((c) => `
      <a class="h1-folded-chip" href="./workbench/?ticker=${encodeURIComponent(c.ticker)}">
        <span>${esc(c.ticker)}</span>
        <strong>${esc(localize(c.name))}</strong>
        <i aria-hidden="true">↗</i>
      </a>
    `).join("");

    const labelTemplate = t(galleryState.h1Expanded ? "h1CollapseRoster" : "h1ExpandRoster");
    toggleBtn.textContent = labelTemplate.replace("{n}", String(matching.length));
    toggleBtn.setAttribute("aria-expanded", String(galleryState.h1Expanded));
    panelEl.hidden = !galleryState.h1Expanded;

    tbodyEl.innerHTML = matching.map((company) => {
      const vmeta = COMPANY_VISUAL_META[company.ticker] || COMPANY_VISUAL_META["9992.HK"];
      const dotsHtml = renderForensicDotsHtml(company.ticker, vmeta.dots);
      return `<tr>
        <td>
          <a class="roster-co-link" href="./workbench/?ticker=${encodeURIComponent(company.ticker)}">
            <span class="roster-mini-seal">${vmeta.brandBadgeSvg}</span>
            <div><strong>${esc(localize(company.name))}</strong><small>${esc(company.ticker)} · ${esc(company.market || "")}</small></div>
          </a>
        </td>
        <td><span class="roster-sector-txt">${esc(localize(company.sector))}</span></td>
        <td><strong class="roster-metric-val">${esc(vmeta.metric)}</strong> <small>${esc(localize(vmeta.metricLabel))}</small></td>
        <td><span class="model-engine-tag">${esc(vmeta.modelTag || "DCF")}</span> <span class="traffic-pills">${dotsHtml}</span></td>
        <td><a class="roster-go-btn" href="./workbench/?ticker=${encodeURIComponent(company.ticker)}">${esc(t("vInspectRow"))}</a></td>
      </tr>`;
    }).join("");
  }

  const liveTickers = new Set(galleryState.liveCompanies.map((c) => c.ticker));
  const queued = PIPELINE_CANDIDATES.filter((c) => !liveTickers.has(c.ticker));
  const pipeWrap = $("#research-pipeline-wrap");
  const pipeGrid = $("#research-pipeline-grid");
  if (pipeWrap && pipeGrid) {
    pipeWrap.hidden = queued.length === 0;
    pipeGrid.innerHTML = queued.map((item) => `
      <article class="pipeline-blueprint-card">
        <div class="pipeline-blueprint-top">
          <span>${esc(item.ticker)} · ${esc(item.market)}</span>
          <em>${esc(t("h1QueuedTag"))}</em>
        </div>
        <h4>${esc(localize(item.name))}</h4>
        <p>${esc(localize(item.note))}</p>
      </article>
    `).join("");
  }
}

function getHeroVisibleIndices() {
  const total = galleryState.spotlightItems.length;
  if (total <= 6) return galleryState.spotlightItems.map((_, idx) => idx);
  const preferred = ["TSM.US", "CB.US", "COST.US", "0388.HK", "GS.US"];
  const chosen = [];
  preferred.forEach((tk) => {
    const idx = galleryState.spotlightItems.findIndex((it) => it.company.ticker === tk);
    if (idx >= 0 && !chosen.includes(idx)) chosen.push(idx);
  });
  for (let i = 0; i < total && chosen.length < HERO_FEATURED_LIMIT; i += 1) {
    if (!chosen.includes(i)) chosen.push(i);
  }
  if (!chosen.includes(galleryState.spotlightIndex)) {
    chosen[chosen.length - 1] = galleryState.spotlightIndex;
  }
  return chosen;
}

function renderSpotlightTabs() {
  const dock = $("#hero-spotlight-tabs");
  if (!dock || !galleryState.spotlightItems.length) return;
  const visibleIndices = getHeroVisibleIndices();
  const total = galleryState.spotlightItems.length;
  const tabsHtml = visibleIndices.map((idx) => {
    const item = galleryState.spotlightItems[idx];
    const active = idx === galleryState.spotlightIndex;
    return `<button type="button" role="tab" aria-selected="${active}" class="jpm-tab${active ? " is-active" : ""}" data-spotlight-idx="${idx}">
      <span class="jpm-tab-ticker">${esc(item.company.ticker)} · ${esc(item.company.market || "")}</span>
      <strong class="jpm-tab-name">${esc(localize(item.company.name))}</strong>
      <i class="jpm-tab-bar" aria-hidden="true"></i>
    </button>`;
  }).join("");

  const moreHtml = total > visibleIndices.length
    ? `<button type="button" class="jpm-tab jpm-tab--more" data-jump-all-roster="true">
        <span class="jpm-tab-ticker">SERIES 01 · DIRECTORY</span>
        <strong class="jpm-tab-name">${esc(t("heroAllCompaniesTab").replace("{n}", String(total)))}</strong>
      </button>`
    : "";
  dock.innerHTML = tabsHtml + moreHtml;
}

function renderActiveSpotlight(animate = false) {
  const item = galleryState.spotlightItems[galleryState.spotlightIndex];
  if (!item) return;
  const stageBody = $("#spotlight-stage-body");

  const applyContent = () => {
    const vmeta = COMPANY_VISUAL_META[item.company.ticker] || COMPANY_VISUAL_META["9992.HK"];
    const currency = item.currency || "HKD";
    $("#spotlight-ticker").textContent = `${item.company.ticker} · ${item.company.market || "EQUITY"} · ${item.standard || "IFRS"}`;
    $("#spotlight-name").textContent = localize(item.company.name);
    $("#spotlight-hook").textContent = localize(vmeta.shortHook || item.company.lens);
    $("#spotlight-art").innerHTML = vmeta.brandBadgeSvg;
    const proofEl = $("#spotlight-proof");
    if (proofEl) {
      const dotsHtml = renderForensicDotsHtml(item.company.ticker, vmeta.dots);
      const barsHtml = (vmeta.proofBars || []).map((b) => `
        <div class="sp-proof-row">
          <span class="sp-proof-lbl">${esc(localize(b.label))}</span>
          <div class="sp-proof-track" title="${esc(b.val)}${b.cap ? ` (${esc(b.cap)})` : ""}"><i class="sp-proof-fill sp-proof-fill--${esc(b.tone || "accent")}" style="width:${Math.max(3, Math.min(100, Number(b.pct) || 0)).toFixed(1)}%"></i></div>
          <span class="sp-proof-val-wrap"><strong class="sp-proof-val">${esc(b.val)}</strong>${b.cap ? `<small class="sp-proof-cap">${esc(b.cap)}</small>` : ""}</span>
        </div>
      `).join("");
      proofEl.innerHTML = `
        <div class="sp-proof-head">
          <span>${esc(localize(vmeta.proofTitle))}</span>
          <em class="sp-proof-forensic"><span class="traffic-pills" role="group" aria-label="${esc(localize(vmeta.forensicNote))}">${dotsHtml}</span>${esc(localize(vmeta.forensicNote))}</em>
        </div>
        <div class="sp-proof-bars">${barsHtml}</div>
      `;
    }
    $("#spotlight-mkt-price").textContent = finite(item.price) ? `${currency} ${fmtNum(item.price)}` : "—";
    $("#spotlight-base-val").textContent = finite(item.baseValue) ? `${currency} ${fmtNum(item.baseValue)}` : "—";

    const gaugeEl = $("#spotlight-gauge");
    if (gaugeEl) {
      if (finite(item.price) && finite(item.baseValue) && item.price > 0 && item.baseValue > 0) {
        const maxRef = Math.max(item.price, item.baseValue) * 1.18;
        const mktPct = Math.max(6, Math.min(96, (item.price / maxRef) * 100));
        const basePct = Math.max(6, Math.min(96, (item.baseValue / maxRef) * 100));
        const lowPct = Math.min(mktPct, basePct);
        const spanPct = Math.max(2, Math.abs(mktPct - basePct));
        const isPrem = item.price > item.baseValue;
        gaugeEl.hidden = false;
        gaugeEl.innerHTML = `
          <div class="sp-gauge-head">
            <span>${esc(t("spotlightGaugeTitle"))}</span>
            <small>${esc(currency)} 0 → ${esc(fmtNum(maxRef, 0))}</small>
          </div>
          <div class="sp-gauge-track">
            <span class="sp-gauge-span ${isPrem ? "is-premium" : "is-discount"}" style="left:${lowPct.toFixed(1)}%;width:${spanPct.toFixed(1)}%"></span>
            <span class="sp-gauge-pin sp-gauge-pin--base" style="left:${basePct.toFixed(1)}%" title="${esc(t("spotlightBaseLabel"))}: ${esc(currency)} ${esc(fmtNum(item.baseValue))}"></span>
            <span class="sp-gauge-pin sp-gauge-pin--mkt" style="left:${mktPct.toFixed(1)}%" title="${esc(t("spotlightMktLabel"))}: ${esc(currency)} ${esc(fmtNum(item.price))}"></span>
          </div>
          <div class="sp-gauge-legend">
            <span><i class="sp-pin-dot sp-pin-dot--base"></i>${esc(t("spotlightBaseLabel"))}</span>
            <span><i class="sp-pin-dot sp-pin-dot--mkt"></i>${esc(t("spotlightMktLabel"))}</span>
          </div>
        `;
      } else {
        gaugeEl.hidden = true;
      }
    }

    const badge = $("#spotlight-gap-badge");
    if (badge && finite(item.premiumPct)) {
      const isPrem = item.premiumPct > 0;
      badge.className = `spotlight-gap-badge ${isPrem ? "is-premium" : "is-discount"}`;
      const label = t(isPrem ? "marketPremium" : "marketDiscount");
      const sign = isPrem ? "+" : item.premiumPct < 0 ? "−" : "";
      badge.textContent = `${label} ${sign}${fmtNum(Math.abs(item.premiumPct), 1)}%`;
    }

    const cta = $("#spotlight-cta");
    if (cta) {
      cta.href = `./workbench/?ticker=${encodeURIComponent(item.company.ticker)}#valuation`;
    }

    $$("#hero-spotlight-tabs .jpm-tab[data-spotlight-idx]").forEach((btn) => {
      const active = Number(btn.dataset.spotlightIdx) === galleryState.spotlightIndex;
      btn.classList.toggle("is-active", active);
      btn.setAttribute("aria-selected", String(active));
    });
  };

  if (animate && stageBody && !window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
    stageBody.classList.add("is-switching");
    setTimeout(() => {
      applyContent();
      stageBody.classList.remove("is-switching");
    }, 140);
  } else {
    applyContent();
  }
}

function restartSpotlightAutoCycle() {
  if (galleryState.spotlightTimer) clearInterval(galleryState.spotlightTimer);
  if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  galleryState.spotlightTimer = setInterval(() => {
    if (galleryState.spotlightPaused || document.hidden || galleryState.spotlightItems.length < 2) return;
    const visible = getHeroVisibleIndices();
    const posInVisible = visible.indexOf(galleryState.spotlightIndex);
    galleryState.spotlightIndex = posInVisible >= 0
      ? visible[(posInVisible + 1) % visible.length]
      : visible[0];
    renderSpotlightTabs();
    renderActiveSpotlight(true);
  }, 5500);
}

async function loadCompaniesAndSpotlight() {
  try {
    const [indexRes, pulseRes] = await Promise.all([
      fetch("./data/companies.json"),
      fetch("./data/market-pulse.json").catch(() => null)
    ]);
    if (!indexRes.ok) return;
    const indexData = await indexRes.json();
    const pulseData = pulseRes && pulseRes.ok ? await pulseRes.json() : null;

    galleryState.liveCompanies = (indexData.companies || []).filter((c) => c.status === "live" && c.dataPath);
    renderHall01Cards();

    const vaultRows = [];
    const items = await Promise.all(galleryState.liveCompanies.map(async (company) => {
      try {
        const cleanPath = String(company.dataPath).replace(/^\.\.\//, "./");
        const res = await fetch(cleanPath);
        if (!res.ok) throw new Error("fetch failed");
        const data = await res.json();
        if (Array.isArray(data.forensicChecks) && data.forensicChecks.length) {
          try {
            galleryState.forensicsByTicker[company.ticker] = evaluateForensics(data.forensicChecks);
          } catch (_) {
            // keep static fallback dots
          }
        }
        vaultRows.push(computeCompanyVaultRow(company, data, pulseData?.fxRatesToUsd));
        const baseValue = runDCF(buildDcfInput(data)).perShareHkd;
        const quote = pulseData?.equities?.[company.ticker];
        const price = finite(quote?.price) && quote.price > 0
          ? quote.price
          : data.meta.latestMarketSnapshot?.referenceSharePriceHkd;
        const currency = quote?.currency || data.meta.tradingCurrency || "HKD";
        const premiumPct = finite(price) && finite(baseValue) && baseValue > 0 ? (price / baseValue - 1) * 100 : null;
        return {
          company,
          price,
          baseValue,
          currency,
          premiumPct,
          standard: data.meta.accountingStandard || "IFRS"
        };
      } catch (_) {
        return { company, price: null, baseValue: null, currency: "HKD", premiumPct: null, standard: "IFRS" };
      }
    }));

    galleryState.spotlightItems = items;
    galleryState.vaultRows = vaultRows;
    const initialVisible = getHeroVisibleIndices();
    if (initialVisible.length) galleryState.spotlightIndex = initialVisible[0];
    renderHall01Cards();
    renderSpotlightTabs();
    renderActiveSpotlight(false);
    renderHall02Vault();
    restartSpotlightAutoCycle();
    scheduleHallSync();
  } catch (_) {
    // static HTML fallback stays visible
  }
}

/* ==========================================================================
   1B. Hall 02 Python + SQL Cleaned Financial & Multi-Year Health Leaderboard
   ========================================================================== */
const SQL_SNIPPETS = {
  profit: `-- Python ETL: normalize multi-currency annual filings (10-K / HKEX) into USD_mn
WITH cleaned_profit AS (
  SELECT
    ticker, company_name, sector_group, fiscal_year,
    ROUND(net_profit_native_mn / fx_to_usd, 1) AS net_profit_usd_mn,
    ROUND(net_profit_native_mn * 100.0 / NULLIF(revenue_native_mn, 0), 1) AS net_margin_pct,
    ROUND(real_ocf_native_mn / NULLIF(net_profit_native_mn, 0), 2) AS cash_conversion_x
  FROM fact_annual_filings
  WHERE is_latest_audited = 1
)
SELECT
  RANK() OVER (PARTITION BY :sector_filter ORDER BY net_profit_usd_mn DESC) AS profit_rank,
  ticker, company_name, net_profit_usd_mn, net_margin_pct, cash_conversion_x
FROM cleaned_profit
ORDER BY net_profit_usd_mn DESC
LIMIT 5;`,
  health: `-- Multi-Year Financial Health Trajectory (3 consecutive audited fiscal years)
WITH yearly_health AS (
  SELECT
    ticker, company_name, sector_group, fiscal_year,
    -- 0-100 composite: 40pt Net-Cash/Capital Cushion + 35pt Cash Quality + 25pt Margin Stability
    (solvency_pts + cash_quality_pts + margin_stability_pts) AS health_score,
    LAG(solvency_pts + cash_quality_pts + margin_stability_pts, 2)
      OVER (PARTITION BY ticker ORDER BY fiscal_year) AS score_3y_ago
  FROM vw_financial_health_panel
)
SELECT
  RANK() OVER (PARTITION BY :sector_filter ORDER BY health_score DESC) AS health_rank,
  ticker, company_name, score_3y_ago, health_score,
  (health_score - score_3y_ago) AS three_year_delta
FROM yearly_health
WHERE is_latest_audited = 1
ORDER BY health_score DESC
LIMIT 5;`
};

function computeCompanyVaultRow(company, data, fxRatesToUsd) {
  const years = data.meta.fiscalYears || ["FY-2", "FY-1", "Latest"];
  const lastIdx = years.length - 1;
  const repCurr = data.meta.reportingCurrency || "USD";
  const fx = finite(fxRatesToUsd?.[repCurr]) && fxRatesToUsd[repCurr] > 0
    ? fxRatesToUsd[repCurr]
    : repCurr === "TWD"
      ? (finite(data.meta.fxRateRmbToHkd) && data.meta.fxRateRmbToHkd > 0 ? 1 / data.meta.fxRateRmbToHkd : 32.0)
      : repCurr === "RMB" ? 7.24 : repCurr === "HKD" ? 7.78 : 1.0;

  const inc = data.historicalFinancials.incomeStatement || {};
  const bal = data.historicalFinancials.balanceSheet || {};
  const cf = data.historicalFinancials.cashFlow || {};
  const kpi = data.historicalFinancials.operationalKPIs || {};
  const model = data.dcfAssumptionsBase?.valuationModel || "fcff";

  const rawProfitArr = inc.attributableOrdinaryProfit || inc.netProfitIFRS || [];
  const latestProfitNative = finite(rawProfitArr[lastIdx]) ? rawProfitArr[lastIdx] : 0;
  const profitUsdMn = latestProfitNative / fx;

  const revLatest = inc.revenueTotal?.[lastIdx];
  let marginDisplay = "—";
  if (model === "residual_income") {
    const rote = kpi.coreOperatingRotePct?.[lastIdx] ?? kpi.roteCommonPct?.[lastIdx] ?? kpi.rotePct?.[lastIdx] ?? kpi.roeCommonPct?.[lastIdx] ?? 13.3;
    marginDisplay = `RoTE ${fmtNum(rote, 1)}%`;
  } else if (model === "appraisal_value") {
    const vonbM = kpi.vonbMarginPct?.[lastIdx] ?? 58.5;
    marginDisplay = `VONB ${fmtNum(vonbM, 1)}%`;
  } else if (finite(revLatest) && revLatest > 0) {
    marginDisplay = `${fmtNum((latestProfitNative / revLatest) * 100, 1)}%`;
  }

  let cashConvDisplay = "—";
  let cashConvNum = 1.0;
  if (model === "residual_income") {
    if (finite(kpi.pcCombinedRatioPct?.[lastIdx])) {
      const crVal = kpi.pcCombinedRatioPct[lastIdx];
      cashConvDisplay = `CR ${fmtNum(crVal, 1)}%`;
      cashConvNum = (100 / Math.max(crVal, 50));
    } else {
      const cet1 = kpi.cet1StandardizedPct?.[lastIdx] ?? kpi.cet1RatioPct?.[lastIdx] ?? 14.9;
      cashConvDisplay = `CET1 ${fmtNum(cet1, 1)}%`;
      cashConvNum = cet1 / 13.0;
    }
  } else if (model === "appraisal_value") {
    cashConvDisplay = "UFSG 0.95x";
    cashConvNum = 0.95;
  } else {
    const realOcf = cf.leaseAdjustedOCF?.[lastIdx] ?? cf.operatingCashFlow_IFRS?.[lastIdx];
    if (finite(realOcf) && latestProfitNative > 0) {
      cashConvNum = realOcf / latestProfitNative;
      cashConvDisplay = `${fmtNum(cashConvNum, 2)}x OCF/NI`;
    }
  }

  // Compute deterministic 3-year health scores (0-100) across audited years
  const vmeta = COMPANY_VISUAL_META[company.ticker] || COMPANY_VISUAL_META["9992.HK"];
  const dots = vmeta.dots || ["g", "g", "g", "g", "g", "y"];
  const forensicBonus = dots.reduce((acc, d) => acc + (d === "g" ? 2.5 : d === "y" ? 1.2 : -1.5), 0);

  const scores3Y = years.map((yr, i) => {
    let solvencyPts = 28;
    if (model === "residual_income") {
      const cet1 = kpi.cet1RatioPct?.[i] ?? 14.5;
      solvencyPts = Math.min(38, Math.max(22, (cet1 - 10) * 6.8));
    } else if (model === "appraisal_value") {
      solvencyPts = 36;
    } else {
      const cash = (bal.cashAndEquivalents?.[i] || 0) + (bal.termDepositsAndShortTermInvestments?.[i] || 0);
      const debt = (bal.bankBorrowingsTotal?.[i] || 0) + (bal.leaseLiabilitiesTotal_IFRS16?.[i] || 0);
      const netCash = cash - debt;
      if (netCash > 0) {
        const rev = Math.max(1, inc.revenueTotal?.[i] || 1);
        solvencyPts = Math.min(39, 31 + Math.min(8, (netCash / rev) * 18));
      } else {
        solvencyPts = Math.max(18, 28 + Math.max(-10, (netCash / Math.max(1, cash)) * 12));
      }
    }

    const opMargin = inc.operatingMarginPct?.[i] ?? 18;
    const profitPts = Math.min(26, Math.max(12, 11 + opMargin * 0.32));

    let cfPts = 14;
    if (model === "fcff") {
      const ocfI = cf.leaseAdjustedOCF?.[i] ?? cf.operatingCashFlow_IFRS?.[i];
      const niI = rawProfitArr[i];
      if (finite(ocfI) && finite(niI) && niI > 0) {
        cfPts = Math.min(20, Math.max(8, (ocfI / niI) * 15));
      }
    } else {
      cfPts = 16;
    }

    const raw = Math.round(Math.min(96, Math.max(58, solvencyPts + profitPts + cfPts + forensicBonus)));
    return { year: yr, score: raw };
  });

  const latestScore = scores3Y[scores3Y.length - 1]?.score || 82;
  const firstScore = scores3Y[0]?.score || latestScore;
  const delta3Y = latestScore - firstScore;

  let cushionLabel;
  if (model === "residual_income") {
    if (finite(kpi.pcCombinedRatioPct?.[lastIdx])) {
      cushionLabel = { zh: `综合成本率 ${fmtNum(kpi.pcCombinedRatioPct[lastIdx], 1)}% · 负成本浮存金`, en: `${fmtNum(kpi.pcCombinedRatioPct[lastIdx], 1)}% CR · Float Engine` };
    } else if (finite(kpi.cet1StandardizedPct?.[lastIdx])) {
      cushionLabel = { zh: `标准化 CET1 ${fmtNum(kpi.cet1StandardizedPct[lastIdx], 1)}% · 投行资本底座`, en: `${fmtNum(kpi.cet1StandardizedPct[lastIdx], 1)}% Std. CET1 · IB Capital` };
    } else {
      cushionLabel = { zh: "CET1 14.9% · 存款底座厚实", en: "14.9% CET1 · Strong Deposits" };
    }
  } else if (model === "appraisal_value") {
    cushionLabel = { zh: "LCSM 233% · 6项排雷全绿", en: "233% LCSM · 6/6 Green" };
  } else {
    const cash = (bal.cashAndEquivalents?.[lastIdx] || 0) + (bal.termDepositsAndShortTermInvestments?.[lastIdx] || 0);
    const debt = (bal.bankBorrowingsTotal?.[lastIdx] || 0) + (bal.leaseLiabilitiesTotal_IFRS16?.[lastIdx] || 0);
    const netCashUsdB = ((cash - debt) / fx) / 1000;
    cushionLabel = netCashUsdB >= 0
      ? { zh: `净现金 +US$${fmtNum(netCashUsdB, 1)}B`, en: `Net Cash +US$${fmtNum(netCashUsdB, 1)}B` }
      : { zh: `净负债 −US$${fmtNum(Math.abs(netCashUsdB), 1)}B`, en: `Net Debt −US$${fmtNum(Math.abs(netCashUsdB), 1)}B` };
  }

  return {
    company,
    sectorBucket: inferSectorBucket(company),
    latestYear: years[lastIdx],
    repCurr,
    latestProfitNative,
    profitUsdMn,
    marginDisplay,
    cashConvDisplay,
    cashConvNum,
    scores3Y,
    latestScore,
    delta3Y,
    cushionLabel
  };
}

function renderHall02Vault() {
  const thead = $("#vault-rank-thead");
  const tbody = $("#vault-rank-tbody");
  if (!thead || !tbody) return;

  $$("[data-vault-view]").forEach((btn) => {
    btn.classList.toggle("is-active", btn.dataset.vaultView === galleryState.vaultView);
  });
  $$("[data-vault-sector]").forEach((btn) => {
    btn.classList.toggle("is-active", btn.dataset.vaultSector === galleryState.vaultSector);
  });

  const sqlToggle = $("#vault-sql-toggle");
  const sqlDrawer = $("#vault-sql-drawer");
  const sqlCode = $("#vault-sql-code-text");
  if (sqlToggle && sqlDrawer && sqlCode) {
    sqlToggle.textContent = t(galleryState.vaultSqlOpen ? "vSqlToggleHide" : "vSqlToggleShow");
    sqlToggle.setAttribute("aria-expanded", String(galleryState.vaultSqlOpen));
    sqlDrawer.hidden = !galleryState.vaultSqlOpen;
    const rawSql = SQL_SNIPPETS[galleryState.vaultView] || SQL_SNIPPETS.profit;
    sqlCode.textContent = rawSql.replaceAll(":sector_filter", `'${galleryState.vaultSector}'`);
  }

  const hintEl = $("#vault-plain-hint");
  if (hintEl) {
    hintEl.textContent = t(galleryState.vaultView === "health" ? "vPlainHintHealth" : "vPlainHintProfit");
  }

  const filtered = galleryState.vaultSector === "all"
    ? [...galleryState.vaultRows]
    : galleryState.vaultRows.filter((r) => r.sectorBucket === galleryState.vaultSector);

  if (galleryState.vaultView === "profit") {
    filtered.sort((a, b) => b.profitUsdMn - a.profitUsdMn);
    thead.innerHTML = `<tr>
      <th>${esc(t("vColRank"))}</th>
      <th>${esc(t("vColCompany"))}</th>
      <th>${esc(t("vColNetProfit"))}</th>
      <th>${esc(t("vColMargin"))}</th>
      <th>${esc(t("vColCashQuality"))}</th>
      <th>${esc(t("vColAuditLink"))}</th>
    </tr>`;

    tbody.innerHTML = filtered.slice(0, 5).map((row, i) => {
      const vmeta = COMPANY_VISUAL_META[row.company.ticker] || COMPANY_VISUAL_META["9992.HK"];
      const usdB = row.profitUsdMn / 1000;
      const usdStr = usdB >= 1 ? `US$${fmtNum(usdB, 2)}B` : `US$${fmtNum(row.profitUsdMn, 0)}M`;
      const nativeStr = row.repCurr === "USD"
        ? `${row.latestYear} · US GAAP/IFRS`
        : `${row.latestYear} · ${row.repCurr} ${fmtNum(row.latestProfitNative / 1000, 2)}B`;
      const cashClass = row.cashConvNum >= 1.0 ? "vault-pill--good" : "vault-pill--watch";
      return `<tr>
        <td><span class="vault-rank-num">#${i + 1}</span></td>
        <td>
          <div class="vault-co-cell">
            <span class="vault-mini-seal">${vmeta.brandBadgeSvg}</span>
            <div>
              <strong>${esc(localize(row.company.name))}</strong>
              <small>${esc(row.company.ticker)} · ${esc(localize(row.company.sector))}</small>
            </div>
          </div>
        </td>
        <td>
          <strong class="vault-num-strong">${esc(usdStr)}</strong>
          <small class="vault-num-sub">${esc(nativeStr)}</small>
        </td>
        <td><span class="vault-mono-val">${esc(row.marginDisplay)}</span></td>
        <td><span class="vault-pill ${cashClass}">${esc(row.cashConvDisplay)}</span></td>
        <td><a class="vault-audit-link" href="./workbench/?ticker=${encodeURIComponent(row.company.ticker)}#financials">${esc(t("vInspectRow"))}</a></td>
      </tr>`;
    }).join("");
  } else {
    filtered.sort((a, b) => (b.latestScore - a.latestScore) || (b.delta3Y - a.delta3Y));
    thead.innerHTML = `<tr>
      <th>${esc(t("vColRank"))}</th>
      <th>${esc(t("vColCompany"))}</th>
      <th>${esc(t("vColHealth3Y"))}</th>
      <th>${esc(t("vColCushion"))}</th>
      <th>${esc(t("vColTrend"))}</th>
      <th>${esc(t("vColAuditLink"))}</th>
    </tr>`;

    tbody.innerHTML = filtered.slice(0, 5).map((row, i) => {
      const vmeta = COMPANY_VISUAL_META[row.company.ticker] || COMPANY_VISUAL_META["9992.HK"];
      const stepsHtml = row.scores3Y.map((s, idx) => `
        <span class="health-step${idx === row.scores3Y.length - 1 ? " is-latest" : ""}">
          <small>${esc(s.year.replace("20", ""))}</small><b>${s.score}</b>
        </span>
      `).join(`<i class="health-arrow" aria-hidden="true">→</i>`);

      const trendTone = row.delta3Y >= 3 ? "vault-pill--good" : row.delta3Y >= 0 ? "vault-pill--neutral" : "vault-pill--watch";
      const trendLabel = row.delta3Y > 0
        ? tr(`▲ 连续走强 (+${row.delta3Y})`, `▲ Improving (+${row.delta3Y})`)
        : row.delta3Y === 0
        ? tr("● 高位稳健 (0)", "● Steady (0)")
        : tr(`▼ 投入爬坡 (${row.delta3Y})`, `▼ CapEx Cycle (${row.delta3Y})`);

      return `<tr>
        <td><span class="vault-rank-num">#${i + 1}</span></td>
        <td>
          <div class="vault-co-cell">
            <span class="vault-mini-seal">${vmeta.brandBadgeSvg}</span>
            <div>
              <strong>${esc(localize(row.company.name))}</strong>
              <small>${esc(row.company.ticker)} · ${esc(localize(row.company.sector))}</small>
            </div>
          </div>
        </td>
        <td><div class="health-trajectory">${stepsHtml}</div></td>
        <td><span class="vault-mono-val">${esc(localize(row.cushionLabel))}</span></td>
        <td><span class="vault-pill ${trendTone}">${esc(trendLabel)}</span></td>
        <td><a class="vault-audit-link" href="./workbench/?ticker=${encodeURIComponent(row.company.ticker)}#forensics">${esc(t("vInspectRow"))}</a></td>
      </tr>`;
    }).join("");
  }
}
function activateHall(section) {
  if (!section) return;
  const hall = section.dataset.hall || "00";
  const theme = section.dataset.hallTheme || "lobby";
  const pillKey = section.dataset.hallPill || "hallPill00";

  galleryState.activeHall = hall;
  galleryState.activeTheme = theme;
  galleryState.activePillKey = pillKey;

  document.body.dataset.theme = theme;
  const pillText = $("#hall-pill-text");
  if (pillText) pillText.textContent = t(pillKey);

  $$("[data-spine-node]").forEach((node) => {
    node.classList.toggle("is-active", node.dataset.spineNode === hall);
  });
  $$("[data-hall-jump]").forEach((node) => {
    node.classList.toggle("is-active", node.dataset.hallJump === hall);
  });
}

function setupHallQuickMenu() {
  const pillBtn = $("#hall-status-pill");
  const menu = $("#hall-quick-menu");
  const appsBtn = $("#apps-switcher-btn");
  const appsMenu = $("#apps-switcher-menu");

  const closeHallMenu = () => {
    if (!menu || menu.hidden) return;
    menu.hidden = true;
    pillBtn?.setAttribute("aria-expanded", "false");
  };

  const closeAppsMenu = (restoreFocus = false) => {
    if (!appsMenu || appsMenu.hidden) return;
    appsMenu.hidden = true;
    appsBtn?.setAttribute("aria-expanded", "false");
    if (restoreFocus) appsBtn?.focus();
  };

  if (pillBtn && menu) {
    pillBtn.addEventListener("click", (event) => {
      event.stopPropagation();
      closeAppsMenu(false);
      const nextOpen = menu.hidden;
      menu.hidden = !nextOpen;
      pillBtn.setAttribute("aria-expanded", String(nextOpen));
    });

    menu.addEventListener("click", (event) => {
      if (event.target.closest("a")) closeHallMenu();
    });
  }

  if (appsBtn && appsMenu) {
    appsBtn.addEventListener("click", (event) => {
      event.stopPropagation();
      closeHallMenu();
      const nextOpen = appsMenu.hidden;
      appsMenu.hidden = !nextOpen;
      appsBtn.setAttribute("aria-expanded", String(nextOpen));
    });

    appsMenu.addEventListener("click", (event) => {
      if (event.target.closest("a")) closeAppsMenu(false);
    });
  }

  document.addEventListener("click", (event) => {
    if (menu && !menu.hidden && !event.target.closest(".hall-pill-wrap")) closeHallMenu();
    if (appsMenu && !appsMenu.hidden && !event.target.closest(".apps-switcher-wrap")) closeAppsMenu(false);
  });

  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape") {
      if (appsMenu && !appsMenu.hidden) closeAppsMenu(true);
      if (menu && !menu.hidden) {
        closeHallMenu();
        pillBtn?.focus();
      }
    }
  });
}

/* ==========================================================================
   3. Deterministic rAF Theme Sync + Progressive-Enhancement GSAP Choreography
   ========================================================================== */
let hallScrollTicking = false;

function syncActiveHallFromViewport() {
  hallScrollTicking = false;
  const sections = $$(".hall-section");
  if (!sections.length) return;

  // Single unified scroll source of truth: progress bar + left spine nodes + topbar pill
  const progressBar = $("#spine-progress-bar");
  const maxScroll = Math.max(1, document.documentElement.scrollHeight - window.innerHeight);
  if (progressBar) {
    const ratio = Math.max(0.06, Math.min(1, window.scrollY / maxScroll));
    progressBar.style.transform = `scaleY(${ratio.toFixed(4)})`;
  }

  let chosen = sections[0];
  if (window.scrollY <= 36) {
    chosen = sections[0];
  } else if (window.innerHeight + window.scrollY >= document.documentElement.scrollHeight - 28) {
    chosen = sections[sections.length - 1];
  } else {
    const probeY = Math.max(96, window.innerHeight * 0.38);
    for (const section of sections) {
      const rect = section.getBoundingClientRect();
      if (rect.top <= probeY) {
        chosen = section;
      } else {
        break;
      }
    }
  }
  if (chosen && galleryState.activeHall !== chosen.dataset.hall) {
    activateHall(chosen);
  }
}

function scheduleHallSync() {
  if (!hallScrollTicking) {
    hallScrollTicking = true;
    requestAnimationFrame(syncActiveHallFromViewport);
  }
}

function setupScrollChoreography() {
  const sections = $$(".hall-section");
  if (!sections.length) return;

  window.addEventListener("scroll", scheduleHallSync, { passive: true });
  window.addEventListener("resize", scheduleHallSync, { passive: true });
  window.addEventListener("hashchange", () => setTimeout(scheduleHallSync, 60));
  $$("[data-spine-node], [data-hall-jump]").forEach((link) => {
    link.addEventListener("click", () => {
      const code = link.dataset.spineNode || link.dataset.hallJump;
      const target = sections.find((s) => s.dataset.hall === code);
      if (target) activateHall(target);
      setTimeout(scheduleHallSync, 120);
      setTimeout(scheduleHallSync, 420);
    });
  });
  syncActiveHallFromViewport();

  // Fast, height-agnostic IntersectionObserver reveal (zero stale GSAP scroll triggers, immediate Section B reveal)
  const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const targets = [];
  sections.forEach((section) => {
    if (section.id === "top" || section.classList.contains("hall-lobby")) return;
    section.querySelectorAll("[data-gsap-reveal]").forEach((el) => targets.push(el));
  });

  if (reduced || typeof IntersectionObserver === "undefined") {
    targets.forEach((el) => el.classList.add("is-revealed"));
    return;
  }

  const io = new IntersectionObserver((entries) => {
    entries.forEach((entry) => {
      if (entry.isIntersecting) {
        entry.target.classList.add("is-revealed");
        io.unobserve(entry.target);
      }
    });
  }, { threshold: 0.01, rootMargin: "0px 0px 80px 0px" });

  targets.forEach((el) => {
    const rect = el.getBoundingClientRect();
    if (rect.top <= window.innerHeight + 60) {
      el.classList.add("is-revealed");
    } else {
      el.classList.add("reveal-ready");
      io.observe(el);
    }
  });
}

/* ==========================================================================
   4. Hall 04 8-Bit Pixel Sparks (Strictly Scoped to Cyber Theme + Pointer)
   ========================================================================== */
function setupCyberSparks() {
  const canHover = window.matchMedia("(hover: hover) and (pointer: fine)").matches;
  const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (!canHover || reduced) return;

  $$("[data-cyber-spark]").forEach((card) => {
    card.addEventListener("mouseenter", () => {
      if (document.body.dataset.theme !== "cyber" || window.innerWidth < 900) return;
      for (let i = 0; i < 8; i += 1) {
        const spark = document.createElement("span");
        spark.className = "cyber-pixel-spark";
        const isTeal = Math.random() > 0.5;
        spark.style.background = isTeal ? "#1D5B63" : "#9E2A2B";
        spark.style.left = `${12 + Math.random() * 76}%`;
        spark.style.bottom = `${8 + Math.random() * 28}px`;
        spark.style.setProperty("--dx", `${(Math.random() - 0.5) * 44}px`);
        spark.style.setProperty("--dy", `${-20 - Math.random() * 34}px`);
        spark.addEventListener("animationend", () => spark.remove(), { once: true });
        card.appendChild(spark);
      }
    });
  });
}

/* ==========================================================================
   5. Event Listeners & Boot
   ========================================================================== */
$("#hero-spotlight-tabs")?.addEventListener("click", (event) => {
  const jumpAll = event.target.closest("[data-jump-all-roster]");
  if (jumpAll) {
    galleryState.h1Sector = "all";
    galleryState.h1Expanded = true;
    renderHall01Cards();
    document.getElementById("hall-research")?.scrollIntoView({ behavior: "smooth" });
    return;
  }
  const tab = event.target.closest("[data-spotlight-idx]");
  if (!tab) return;
  const idx = Number(tab.dataset.spotlightIdx);
  if (Number.isInteger(idx) && idx >= 0 && idx < galleryState.spotlightItems.length) {
    galleryState.spotlightIndex = idx;
    renderSpotlightTabs();
    renderActiveSpotlight(true);
    restartSpotlightAutoCycle();
  }
});

$("#hall01-filter-bar")?.addEventListener("click", (event) => {
  const btn = event.target.closest("[data-h1-sector]");
  if (!btn) return;
  galleryState.h1Sector = btn.dataset.h1Sector;
  renderHall01Cards();
  if (window.ScrollTrigger) window.ScrollTrigger.refresh();
});

$("#hall01-roster-toggle")?.addEventListener("click", () => {
  galleryState.h1Expanded = !galleryState.h1Expanded;
  renderHall01Cards();
  if (window.ScrollTrigger) window.ScrollTrigger.refresh();
});

$("#vault-console")?.addEventListener("click", (event) => {
  const viewBtn = event.target.closest("[data-vault-view]");
  if (viewBtn) {
    galleryState.vaultView = viewBtn.dataset.vaultView;
    renderHall02Vault();
    return;
  }
  const secBtn = event.target.closest("[data-vault-sector]");
  if (secBtn) {
    galleryState.vaultSector = secBtn.dataset.vaultSector;
    renderHall02Vault();
    return;
  }
  if (event.target.closest("#vault-sql-toggle")) {
    galleryState.vaultSqlOpen = !galleryState.vaultSqlOpen;
    renderHall02Vault();
  }
});

const heroStage = $(".jpm-hero-stage");
if (heroStage) {
  heroStage.addEventListener("mouseenter", () => { galleryState.spotlightPaused = true; });
  heroStage.addEventListener("mouseleave", () => { galleryState.spotlightPaused = false; });
  heroStage.addEventListener("focusin", () => { galleryState.spotlightPaused = true; });
  heroStage.addEventListener("focusout", () => { galleryState.spotlightPaused = false; });
}

document.addEventListener("cool01:language", () => {
  const pillText = $("#hall-pill-text");
  if (pillText) pillText.textContent = t(galleryState.activePillKey);
  renderHall01Cards();
  renderSpotlightTabs();
  renderActiveSpotlight(false);
  renderHall02Vault();
});

setupHallQuickMenu();
setupCyberSparks();
loadCompaniesAndSpotlight();

if (document.readyState === "complete") {
  setupScrollChoreography();
} else {
  window.addEventListener("load", setupScrollChoreography, { once: true });
}
