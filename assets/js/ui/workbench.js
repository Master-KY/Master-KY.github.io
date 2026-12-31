import { initI18n, currentLanguage, localize, t, tr } from "./i18n.js";
import { toTraditionalHK } from "./zh-hk-converter.js";
import { lineChart, projectionChart } from "./charts.js";
import { runDCF, buildSensitivityMatrix } from "../engines/dcf.js";
import { evaluateForensics } from "../engines/forensics.js";
import { calculateCredibility } from "../engines/credibility.js";

const $ = (selector) => document.querySelector(selector);
const $$ = (selector) => [...document.querySelectorAll(selector)];
const esc = (value) => String(value ?? "").replace(/[&<>"']/g, (char) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[char]));
const safeAuditPath = (rawPath) => {
  if (typeof rawPath !== "string") return null;
  const trimmed = rawPath.trim();
  if (!trimmed || trimmed.includes("\\") || trimmed.includes("//")) return null;
  if (/^[a-zA-Z][a-zA-Z0-9+.-]*:/.test(trimmed)) return null;
  if (!/^\.\.\/(?:data\/companies|research\/raw-notes|research\/scripts)\/[A-Za-z0-9_.\-/]+$/.test(trimmed)) return null;
  const remainder = trimmed.slice(3);
  if (remainder.split("/").some((segment) => segment === "" || segment === "." || segment === "..")) return null;
  return trimmed;
};

const safeHttpUrl = (rawUrl) => {
  if (typeof rawUrl !== "string") return null;
  const trimmed = rawUrl.trim();
  if (!/^https?:\/\//i.test(trimmed)) return null;
  try {
    const parsed = new URL(trimmed);
    return (parsed.protocol === "http:" || parsed.protocol === "https:") ? parsed.href : null;
  } catch (_) {
    return null;
  }
};
const clone = (value) => JSON.parse(JSON.stringify(value));
const last = (array) => Array.isArray(array) ? array.at(-1) : null;
const finite = (value) => typeof value === "number" && Number.isFinite(value);
const number = (value, digits = 1) => finite(value) ? value.toLocaleString(currentLanguage() === "en" ? "en-US" : "zh-HK", { minimumFractionDigits: digits, maximumFractionDigits: digits }) : "—";
const signedNumber = (value, digits = 0) => finite(value) ? `${value >= 0 ? "+" : ""}${number(value, digits)}` : "—";
const signedPercent = (value, digits = 1) => finite(value) ? `${value >= 0 ? "+" : ""}${number(value, digits)}%` : "—";
const percent = (value, digits = 1) => finite(value) ? `${number(value, digits)}%` : "—";
const latestIndex = () => state.data.meta.fiscalYears.length - 1;

const fieldLabels = {
  // 通用 / 消费零售 (IFRS)
  revenueTotal: ["总收入", "Total revenue"],
  revenueMainland: ["中国内地收入", "Mainland China revenue"],
  revenueOverseasAndHKMT: ["港澳台及海外收入", "HK, Macao, Taiwan & overseas revenue"],
  costOfSales: ["销售成本", "Cost of sales"],
  grossProfit: ["毛利", "Gross profit"],
  grossMarginPct: ["整体毛利率", "Gross margin"],
  grossMarginMainlandPct: ["内地毛利率", "Mainland gross margin"],
  grossMarginOverseasPct: ["港澳台及海外毛利率", "HKMT & overseas gross margin"],
  sellingAndDistributionExp: ["销售及分销开支", "Selling & distribution expenses"],
  adminExp: ["行政开支", "Administrative expenses"],
  operatingProfitEBIT: ["经营利润 / EBIT", "Operating profit / EBIT"],
  operatingMarginPct: ["经营利润率", "Operating margin"],
  netProfitIFRS: ["IFRS 净利润", "IFRS net profit"],
  netProfitNonIFRS: ["Non-IFRS 经调整净利润", "Non-IFRS adjusted net profit"],
  shareBasedCompensation: ["股份支付薪酬 (SBC)", "Share-based compensation (SBC)"],
  depreciationPPE: ["物业厂房设备折旧", "Depreciation of PP&E"],
  depreciationROUAssets_IFRS16: ["使用权资产折旧（IFRS 16）", "ROU depreciation (IFRS 16)"],
  amortizationIntangibles: ["无形资产摊销", "Intangible amortization"],

  // 科技硬件与软件服务 (US GAAP / Apple)
  revenueProducts: ["硬件产品收入 (Products)", "Products revenue"],
  revenueServices: ["软件与服务收入 (Services)", "Services revenue"],
  revenueGreaterChina: ["大中华区收入", "Greater China revenue"],
  productsCostOfSales: ["硬件产品销售成本", "Products cost of sales"],
  servicesCostOfSales: ["服务业务销售成本", "Services cost of sales"],
  productsGrossProfit: ["硬件产品毛利", "Products gross profit"],
  servicesGrossProfit: ["服务业务毛利", "Services gross profit"],
  grossMarginProductsPct: ["硬件产品毛利率", "Products gross margin"],
  grossMarginServicesPct: ["服务业务毛利率", "Services gross margin"],
  servicesGrossMarginPct: ["服务业务毛利率", "Services gross margin"],
  researchAndDevelopmentExp: ["研发开支 (R&D)", "Research & development (R&D)"],
  sgaExp: ["销售、一般及行政开支 (SG&A)", "Selling, general & administrative (SG&A)"],
  depreciationAndAmortization: ["折旧与摊销总额 (D&A)", "Depreciation & amortization (D&A)"],
  currentMarketableSecurities: ["流动有价证券", "Current marketable securities"],
  noncurrentMarketableSecurities: ["非流动有价证券", "Non-current marketable securities"],
  vendorNonTradeReceivables: ["供应商非贸易应收款", "Vendor non-trade receivables"],
  deferredRevenue: ["递延收入", "Deferred revenue"],
  commercialPaper: ["商业票据", "Commercial paper"],
  currentTermDebt: ["一年内到期定期债务", "Current term debt"],
  noncurrentTermDebt: ["非流动定期债务", "Non-current term debt"],
  operatingLeaseLiabilitiesCurrent: ["流动经营租赁负债", "Current operating lease liabilities"],
  operatingLeaseLiabilitiesNoncurrent: ["非流动经营租赁负债", "Non-current operating lease liabilities"],
  freeCashFlow: ["自由现金流 (FCF)", "Free cash flow (FCF)"],
  servicesRevenueSharePct: ["Services 收入占比", "Services revenue share"],
  servicesGrossProfitSharePct: ["Services 毛利占比", "Services gross-profit share"],
  greaterChinaRevenueSharePct: ["大中华区收入占比", "Greater China revenue share"],
  dilutedSharesMillion: ["加权平均摊薄股数（百万股）", "Weighted-avg diluted shares (M)"],
  cashConversionCycleDays: ["现金转换周期 (CCC)", "Cash conversion cycle (CCC)"],
  roePct: ["平均股东权益回报率 (ROE)", "Return on average equity (ROE)"],
  averageInventory: ["平均存货", "Average inventory"],
  averageTradeReceivables: ["平均贸易应收账款", "Average trade receivables"],
  averageTradePayables: ["平均应付账款", "Average trade payables"],
  dpoDays: ["应付账款周转天数 (DPO)", "Days payable outstanding (DPO)"],
  sbcToNetIncomePct: ["SBC / 净利润", "SBC / Net income"],
  sbcToBuybacksPct: ["SBC / 回购现金支出", "SBC / Share buybacks"],

  // 资产负债表与现金流公共科目
  cashAndEquivalents: ["现金及现金等价物", "Cash & cash equivalents"],
  termDepositsAndShortTermInvestments: ["定期存款及有价证券投资", "Term deposits & marketable securities"],
  tradeReceivables: ["贸易应收款项净额", "Trade receivables, net"],
  inventoryGross: ["存货原值", "Gross inventory"],
  inventoryProvision: ["存货跌价准备", "Inventory provision"],
  inventoryNet: ["存货净值", "Net inventory"],
  rightOfUseAssets_IFRS16: ["使用权资产", "Right-of-use assets"],
  intangibleAssets: ["无形资产", "Intangible assets"],
  tradePayables: ["贸易应付款项", "Trade payables"],
  contractLiabilities: ["合同负债", "Contract liabilities"],
  bankBorrowingsTotal: ["有息借款 / 债务总额", "Total debt & borrowings"],
  leaseLiabilitiesTotal_IFRS16: ["租赁负债总额", "Total lease liabilities"],
  totalEquity: ["股东权益总额", "Total shareholders' equity"],
  operatingCashFlow_IFRS: ["经营现金流（IFRS）", "Operating cash flow (IFRS)"],
  capexPPE: ["物业厂房设备资本开支 (CapEx)", "PP&E capital expenditure (CapEx)"],
  capexIntangibles: ["无形资产资本开支", "Intangible capital expenditure"],
  leasePrincipalAndInterestPaid_IFRS16: ["租赁本金及利息付款", "Lease principal & interest paid"],
  leaseAdjustedOCF: ["租赁还原后经营现金流", "Lease-adjusted OCF"],
  freeCashFlow_LeaseAdjusted: ["租赁还原后自由现金流", "Lease-adjusted free cash flow"],
  dividendsPaid: ["已付股息", "Dividends paid"],
  shareBuybacks: ["股份回购支出", "Share buybacks"],

  // 消费零售 KPI 与排雷明细
  registeredMembersMillion: ["注册会员（百万）", "Registered members (million)"],
  memberRepeatPurchaseRatePct: ["会员复购率", "Member repeat purchase rate"],
  proprietaryAndExclusiveIPRevenuePct: ["自主及独家 IP 收入占比", "Proprietary & exclusive IP revenue share"],
  top1IPRevenuePct: ["Top 1 IP 收入占比", "Top 1 IP revenue share"],
  top5IPsRevenuePct: ["Top 5 IP 收入占比", "Top 5 IP revenue share"],
  mainlandRetailStores: ["中国内地零售门店", "Mainland China retail stores"],
  overseasRetailStores: ["港澳台及海外零售门店", "HKMT & overseas retail stores"],
  inventoryGrowthPct: ["存货增速", "Inventory growth"],
  revenueGrowthPct: ["收入增速", "Revenue growth"],
  dioDays: ["存货周转天数 (DIO)", "Days inventory outstanding (DIO)"],
  provisionRatePct: ["存货拨备率", "Inventory provision rate"],
  nonIfrsGapPct: ["Non-IFRS 差异率", "Non-IFRS profit gap"],
  sbcToNetIfsPct: ["SBC / IFRS 净利润", "SBC / IFRS net profit"],
  receivablesGrowthPct: ["应收款增速", "Receivables growth"],
  overseasRevenueGrowthPct: ["海外收入增速", "Overseas revenue growth"],
  dsoDays: ["应收款周转天数 (DSO)", "Days sales outstanding (DSO)"],
  leaseLiabilitiesToEbitX: ["租赁负债 / EBIT", "Lease liabilities / EBIT"],

  // 银行业 / 金融机构专有标准科目 (Commercial Banking / FIG)
  netInterestIncome: ["净利息收入 (NII)", "Net interest income (NII)"],
  nonInterestIncome: ["非利息净收入", "Non-interest income"],
  feeAndCommissionIncome: ["手续费及佣金净收入", "Net fee & commission income"],
  tradingAndInvestmentIncome: ["交易及投资净收益", "Trading & investment income"],
  operatingExpensesTotal: ["业务及管理费 / 营业支出", "Total operating expenses"],
  preProvisionOperatingProfit: ["拨备前营业利润 (PPOP)", "Pre-provision operating profit (PPOP)"],
  creditImpairmentLosses: ["信用减值损失 / 贷款拨备 (ECL)", "Credit impairment charges (ECL)"],
  profitBeforeTax: ["除税前利润", "Profit before tax"],
  attributableOrdinaryProfit: ["归属普通股股东净利润", "Profit attributable to ordinary shareholders"],
  netInterestMarginPct: ["净息差 (NIM)", "Net interest margin (NIM)"],
  nonInterestIncomeSharePct: ["非息收入占比", "Non-interest income share"],
  feeIncomeSharePct: ["手续费及佣金收入占比", "Fee & commission income share"],
  costToIncomeRatioPct: ["成本收入比 (CIR)", "Cost-to-income ratio (CIR)"],
  creditCostBps: ["信用成本（基点）", "Credit cost (bps)"],
  loansAndAdvancesGross: ["客户贷款及垫款总额", "Gross loans & advances to customers"],
  loanLossAllowance: ["贷款减值准备余额", "Loan-loss allowance"],
  loansAndAdvancesNet: ["客户贷款及垫款净额", "Net loans & advances to customers"],
  investmentSecuritiesTotal: ["金融投资证券总额", "Financial investment securities"],
  interbankAssets: ["存放央行及同业款项", "Cash & balances at central banks / banks"],
  totalAssets: ["资产总额", "Total assets"],
  customerDeposits: ["客户存款总额", "Customer deposits"],
  casaDepositRatioPct: ["活期存款占比 (CASA)", "CASA deposit ratio"],
  totalLiabilities: ["负债总额", "Total liabilities"],
  ordinaryShareholdersEquity: ["归属普通股股东权益", "Ordinary shareholders' equity"],
  tangibleCommonEquity: ["有形普通股权益 (TCE)", "Tangible common equity (TCE)"],
  riskWeightedAssets: ["风险加权资产 (RWA)", "Risk-weighted assets (RWA)"],
  nplBalance: ["不良贷款余额", "Non-performing loans (NPL)"],
  nplRatioPct: ["不良贷款率 (NPL Ratio)", "Non-performing loan (NPL) ratio"],
  provisionCoverageRatioPct: ["不良贷款拨备覆盖率", "NPL provision coverage ratio"],
  allowanceToLoansPct: ["拨贷比", "Loan-loss allowance / gross loans"],
  cet1RatioPct: ["核心一级资本充足率 (CET1)", "CET1 capital ratio"],
  tier1CapitalRatioPct: ["一级资本充足率", "Tier 1 capital ratio"],
  totalCapitalAdequacyRatioPct: ["总资本充足率 (CAR)", "Total capital adequacy ratio"],
  loanToDepositRatioPct: ["贷存比 (LDR)", "Loan-to-deposit ratio (LDR)"],
  rotePct: ["平均有形普通股回报率 (ROTE)", "Return on tangible equity (ROTE)"],
  roaPct: ["平均总资产收益率 (ROA)", "Return on average assets (ROA)"],
  bvps: ["每股净资产 (BVPS)", "Book value per share (BVPS)"],
  tbvps: ["每股有形净资产 (TBVPS)", "Tangible book value per share (TBVPS)"],
  dps: ["每股派息 (DPS)", "Dividend per share (DPS)"],
  payoutRatioPct: ["普通股分红派息率", "Dividend payout ratio"],

  // 出处折叠面板标题
  incomeStatement: ["损益表出处", "Income statement citations"],
  balanceSheetAndNotes: ["资产负债表及附注出处", "Balance sheet & footnote citations"],
  cashFlowAndLeaseOutflow: ["现金流与资本项出处", "Cash flow & capital citations"],
  operationalKPIs: ["核心经营与监管指标出处", "Operating & regulatory KPI citations"],
  statementConvention: ["报表口径与符号约定", "Statement conventions & basis"],
  riskDetails: ["风险明细与兼容字段说明", "Risk details & compatibility notes"],
  actuarialConvention: ["精算与 IFRS 17 口径约定", "Actuarial & IFRS 17 basis conventions"],
  coreEbitConvention: ["三口径经营利润调节说明", "Three-basis operating profit conventions"],
  netCashAndInvestmentConvention: ["净现金与投资组合隔离说明", "Net cash vs. investment portfolio conventions"],
  cashFlowConvention: ["官方自由现金流复算说明", "Official free cash flow conventions"],
  nonIfrsConvention: ["IFRS 与 Non-IFRS 两套调节说明", "IFRS vs. Non-IFRS reconciliation conventions"],
  marketPulseCompatibility: ["首页行情兼容字段说明", "Homepage market-pulse compatibility notes"]
};

const canonicalStatementOrder = {
  incomeStatement: [
    "revenueTotal", "netInterestIncome", "nonInterestIncome", "feeAndCommissionIncome", "tradingAndInvestmentIncome",
    "revenueMainland", "revenueOverseasAndHKMT", "revenueProducts", "revenueServices", "revenueGreaterChina",
    "productsCostOfSales", "servicesCostOfSales", "costOfSales",
    "productsGrossProfit", "servicesGrossProfit", "grossProfit",
    "grossMarginPct", "grossMarginMainlandPct", "grossMarginOverseasPct", "grossMarginProductsPct", "grossMarginServicesPct",
    "netInterestMarginPct", "costToIncomeRatioPct",
    "researchAndDevelopmentExp", "sellingAndDistributionExp", "adminExp", "sgaExp", "operatingExpensesTotal",
    "preProvisionOperatingProfit", "creditImpairmentLosses", "operatingProfitEBIT", "operatingMarginPct", "profitBeforeTax",
    "netProfitIFRS", "attributableOrdinaryProfit", "netProfitNonIFRS",
    "shareBasedCompensation", "depreciationAndAmortization", "depreciationPPE", "depreciationROUAssets_IFRS16", "amortizationIntangibles"
  ],
  balanceSheet: [
    "cashAndEquivalents", "interbankAssets", "currentMarketableSecurities", "noncurrentMarketableSecurities", "termDepositsAndShortTermInvestments",
    "investmentSecuritiesTotal", "loansAndAdvancesGross", "loanLossAllowance", "loansAndAdvancesNet",
    "tradeReceivables", "vendorNonTradeReceivables", "inventoryGross", "inventoryProvision", "inventoryNet",
    "rightOfUseAssets_IFRS16", "intangibleAssets", "totalAssets",
    "customerDeposits", "tradePayables", "contractLiabilities", "deferredRevenue",
    "commercialPaper", "currentTermDebt", "noncurrentTermDebt", "bankBorrowingsTotal",
    "operatingLeaseLiabilitiesCurrent", "operatingLeaseLiabilitiesNoncurrent", "leaseLiabilitiesTotal_IFRS16", "totalLiabilities",
    "ordinaryShareholdersEquity", "tangibleCommonEquity", "totalEquity", "riskWeightedAssets"
  ],
  cashFlow: [
    "operatingCashFlow_IFRS", "capexPPE", "capexIntangibles", "freeCashFlow",
    "leasePrincipalAndInterestPaid_IFRS16", "leaseAdjustedOCF", "freeCashFlow_LeaseAdjusted",
    "dividendsPaid", "shareBuybacks"
  ],
  operationalKPIs: [
    "registeredMembersMillion", "memberRepeatPurchaseRatePct", "proprietaryAndExclusiveIPRevenuePct", "top1IPRevenuePct", "top5IPsRevenuePct", "mainlandRetailStores", "overseasRetailStores",
    "servicesRevenueSharePct", "servicesGrossProfitSharePct", "greaterChinaRevenueSharePct", "cashConversionCycleDays",
    "netInterestMarginPct", "nonInterestIncomeSharePct", "feeIncomeSharePct", "costToIncomeRatioPct",
    "nplRatioPct", "provisionCoverageRatioPct", "allowanceToLoansPct", "creditCostBps",
    "cet1RatioPct", "tier1CapitalRatioPct", "totalCapitalAdequacyRatioPct", "loanToDepositRatioPct", "casaDepositRatioPct",
    "rotePct", "roePct", "roaPct", "bvps", "tbvps", "dps", "payoutRatioPct", "dilutedSharesMillion"
  ]
};

const defaultAuditTrails = {
  "9992.HK": {
    reportPath: "../research/raw-notes/popmart_psychology_and_audit_report.md",
    jsonPath: "../data/companies/9992.HK.json",
    validatorPath: "../research/scripts/validate_9992.py"
  },
  "AAPL.US": {
    reportPath: "../research/raw-notes/apple_ecosystem_and_audit_report.md",
    jsonPath: "../data/companies/AAPL.US.json",
    validatorPath: "../research/scripts/validate_aapl.py"
  },
  "0005.HK": {
    reportPath: "../research/raw-notes/hsbc_banking_and_audit_report.md",
    jsonPath: "../data/companies/0005.HK.json",
    validatorPath: "../research/scripts/validate_hsbc.py"
  },
  "6862.HK": {
    reportPath: "../research/raw-notes/haidilao_dining_and_audit_report.md",
    jsonPath: "../data/companies/6862.HK.json",
    validatorPath: "../research/scripts/validate_haidilao.py"
  },
  "1299.HK": {
    reportPath: "../research/raw-notes/aia_insurance_and_audit_report.md",
    jsonPath: "../data/companies/1299.HK.json",
    validatorPath: "../research/scripts/validate_aia.py"
  },
  "0700.HK": {
    reportPath: "../research/raw-notes/tencent_ecosystem_and_audit_report.md",
    jsonPath: "../data/companies/0700.HK.json",
    validatorPath: "../research/scripts/validate_tencent.py"
  },
  "NVDA.US": {
    reportPath: "../research/raw-notes/nvidia_ai_compute_and_audit_report.md",
    jsonPath: "../data/companies/NVDA.US.json",
    validatorPath: "../research/scripts/validate_nvda.py"
  },
  "0066.HK": {
    reportPath: "../research/raw-notes/mtr_rail_property_and_audit_report.md",
    jsonPath: "../data/companies/0066.HK.json",
    validatorPath: "../research/scripts/validate_mtr.py"
  },
  "LLY.US": {
    reportPath: "../research/raw-notes/lilly_pharma_and_audit_report.md",
    jsonPath: "../data/companies/LLY.US.json",
    validatorPath: "../research/scripts/validate_lly.py"
  },
  "COST.US": {
    reportPath: "../research/raw-notes/costco_membership_and_audit_report.md",
    jsonPath: "../data/companies/COST.US.json",
    validatorPath: "../research/scripts/validate_cost.py"
  },
  "0388.HK": {
    reportPath: "../research/raw-notes/hkex_exchange_and_audit_report.md",
    jsonPath: "../data/companies/0388.HK.json",
    validatorPath: "../research/scripts/validate_hkex.py"
  },
  "GS.US": {
    reportPath: "../research/raw-notes/goldman_ib_and_audit_report.md",
    jsonPath: "../data/companies/GS.US.json",
    validatorPath: "../research/scripts/validate_gs.py"
  },
  "TSM.US": {
    reportPath: "../research/raw-notes/tsmc_foundry_and_audit_report.md",
    jsonPath: "../data/companies/TSM.US.json",
    validatorPath: "../research/scripts/validate_tsm.py"
  },
  "CB.US": {
    reportPath: "../research/raw-notes/chubb_pc_insurance_and_audit_report.md",
    jsonPath: "../data/companies/CB.US.json",
    validatorPath: "../research/scripts/validate_cb.py"
  }
};

const state = {
  data: null,
  activeCompanyMeta: null,
  allCompanies: [],
  companies: [],
  assumptions: null,
  statement: "incomeStatement",
  chartMetric: "revenue",
  forensicFilter: "all",
  dcfResult: null,
  readingMode: (() => {
    try { return localStorage.getItem("cool01-reading-mode") === "full" ? "full" : "brief"; } catch (_) { return "brief"; }
  })()
};

const accountingStd = () => state.data?.meta?.accountingStandard || "IFRS";
const tradingCurrency = () => state.data?.meta?.tradingCurrency || "HKD";
const isBankModel = () => state.assumptions?.valuationModel === "residual_income" || state.data?.dcfAssumptionsBase?.valuationModel === "residual_income";
const isInsuranceModel = () => state.assumptions?.valuationModel === "appraisal_value" || state.data?.dcfAssumptionsBase?.valuationModel === "appraisal_value";

function currencyPrefix(code = tradingCurrency()) {
  const map = { HKD: "HK$", USD: "US$", RMB: "RMB ", CNY: "RMB ", EUR: "€", GBP: "£", JPY: "¥" };
  return map[code] || `${code} `;
}

function formatSharePrice(value, digits = 2, compact = false) {
  if (!finite(value)) return "—";
  const prefix = currencyPrefix();
  const formatted = number(value, digits);
  if (compact && !prefix.endsWith(" ")) return `${prefix}${formatted}`;
  return prefix.endsWith(" ") ? `${prefix}${formatted}` : `${prefix} ${formatted}`;
}

function reportingUnitShort() {
  const unit = state.data?.meta?.unit || "";
  const map = {
    RMB_Million: "RMB mn",
    USD_Million: "USD mn",
    HKD_Million: "HKD mn",
    TWD_Million: "TWD mn",
    RMB_Billion: "RMB bn",
    USD_Billion: "USD bn",
    HKD_Billion: "HKD bn"
  };
  if (map[unit]) return map[unit];
  return `${state.data?.meta?.reportingCurrency || "RMB"} mn`;
}

function tradingCurrencyWord() {
  const code = tradingCurrency();
  const zhMap = { HKD: "港元", USD: "美元", RMB: "人民币", CNY: "人民币" };
  return tr(zhMap[code] || code, code);
}

function label(key) {
  const custom = state.data?.historicalFinancials?.customFieldLabels?.[key];
  if (custom) return localize(custom);
  const std = accountingStd();
  if (key === "netProfitIFRS" && std !== "IFRS") {
    return tr(`${std} 净利润`, `${std} net income`);
  }
  if (key === "operatingCashFlow_IFRS" && std !== "IFRS") {
    return tr(`经营现金流（${std}）`, `Operating cash flow (${std})`);
  }
  const pair = fieldLabels[key];
  if (!pair) return key;
  if (currentLanguage() === "en") return pair[1];
  return currentLanguage() === "tc" ? toTraditionalHK(pair[0]) : pair[0];
}

function resolveStatementFields(sectionName) {
  const historical = state.data?.historicalFinancials || {};
  const sectionObj = historical[sectionName] || {};
  const customOrder = historical.statementOrder?.[sectionName];
  if (Array.isArray(customOrder) && customOrder.length) {
    return customOrder.filter((key) => Array.isArray(sectionObj[key]));
  }
  const availableKeys = Object.keys(sectionObj).filter((key) => Array.isArray(sectionObj[key]));
  const canonical = (canonicalStatementOrder[sectionName] || []).filter((key) => availableKeys.includes(key));
  const extras = availableKeys.filter((key) => !canonical.includes(key));
  return [...canonical, ...extras];
}

function formatCell(key, value) {
  if (!finite(value)) return "—";
  if (key === "netInterestMarginPct" || key === "nplRatioPct" || key === "roaPct" || key === "allowanceToLoansPct") {
    return percent(value, 2);
  }
  if (/Pct$/.test(key)) return percent(value, 1);
  if (/Bps$/i.test(key)) {
    const digits = Math.abs(value - Math.round(value)) > 0.01 ? 1 : 0;
    return `${number(value, digits)} bps`;
  }
  if (/Days$/.test(key)) return `${number(value, 1)} ${tr("天", "days")}`;
  if (/Stores$|Count$/.test(key)) return number(value, 0);
  if (/TurnoverRateX$/.test(key)) return `${number(value, 1)}x`;
  if (/ToEbitX$|RatioX$|MultipleX$|RateX$/.test(key)) return `${number(value, 2)}x`;
  if (/^(bvps|tbvps|dps|eps)([A-Z]|$)/i.test(key) || /PerShare[A-Za-z]*$/i.test(key)) {
    const digits = Math.abs(value * 100 - Math.round(value * 100)) > 0.01 ? 3 : 2;
    return number(value, digits);
  }
  return number(value, 1);
}

function syncCompanySelectValues(ticker) {
  ["#company-select", "#mobile-company-select", "#drawer-company-select"].forEach((sel) => {
    const el = $(sel);
    if (el && state.companies.some((c) => c.ticker === ticker)) {
      el.value = ticker;
    }
  });
}

function renderCompanyOptions() {
  const selects = ["#company-select", "#mobile-company-select", "#drawer-company-select"]
    .map((sel) => $(sel))
    .filter(Boolean);
  if (!selects.length || !state.allCompanies.length) return;
  const currentVal = state.activeCompanyMeta?.ticker || selects[0].value;
  const optionsHtml = state.allCompanies.map((company) => {
    const isLive = company.status === "live";
    const suffix = isLive ? "" : t("comingSoonSuffix");
    return `<option value="${esc(company.ticker)}"${isLive ? "" : " disabled"}>${esc(company.ticker)} · ${esc(localize(company.name))}${esc(suffix)}</option>`;
  }).join("");
  selects.forEach((select) => {
    select.innerHTML = optionsHtml;
    if (state.companies.some((c) => c.ticker === currentVal)) {
      select.value = currentVal;
    }
  });
}

function buildOverviewKpis() {
  const { data } = state;
  const years = data.meta.fiscalYears;
  const index = latestIndex();
  const std = accountingStd();
  const income = data.historicalFinancials.incomeStatement || {};
  const cash = data.historicalFinancials.cashFlow || {};
  const kpiData = data.historicalFinancials.operationalKPIs || {};

  if (Array.isArray(data.meta.overviewKpis) && data.meta.overviewKpis.length) {
    return data.meta.overviewKpis.map((item) => ({
      name: localize(item.label),
      value: item.displayValue ? localize(item.displayValue) : String(item.value ?? "—"),
      note: localize(item.note || item.source)
    }));
  }

  const revenue = income.revenueTotal?.[index];
  const previousRevenue = income.revenueTotal?.[index - 1];
  const yoy = finite(revenue) && finite(previousRevenue) && previousRevenue !== 0 ? (revenue / previousRevenue - 1) * 100 : null;
  const netProfit = income.netProfitIFRS?.[index];

  // Card 2: Gross Margin (消费/科技) 或 净息差 NIM (银行) 或 经营利润率
  let marginCard;
  if (Array.isArray(income.grossMarginPct) && finite(income.grossMarginPct[index])) {
    marginCard = {
      name: label("grossMarginPct"),
      value: percent(income.grossMarginPct[index]),
      note: `${years[index]} (${years[0]}: ${percent(income.grossMarginPct[0])})`
    };
  } else {
    const nimSeries = income.netInterestMarginPct || kpiData.netInterestMarginPct;
    if (Array.isArray(nimSeries) && finite(nimSeries[index])) {
      marginCard = {
        name: label("netInterestMarginPct"),
        value: percent(nimSeries[index], 2),
        note: `${years[index]} (${years[0]}: ${percent(nimSeries[0], 2)})`
      };
    } else {
      marginCard = {
        name: label("operatingMarginPct"),
        value: percent(income.operatingMarginPct?.[index]),
        note: `${years[index]}`
      };
    }
  }

  // Card 4: 租赁还原 OCF (泡泡玛特) / FCF (Apple) / CET1 & ROE (银行) / 常规 OCF
  let fourthCard;
  if (isBankModel() && Array.isArray(kpiData.cet1RatioPct) && finite(kpiData.cet1RatioPct[index])) {
    const roeVal = kpiData.rotePct?.[index] ?? kpiData.roePct?.[index];
    fourthCard = {
      name: label("cet1RatioPct"),
      value: percent(kpiData.cet1RatioPct[index], 1),
      note: finite(roeVal) ? `${years[index]} · ROE ${percent(roeVal, 1)}` : years[index]
    };
  } else if (finite(cash.leaseAdjustedOCF?.[index])) {
    const leaseOcf = cash.leaseAdjustedOCF[index];
    const conv = finite(netProfit) && netProfit > 0 ? `${number(leaseOcf / netProfit, 2)}x OCF/NI` : years[index];
    fourthCard = { name: t("operatingCashFlow"), value: number(leaseOcf), note: `${years[index]} · ${conv}` };
  } else if (finite(cash.freeCashFlow?.[index])) {
    const fcf = cash.freeCashFlow[index];
    const conv = finite(netProfit) && netProfit > 0 ? `${number(fcf / netProfit, 2)}x FCF/NI` : years[index];
    fourthCard = { name: t("freeCashFlowKpi"), value: number(fcf), note: `${years[index]} · ${conv}` };
  } else {
    const ocf = cash.operatingCashFlow_IFRS?.[index];
    const conv = finite(ocf) && finite(netProfit) && netProfit > 0 ? `${number(ocf / netProfit, 2)}x OCF/NI` : years[index];
    fourthCard = { name: t("operatingCashFlowPlain"), value: number(ocf), note: `${years[index]} · ${conv}` };
  }

  return [
    { name: label("revenueTotal"), value: number(revenue), note: `${years[index]} · ${t("yoy")} ${signedPercent(yoy)}` },
    marginCard,
    { name: label("netProfitIFRS"), value: number(netProfit), note: `${years[index]} · ${std}` },
    fourthCard
  ];
}

const FORENSIC_FORMULA_ZH = {
  // 0005.HK 汇丰控股
  bank_nim_resilience: "净利息收入 ÷ 平均生息资产 × 100%",
  bank_credit_cost_and_ecl: "预期信用减值准备 (ECL) ÷ 平均客户贷款总额 × 10,000（基点）",
  bank_stage3_npl_ratio: "第三阶段（不良）客户贷款总额 ÷ 客户贷款总额 × 100%",
  bank_cet1_capital_buffer: "核心一级资本 (CET1) ÷ 风险加权资产 (RWA) × 100%",
  bank_cost_to_income_efficiency: "列账营业支出 ÷ 列账营业收入 × 100%",
  bank_loan_to_deposit_liquidity: "客户贷款净额 ÷ 客户存款总额 × 100%",
  // 0700.HK 腾讯控股
  tech_cash_conversion_fcf: "官方自由现金流 (FCF) ÷ Non-IFRS 归母净利润",
  tech_non_ifrs_quality_gap: "|Non-IFRS 归母净利 − IFRS 归母净利| ÷ IFRS 归母净利",
  tech_ai_capex_intensity: "总资本开支 (CapEx) ÷ 总收入",
  tech_sbc_buyback_offset: "股份支付薪酬 (SBC) ÷ 现金股份回购支出",
  tech_deferred_revenue_buffer: "递延收入总额 ÷ 增值服务 (VAS) 收入",
  tech_investment_balance_sheet_exposure: "股权投资组合账面价值 ÷ 总资产",
  // 1299.HK 友邦保险
  ins_vonb_margin_quality: "新业务价值 (VONB) ÷ 年化新保费 (ANP) × 100%",
  ins_csm_replenishment: "新业务合约服务边际 (CSM) ÷ 当期 CSM 释放额",
  ins_opat_earnings_quality: "|税后营运溢利 (OPAT) − IFRS 净利润| ÷ OPAT × 100%",
  ins_ufsg_capital_return_coverage: "基本自由盈余产生 (UFSG) ÷ 税后营运溢利 (OPAT) × 100%",
  ins_ev_operating_variance: "内含价值营运溢利 ÷ 期初内含价值 (EV) × 100%",
  ins_lcsm_solvency_buffer: "集团监管合资格资本资源 ÷ 集团规定资本要求 (GPCR) × 100%",
  // 6862.HK 海底捞
  hdl_lease_adjusted_cash_quality: "(IFRS 经营现金流 − 租赁本息现金流出) ÷ IFRS 净利润",
  hdl_table_turnover_health: "餐厅平均翻台率（次/天）",
  hdl_labor_and_rent_rigidity: "(员工成本 + 使用权资产折旧 + 物业租金及相关开支) ÷ 总收入 × 100%",
  hdl_store_impairment_ratio: "物业设备及使用权资产减值损失 ÷ 经营利润 (EBIT) × 100%",
  hdl_lease_leverage_rigidity: "IFRS 16 租赁负债总额 ÷ 经营利润 (EBIT)",
  hdl_payout_sustainability: "宣派股息总额 ÷ 归属股东净利润 × 100%",
  // 9992.HK 泡泡玛特
  ifrs16_cash_quality: "(经营现金流 − IFRS 16 租赁本息流出) ÷ IFRS 净利润",
  inventory_divergence_and_provision: "存货净额增速 − 收入增速；平均存货 ÷ 销售成本 × 365；跌价准备 ÷ 存货原值",
  ip_concentration_risk: "第一大 IP 收入 ÷ 总收入；前五大 IP 收入合计 ÷ 总收入",
  non_ifrs_sbc_gap: "(Non-IFRS 净利 ÷ IFRS 净利 − 1) × 100%；SBC ÷ IFRS 净利 × 100%",
  ar_channel_stuffing_check: "贸易应收款增速 vs 海外收入增速；平均应收账款 ÷ 总收入 × 365",
  lease_leverage_rigidity: "IFRS 16 租赁负债总额 ÷ 经营利润 (EBIT)",
  // AAPL.US 苹果
  fcf_cash_quality: "(经营现金流 − 资本开支 CapEx) ÷ GAAP 净利润",
  negative_working_capital_ccc: "存货天数 (DIO) + 应收天数 (DSO) − 应付天数 (DPO)（严格剔除非贸易应收）",
  capital_return_equity_leverage: "有息债务总额 ÷ 股东权益总额",
  sbc_buyback_dilution_offset: "股份支付薪酬 (SBC) ÷ GAAP 净利润 × 100%（并单列 SBC ÷ 现金回购）",
  greater_china_geo_risk: "大中华区收入 ÷ 总收入 × 100%",
  services_profit_concentration: "服务业务毛利 ÷ 总毛利 × 100%",
  // CB.US 安达保险
  pc_combined_ratio_discipline: "(产险赔付及理赔费用 + 保单获取成本 + 管理费用) ÷ 产险已赚净保费 × 100%",
  pc_cay_ex_cat_underwriting: "列报综合成本率 − 巨灾损失百分点 − 往期准备金发展百分点",
  pc_catastrophe_loss_load: "产险巨灾净损失 ÷ 产险已赚净保费 × 100%",
  pc_reserve_development_integrity: "往期准备金发展对综合成本率的影响（负值代表准备金审慎释放）",
  pc_goodwill_intangible_overhang: "(商誉 + 无形资产净额) ÷ 归属股东权益 × 100%",
  pc_financial_leverage_and_aoci: "金融债务总额 ÷ (金融债务总额 + 归属股东权益) × 100%",
  // COST.US 好市多
  retail_membership_profit_concentration: "会员费收入 ÷ 经营利润 (EBIT) × 100%",
  retail_merchandise_margin_discipline: "(商品净销售额 − 商品销售成本) ÷ 商品净销售额 × 100%",
  retail_renewal_and_deferred_quality: "全球会员续费率（%）",
  retail_ap_inventory_float: "应付账款 ÷ 商品存货 × 100%",
  retail_fcf_cash_conversion: "(经营现金流 − 资本开支) ÷ 净利润 × 100%",
  retail_sbc_buyback_dilution_check: "股份支付薪酬 (SBC) ÷ 现金回购支出 × 100%",
  // GS.US 高盛
  ib_comp_to_revenue_ratio: "员工薪酬及福利支出 ÷ 总净收入 × 100%",
  ib_efficiency_ratio: "总营业费用 ÷ 总净收入 × 100%",
  ib_awm_revenue_durability: "资产与财富管理 (AWM) 净收入 ÷ 总净收入 × 100%",
  ib_level3_fair_value_opacity: "第三层级公允价值资产 (Level 3) ÷ 普通股股东权益 × 100%",
  ib_cet1_capital_buffer: "标准法核心一级资本 (CET1) ÷ 标准法风险加权资产 × 100%",
  ib_slr_leverage_headroom: "一级资本 ÷ 补充杠杆率风险敞口总额 (SLR) × 100%",
  // LLY.US 礼来
  pharma_single_molecule_concentration: "(Mounjaro + Zepbound 收入) ÷ 总收入 × 100%",
  pharma_gtn_rebate_accrual_ratio: "销售返利与折扣计提余额 ÷ 总收入 × 100%",
  pharma_acquired_iprd_drag: "外购在研研发费用 (IPR&D) ÷ (税前利润 + 外购 IPR&D) × 100%",
  pharma_fcf_cash_conversion: "(经营现金流 − 物业设备资本开支) ÷ GAAP 净利润 × 100%",
  pharma_cip_manufacturing_overhang: "在建工程 (CIP) ÷ 物业及设备净额 × 100%",
  pharma_wholesaler_and_leverage_check: "净债务 ÷ (核心 EBIT + 折旧摊销 D&A)",
  // NVDA.US 英伟达
  semi_supply_commitment_overhang: "供应链与采购承诺总额 ÷ 年度销售成本",
  semi_customer_concentration: "披露占比 ≥10% 直接客户收入份额合计",
  semi_inventory_provision_drag: "存货及采购承诺减值计提 ÷ 总收入 × 100%",
  semi_sbc_adjusted_cash_conversion: "(官方自由现金流 − 股份支付薪酬 SBC) ÷ GAAP 净利润",
  semi_receivables_dso_quality: "平均应收账款 ÷ 总收入 × 365（天）",
  semi_cloud_and_equity_exposure: "(多年期云服务协议承诺 + 非上市战略股权) ÷ 股东权益总额 × 100%",
  // TSM.US 台积电
  foundry_capex_intensity: "资本开支总额 (CapEx) ÷ 总收入 × 100%",
  foundry_customer_concentration: "第一大客户收入 ÷ 总收入 × 100%",
  foundry_depreciation_wall: "年度折旧与摊销 (D&A) ÷ 总收入 × 100%",
  foundry_advanced_node_moat: "7nm 及以下先进制程晶圆收入占比（%）",
  foundry_fcf_dividend_coverage: "自由现金流 (FCF) ÷ 已付现金股息",
  foundry_net_cash_fortress: "(现金及有价证券 − 有息债务) ÷ 股东权益总额 × 100%"
};

const FORENSIC_FORMULA_EN_FALLBACK = {
  foundry_capex_intensity: "Capital expenditures / Total revenue × 100",
  foundry_customer_concentration: "Largest customer revenue / Total revenue × 100",
  foundry_depreciation_wall: "Depreciation & amortization / Total revenue × 100",
  foundry_advanced_node_moat: "7nm & below advanced-node wafer revenue share (%)",
  foundry_fcf_dividend_coverage: "Free cash flow / Cash dividends paid",
  foundry_net_cash_fortress: "(Cash & marketable securities − Total debt) / Total equity × 100"
};

function renderOverview() {
  const { data } = state;
  const years = data.meta.fiscalYears;
  const index = latestIndex();
  const income = data.historicalFinancials.incomeStatement;
  const std = accountingStd();
  const marketPrefix = state.activeCompanyMeta?.market ? `${state.activeCompanyMeta.market} · ` : "";
  const unitText = localize(data.meta.unitLabel) || data.meta.unit;

  const companyDisplayName = localize(data.meta.name);
  $("#company-name").textContent = `${companyDisplayName} · ${data.meta.ticker}`;
  try {
    document.title = `${companyDisplayName} (${data.meta.ticker}) — ${t("docTitleWorkbench")}`;
  } catch (_) {}
  $("#company-tagline").textContent = localize(data.meta.tagline);
  $("#nav-company-ticker").textContent = data.meta.ticker;
  $("#nav-company-market").textContent = `${marketPrefix}${std} / ${tradingCurrency()}`;
  $("#badge-standard").textContent = std;
  $("#badge-years").textContent = `${years[0]}—${years[index]}`;
  $("#badge-unit").textContent = unitText.toUpperCase();
  $("#audited-annual-note").textContent = tr(
    `经审计年度数据 (${unitText})`,
    `Audited annual figures (${unitText})`
  );

  const kpis = buildOverviewKpis();
  $("#overview-kpis").innerHTML = kpis.map((item) => {
    const compact = String(item.value ?? "").length > 12 ? " kpi-item--compact" : "";
    return `<div class="kpi-item${compact}"><span>${esc(item.name)}</span><strong>${esc(item.value)}</strong><small>${esc(item.note)}</small></div>`;
  }).join("");

  $("#regional-year").textContent = years[index];
  const revenue = income.revenueTotal?.[index];
  const customMix = data.historicalFinancials.revenueMix;
  let segments;
  if (Array.isArray(customMix) && customMix.length) {
    $("#regional-mix-title").textContent = data.historicalFinancials.revenueMixTitle
      ? localize(data.historicalFinancials.revenueMixTitle)
      : t("revenueMixBreakdown");
    segments = customMix.map((item) => ({ name: localize(item.label || item.name), value: item.value }));
  } else {
    $("#regional-mix-title").textContent = t("regionalMix");
    segments = [
      { name: t("mainlandRevenue"), value: income.revenueMainland?.[index] },
      { name: t("overseasRevenue"), value: income.revenueOverseasAndHKMT?.[index] }
    ];
  }
  const mixDenom = finite(data.historicalFinancials.revenueMixDenominator) && data.historicalFinancials.revenueMixDenominator > 0
    ? data.historicalFinancials.revenueMixDenominator
    : revenue;
  $("#regional-mix").innerHTML = segments.map((segment) => {
    const share = finite(segment.value) && finite(mixDenom) && mixDenom ? (segment.value / mixDenom) * 100 : null;
    return `<div class="region-row"><div><span>${esc(segment.name)}</span><strong>${percent(share)}</strong></div><div class="region-track"><div class="region-fill" style="transform:scaleX(${Math.max(0, Math.min(1, (share || 0) / 100))})"></div></div><span>${number(segment.value)} ${esc(unitText)}</span></div>`;
  }).join("");

  renderMainChart();
}

function renderMainChart() {
  const income = state.data.historicalFinancials.incomeStatement || {};
  const kpiData = state.data.historicalFinancials.operationalKPIs || {};
  const insuranceMode = isInsuranceModel();
  const hasVonb = insuranceMode && Array.isArray(kpiData.vonb) && kpiData.vonb.some(finite);
  const hasOpat = insuranceMode && Array.isArray(income.operatingProfitAfterTax_OPAT) && income.operatingProfitAfterTax_OPAT.some(finite);
  const hasVonbMargin = insuranceMode && Array.isArray(kpiData.vonbMarginPct) && kpiData.vonbMarginPct.some(finite);
  const hasGrossMargin = Array.isArray(income.grossMarginPct) && income.grossMarginPct.some(finite);
  const nimSeries = income.netInterestMarginPct || kpiData.netInterestMarginPct;
  const hasNim = !hasGrossMargin && !hasVonbMargin && Array.isArray(nimSeries) && nimSeries.some(finite);

  const revenueOptionLabel = hasVonb ? label("vonb") : t("revenue");
  const revenueSeries = hasVonb ? kpiData.vonb : (income.revenueTotal || []);
  const profitOptionLabel = hasOpat ? label("operatingProfitAfterTax_OPAT") : label("netProfitIFRS");
  const profitSeries = hasOpat ? income.operatingProfitAfterTax_OPAT : (income.netProfitIFRS || []);
  const marginOptionLabel = hasVonbMargin
    ? label("vonbMarginPct")
    : hasGrossMargin
      ? t("margin")
      : hasNim
        ? label("netInterestMarginPct")
        : label("operatingMarginPct");
  const marginSeries = hasVonbMargin
    ? kpiData.vonbMarginPct
    : hasGrossMargin
      ? income.grossMarginPct
      : hasNim
        ? nimSeries
        : (income.operatingMarginPct || []);
  const marginDigits = hasNim ? 2 : 1;

  const unitText = localize(state.data.meta.unitLabel) || reportingUnitShort();
  const config = {
    revenue: { values: revenueSeries, title: revenueOptionLabel, formatter: (v) => number(v, (Math.abs(v) < 1e-9 || Math.abs(v) >= 1000) ? 0 : 1), unit: unitText },
    profit: { values: profitSeries, title: profitOptionLabel, formatter: (v) => number(v, 0), unit: unitText },
    margin: { values: marginSeries, title: marginOptionLabel, formatter: (v) => percent(v, marginDigits), unit: "%" }
  }[state.chartMetric];

  $("#main-chart").innerHTML = lineChart({ labels: state.data.meta.fiscalYears, values: config.values, title: config.title, formatter: config.formatter, unit: config.unit });
  const select = $("#chart-metric");
  select.options[0].textContent = revenueOptionLabel;
  select.options[1].textContent = profitOptionLabel;
  select.options[2].textContent = marginOptionLabel;
  select.value = state.chartMetric;
}

function splitExecutiveLead(rawText) {
  const text = String(rawText ?? "").trim();
  if (!text) return { lead: "", rest: "" };
  const cnIdx = text.indexOf("。");
  if (cnIdx > 0 && cnIdx < text.length - 1) {
    return {
      lead: text.slice(0, cnIdx + 1).trim(),
      rest: text.slice(cnIdx + 1).trim()
    };
  }
  const skipAbbrev = /(?:^|\s)(?:p|pp|vs|Inc|Corp|Ltd|Co|No|Fig|e\.g|i\.e|U\.S)$/i;
  const re = /\.\s+(?=[A-Z0-9"'(])/g;
  let m;
  while ((m = re.exec(text)) !== null) {
    if (m.index < 32) continue;
    const before = text.slice(Math.max(0, m.index - 8), m.index);
    if (skipAbbrev.test(before)) continue;
    return {
      lead: text.slice(0, m.index + 1).trim(),
      rest: text.slice(m.index + m[0].length).trim()
    };
  }
  return { lead: text, rest: "" };
}

function inferPillDimension(rawText, matchIndex, valText) {
  const isEn = currentLanguage() === "en";
  const prefix = rawText.slice(Math.max(0, matchIndex - 22), matchIndex).trim();
  const suffix = rawText.slice(matchIndex + valText.length, matchIndex + valText.length + 16).trim();
  const windowText = `${prefix} ${suffix}`.toLowerCase();

  if (/1\/\d+/.test(valText)) {
    return tr("隐藏概率", "Odds");
  }
  const rules = [
    [/毛利率|gross margin/, "毛利率", "GM"],
    [/净利率|net margin/, "净利率", "Net Margin"],
    [/经营利润率|营业利润率|operating margin|ebit/, "经营利润率", "EBIT"],
    [/复购|repeat|续费|renewal/, "复购/续费", "Retention"],
    [/海外|国际|overseas|international/, "海外表现", "Overseas"],
    [/门店|单店|store|翻台|turnover/, "门店指标", "Store KPI"],
    [/毛利|gross profit/, "毛利贡献", "GP"],
    [/收入占比|营收占比|revenue share|占比|share/, "收入占比", "Share"],
    [/收入|营收|revenue|sales/, "收入指标", "Revenue"],
    [/现金流|cash flow|fcf|ocf/, "现金流", "Cash"],
    [/会员|用户|活跃|member|active|mau/, "用户规模", "Users"],
    [/回购|buyback|分红|dividend|派息/, "股东回报", "Return"],
    [/市占|份额|market share/, "市占率", "Share"],
    [/增速|增长|cagr|growth|yoy|同比/, "同比增速", "Growth"],
    [/研发|r&d|capex|资本开支/, "投入强度", "Spend"],
    [/roe|rote|roic/, "资本回报", "Return"],
    [/息差|nim|成本收入|cir|cet1|不良|npl/, "银行指标", "Bank KPI"],
    [/vonb|csm|ev|保费|承保|综合成本/, "保险指标", "Ins. KPI"]
  ];
  for (const [re, zhLbl, enLbl] of rules) {
    if (re.test(windowText)) return tr(zhLbl, enLbl);
  }
  if (valText.includes("→")) return tr("变化区间", "Trend");
  return isEn ? "Signal" : tr("关键量化", "Signal");
}

function extractMetricPills(rawText, limit = 3) {
  const text = String(rawText ?? "");
  if (!text) return [];
  const found = [];
  const pushUnique = (val, matchIndex) => {
    const clean = val.trim();
    if (clean && !found.some((item) => item.val === clean) && found.length < limit) {
      const ctxStart = Math.max(0, matchIndex - 20);
      const ctxEnd = Math.min(text.length, matchIndex + clean.length + 24);
      const context = text.slice(ctxStart, ctxEnd).replace(/\s+/g, " ").trim();
      found.push({
        dim: inferPillDimension(text, matchIndex, clean),
        val: clean,
        context
      });
    }
  };
  const shiftRe = /([+-]?\d+(?:,\d{3})*(?:\.\d+)?(?:\s*(?:%|pp|bps|x)))\s*(?:跃升至|升至|提升至|下降至|微降至|降至|扩张至|至|to|→)\s*([+-]?\d+(?:,\d{3})*(?:\.\d+)?(?:\s*(?:%|pp|bps|x)))/gi;
  let m;
  while ((m = shiftRe.exec(text)) !== null) {
    pushUnique(`${m[1].replace(/\s+/g, "")} → ${m[2].replace(/\s+/g, "")}`, m.index);
  }
  const tokenRe = /(?:HK\$|US\$|RMB\s*)?[+-−]?\d+(?:,\d{3})*(?:\.\d+)?(?:\s*(?:%|pp|bps|x|B|M|百万人|百萬人))|\b1\/\d+\b/g;
  while ((m = tokenRe.exec(text)) !== null) {
    const tok = m[0].trim();
    if (/^(?:19|20)\d{2}$/.test(tok)) continue;
    if (found.some((existing) => existing.val.includes(tok))) continue;
    pushUnique(tok, m.index);
  }
  return found;
}

function renderBehavior() {
  const moatMeta = state.data.meta?.moatSection;
  $("#nav-behavior-label").textContent = moatMeta?.nav ? localize(moatMeta.nav) : t("navBehavior");
  $("#behavior-heading").textContent = moatMeta?.title ? localize(moatMeta.title) : t("behaviorTitle");
  $("#behavior-note").textContent = moatMeta?.note ? localize(moatMeta.note) : t("behaviorNote");

  const isFull = state.readingMode === "full";
  const items = state.data.behavioralMoat || [];
  $("#behavior-list").innerHTML = items.map((item, index) => {
    const logicFull = localize(item.psychologyLogic);
    const impactFull = localize(item.financialImpact);
    const logicSplit = splitExecutiveLead(logicFull);
    const impactSplit = splitExecutiveLead(impactFull);
    const logicPills = extractMetricPills(logicFull, 2);
    const impactPills = extractMetricPills(impactFull, 3);

    const renderPills = (pills) => pills.length
      ? `<div class="mck-pill-row">${pills.map((p) => `<span class="mck-metric-pill" title="${esc(p.context)}"><em class="mck-pill-dim">${esc(p.dim)}</em><b>${esc(p.val)}</b></span>`).join("")}</div>`
      : "";

    return `
    <article class="behavior-item">
      <header class="behavior-head">
        <span class="behavior-id">${String(index + 1).padStart(2, "0")}</span>
        <h3>${esc(localize(item.title))}</h3>
      </header>
      <div class="behavior-columns">
        <div class="behavior-card behavior-logic-card">
          <div class="behavior-card-top">
            <span class="behavior-card-label">${esc(t("psychology"))}</span>
            ${renderPills(logicPills)}
          </div>
          <p class="mck-lead">${esc(logicSplit.lead)}</p>
          ${logicSplit.rest ? `<details class="mck-drawer"${isFull ? " open" : ""}><summary>${esc(t("expandAnalysis"))}</summary><p class="mck-rest">${esc(logicSplit.rest)}</p></details>` : ""}
        </div>
        <div class="behavior-card behavior-impact">
          <div class="behavior-card-top">
            <span class="behavior-card-label">${esc(t("financialImpact"))}</span>
            ${renderPills(impactPills)}
          </div>
          <p class="mck-lead">${esc(impactSplit.lead)}</p>
          ${impactSplit.rest ? `<details class="mck-drawer"${isFull ? " open" : ""}><summary>${esc(t("expandAnalysis"))}</summary><p class="mck-rest">${esc(impactSplit.rest)}</p></details>` : ""}
        </div>
      </div>
      <details class="behavior-details"${isFull ? " open" : ""}><summary>${esc(t("evidence"))}</summary><p>${esc(localize(item.source))}</p></details>
    </article>
  `;
  }).join("") || `<p class="empty-state">${esc(t("noData"))}</p>`;
}

function renderFinancials() {
  const historical = state.data.historicalFinancials;
  const years = state.data.meta.fiscalYears;
  const unitText = localize(state.data.meta.unitLabel) || state.data.meta.unit;

  $("#financial-note").textContent = historical.financialNote
    ? localize(historical.financialNote)
    : tr(
      `单位：${unitText}（百分比、天数、股数与每股指标除外），附注原页出处随表同步列示。`,
      `Unit: ${unitText} (except percentages, days, share counts, and per-share metrics). Primary filing citations shown below.`
    );

  const customTabs = historical.tabLabels || {};
  const hasLeaseAdj = Array.isArray(historical.cashFlow?.leaseAdjustedOCF);
  $("#tab-income").textContent = customTabs.incomeStatement ? localize(customTabs.incomeStatement) : t("incomeStatement");
  $("#tab-balance").textContent = customTabs.balanceSheet ? localize(customTabs.balanceSheet) : t("balanceSheet");
  $("#tab-cashflow").textContent = customTabs.cashFlow
    ? localize(customTabs.cashFlow)
    : (hasLeaseAdj ? t("cashFlow") : t("cashFlowPlain"));
  $("#tab-kpis").textContent = customTabs.operationalKPIs ? localize(customTabs.operationalKPIs) : t("operationalKPIs");

  const fields = resolveStatementFields(state.statement);
  $("#financial-head").innerHTML = `<tr><th>${esc(t("year"))}</th>${years.map((year) => `<th>${esc(year)}</th>`).join("")}</tr>`;
  $("#financial-body").innerHTML = fields.map((key) => `<tr><td>${esc(label(key))}</td>${(historical[state.statement]?.[key] || []).map((value) => `<td>${esc(formatCell(key, value))}</td>`).join("")}</tr>`).join("");
  $$("#financial-tabs button").forEach((button) => button.classList.toggle("is-active", button.dataset.statement === state.statement));
  const citationKey = { incomeStatement: "incomeStatement", balanceSheet: "balanceSheetAndNotes", cashFlow: "cashFlowAndLeaseOutflow", operationalKPIs: "operationalKPIs" }[state.statement];
  const citationObj = historical.citations?.[citationKey] || state.data.citations?.statementConvention;
  $("#financial-citation").textContent = citationObj ? `${t("source")}: ${localize(citationObj)}` : "";
}

function formatCheckUnitValue(unit, value) {
  if (!finite(value)) return "—";
  if (unit === "x") return `${number(value, 2)}x`;
  if (unit === "pp") return `${value > 0 ? "+" : ""}${number(value, 1)} pp`;
  if (unit === "bps") {
    const digits = Math.abs(value - Math.round(value)) > 0.01 ? 1 : 0;
    return `${number(value, digits)} bps`;
  }
  if (unit === "days") return `${number(value, 1)} ${tr("天", "d")}`;
  const pctDigits = Math.abs(value * 10 - Math.round(value * 10)) > 0.01 ? 2 : 1;
  return percent(value, pctDigits);
}

function checkValue(check) {
  return formatCheckUnitValue(check.unit, check.latestValue);
}

function renderForensics() {
  const checks = evaluateForensics(state.data.forensicChecks || []);
  const years = state.data.meta.fiscalYears || [];
  const latestYear = years[latestIndex()] || "";
  const latestLabel = tr(`${latestYear} 最新值`, `${latestYear} Latest`);
  const isFull = state.readingMode === "full";
  const statuses = ["all", "green", "yellow", "red"];
  $("#forensic-summary").innerHTML = statuses.map((status) => {
    const count = status === "all" ? checks.length : checks.filter((check) => check.status === status).length;
    return `<button type="button" data-filter="${status}" class="${state.forensicFilter === status ? "is-active" : ""}">${status === "all" ? "" : `<span class="status-dot ${status}"></span>`}<span>${esc(t(status))}</span><strong>${count}</strong></button>`;
  }).join("");
  const visible = checks.filter((check) => state.forensicFilter === "all" || check.status === state.forensicFilter);
  $("#forensic-list").innerHTML = visible.map((check) => {
    const metrics = Object.entries(check.metrics || {}).map(([key, values]) => {
      const seriesText = Array.isArray(values) && values.length > 1
        ? values.map((v) => formatCell(key, v)).join(" → ")
        : formatCell(key, last(values));
      return `<div><dt>${esc(label(key))}</dt><dd>${esc(seriesText)}</dd></div>`;
    }).join("");
    const rawFormula = check.formula;
    let formulaText = "";
    if (typeof rawFormula === "object" && rawFormula) {
      formulaText = localize(rawFormula);
    } else if (currentLanguage() !== "en" && FORENSIC_FORMULA_ZH[check.id]) {
      const zhFormula = FORENSIC_FORMULA_ZH[check.id];
      formulaText = currentLanguage() === "tc" ? toTraditionalHK(zhFormula) : zhFormula;
    } else {
      formulaText = rawFormula || FORENSIC_FORMULA_EN_FALLBACK[check.id] || "";
    }
    const calcText = check.calculation ? localize(check.calculation) : formulaText;
    const trendSeries = Array.isArray(check.valuesByYear) && check.valuesByYear.length
      ? check.valuesByYear.map((v, idx) => `${years[idx] || `Y${idx + 1}`}: ${formatCheckUnitValue(check.unit, v)}`).join("  →  ")
      : "";
    const fullCommentary = localize(check.cpaCommentary);
    const commSplit = splitExecutiveLead(fullCommentary);
    return `<article class="forensic-item forensic-item--${esc(check.status)}"><div class="forensic-title"><span class="status-dot ${esc(check.status)}"></span><div><h3>${esc(localize(check.name))}</h3><p>${esc(formulaText)}</p></div></div><div class="forensic-value"><strong>${esc(checkValue(check))}</strong><span>${esc(latestLabel)}</span></div><p class="forensic-commentary mck-lead">${esc(commSplit.lead)}</p><details class="forensic-details"${isFull ? " open" : ""}><summary>${esc(t("details"))}</summary>${commSplit.rest ? `<p class="mck-rest forensic-rest-note">${esc(commSplit.rest)}</p>` : ""}<div class="forensic-calc-box"><div class="forensic-calc-row"><span>${esc(t("calculationBreakdown"))}</span><code>${esc(calcText)}</code></div>${trendSeries ? `<div class="forensic-calc-row"><span>${esc(t("threeYearTrend"))}</span><code>${esc(trendSeries)}</code></div>` : ""}</div>${metrics ? `<dl>${metrics}</dl>` : ""}<p class="forensic-source">${esc(t("source"))}: ${esc(localize(check.source))}</p></details></article>`;
  }).join("") || `<p class="empty-state">${esc(t("noData"))}</p>`;
}

function dcfInput() {
  const { data } = state;
  const i = latestIndex();
  const income = data.historicalFinancials.incomeStatement || {};
  const balance = data.historicalFinancials.balanceSheet || {};
  const kpis = data.historicalFinancials.operationalKPIs || {};

  if (isInsuranceModel()) {
    const baseEmbeddedValue = finite(state.assumptions.baseEmbeddedValue)
      ? state.assumptions.baseEmbeddedValue
      : balance.embeddedValue_EV?.[i];
    const baseVonb = finite(state.assumptions.baseVonb)
      ? state.assumptions.baseVonb
      : kpis.vonb?.[i];
    if (!finite(baseEmbeddedValue) || !finite(baseVonb)) throw new Error(t("noData"));
    return {
      baseEmbeddedValue,
      baseVonb,
      assumptions: state.assumptions,
      dilutedSharesMillion: data.meta.latestMarketSnapshot.dilutedSharesMillion,
      fxRateRmbToHkd: data.meta.fxRateRmbToHkd
    };
  }

  if (isBankModel()) {
    const baseBookValue = finite(state.assumptions.baseBookValue)
      ? state.assumptions.baseBookValue
      : (balance.tangibleCommonEquity?.[i] ?? balance.ordinaryShareholdersEquity?.[i] ?? balance.totalEquity?.[i]);
    const baseRoePct = finite(state.assumptions.baseRoePct)
      ? state.assumptions.baseRoePct
      : (kpis.rotePct?.[i] ?? kpis.roePct?.[i] ?? state.assumptions.roeTargetPct);
    if (!finite(baseBookValue)) throw new Error(t("noData"));
    return {
      baseBookValue,
      baseRoePct,
      assumptions: state.assumptions,
      dilutedSharesMillion: data.meta.latestMarketSnapshot.dilutedSharesMillion,
      fxRateRmbToHkd: data.meta.fxRateRmbToHkd
    };
  }

  const parts = [balance.cashAndEquivalents?.[i], balance.termDepositsAndShortTermInvestments?.[i], balance.bankBorrowingsTotal?.[i], balance.leaseLiabilitiesTotal_IFRS16?.[i]];
  if (!parts.every(finite)) throw new Error(t("noData"));
  const netCash = parts[0] + parts[1] - parts[2] - parts[3];
  return {
    baseRevenue: income.revenueTotal[i],
    baseEbitMarginPct: income.operatingMarginPct[i],
    assumptions: state.assumptions,
    netCashRmbMillion: netCash,
    dilutedSharesMillion: data.meta.latestMarketSnapshot.dilutedSharesMillion,
    fxRateRmbToHkd: data.meta.fxRateRmbToHkd
  };
}

function syncDcfControls() {
  const bankMode = isBankModel();
  const insuranceMode = isInsuranceModel();
  $("#fcff-control-set").hidden = bankMode || insuranceMode;
  $("#bank-ri-control-set").hidden = !bankMode;
  const insSet = $("#insurance-av-control-set");
  if (insSet) insSet.hidden = !insuranceMode;

  if (insuranceMode) {
    const insMapping = {
      "ev-mult": "evMultiplierPct",
      "vonb-growth": "vonbGrowth5YrPct",
      rdr: "riskDiscountRatePct",
      "av-terminal": "terminalGrowthPct"
    };
    Object.entries(insMapping).forEach(([id, key]) => {
      $(`#${id}-slider`).value = state.assumptions[key];
      $(`#${id}-output`).textContent = percent(state.assumptions[key], key === "evMultiplierPct" ? 0 : 1);
    });
    return;
  }

  if (bankMode) {
    const bankMapping = {
      roe: "roeTargetPct",
      ke: "costOfEquityPct",
      payout: "payoutRatioPct",
      "bank-terminal": "terminalGrowthPct"
    };
    Object.entries(bankMapping).forEach(([id, key]) => {
      $(`#${id}-slider`).value = state.assumptions[key];
      $(`#${id}-output`).textContent = percent(state.assumptions[key], key === "payoutRatioPct" ? 0 : 1);
    });
    return;
  }

  const mapping = { growth: "revenueCagr5YrBasePct", ebit: "ebitMarginTargetPct", wacc: "waccBasePct", terminal: "terminalGrowthPct" };
  Object.entries(mapping).forEach(([id, key]) => {
    $(`#${id}-slider`).value = state.assumptions[key];
    $(`#${id}-output`).textContent = percent(state.assumptions[key]);
  });
  $("#tax-input").value = state.assumptions.effectiveTaxRatePct;
  $("#capex-input").value = state.assumptions.capexPctOfRevenue;
}

function computeLatestEbitda() {
  const i = latestIndex();
  const income = state.data.historicalFinancials.incomeStatement || {};
  if (finite(income.ebitdaRecurrent?.[i])) return income.ebitdaRecurrent[i];
  const ebit = income.operatingProfitEBIT?.[i];
  if (!finite(ebit)) return null;
  const daVal = finite(income.depreciationAndAmortization?.[i])
    ? income.depreciationAndAmortization[i]
    : income.depreciationAndAmortisation?.[i];
  const da = finite(daVal)
    ? daVal
    : (income.depreciationPPE?.[i] || 0) + (income.depreciationROUAssets_IFRS16?.[i] || 0) + (income.amortizationIntangibles?.[i] || 0);
  return ebit + da;
}

function renderMultiplesFootballField(input, result) {
  const panel = $("#multiples-panel");
  const container = $("#football-field");
  const comp = state.data.dcfAssumptionsBase?.comparableMultiples;
  const i = latestIndex();
  const fy = state.data.meta.fiscalYears[i];
  const std = accountingStd();
  const income = state.data.historicalFinancials.incomeStatement || {};
  const netProfit = income.attributableOrdinaryProfit?.[i] ?? income.attributableProfit?.[i] ?? income.netProfitIFRS?.[i];
  const refPrice = state.data.meta.latestMarketSnapshot?.referenceSharePriceHkd;
  const { dilutedSharesMillion: shares, fxRateRmbToHkd: fx } = input;
  const bankMode = isBankModel();
  const insuranceMode = isInsuranceModel();

  const deltaBadge = $("#ref-delta-badge");
  if (finite(refPrice) && refPrice > 0) {
    const deltaPct = (result.perShareHkd / refPrice - 1) * 100;
    deltaBadge.hidden = false;
    deltaBadge.className = `ref-delta-badge ${deltaPct >= 0 ? "is-upside" : "is-downside"}`;
    deltaBadge.textContent = `${t("vsRefPrice")} ${formatSharePrice(refPrice, 2, true)}: ${signedPercent(deltaPct, 1)}`;
  } else {
    deltaBadge.hidden = true;
  }

  if (insuranceMode) {
    const evBase = input.baseEmbeddedValue;
    const opat = income.operatingProfitAfterTax_OPAT?.[i] ?? netProfit;
    const impliedPev = result.impliedPev;
    const impliedNbv = result.impliedNbvMultiple;
    const impliedPopat = finite(opat) && opat > 0 ? result.equityValue / opat : null;
    $("#implied-pe").textContent = finite(impliedPev) ? `${number(impliedPev, 2)}x` : "—";
    $("#implied-ev-ebitda").textContent = finite(impliedNbv) ? `${number(impliedNbv, 2)}x` : "—";

    if (!comp || !Array.isArray(comp.targetPEVRange) || !Array.isArray(comp.targetPOPATRange) || !finite(evBase) || !finite(opat)) {
      panel.hidden = true;
      return;
    }
    panel.hidden = false;

    const [pevLow, pevHigh] = comp.targetPEVRange;
    const [popatLow, popatHigh] = comp.targetPOPATRange;
    const pevPriceLow = ((pevLow * evBase) / shares) * fx;
    const pevPriceHigh = ((pevHigh * evBase) / shares) * fx;
    const popatPriceLow = ((popatLow * opat) / shares) * fx;
    const popatPriceHigh = ((popatHigh * opat) / shares) * fx;

    const maxCandidate = Math.max(result.perShareHkd, pevPriceHigh, popatPriceHigh, finite(refPrice) ? refPrice : 0, 1);
    const scaleMax = maxCandidate * 1.15;
    const pos = (val) => Math.max(0, Math.min(100, (val / scaleMax) * 100));
    const buildRefLine = (withBadge = false) => {
      if (!finite(refPrice) || refPrice <= 0) return "";
      const leftPct = pos(refPrice);
      const alignCls = leftPct < 16 ? " is-left" : (leftPct > 84 ? " is-right" : "");
      const badge = withBadge
        ? `<span class="ff-ref-badge${alignCls}">${esc(tr("现价", "Ref"))} ${esc(formatSharePrice(refPrice, 2, true))}</span>`
        : "";
      return `<span class="ff-ref-line" style="left:${leftPct.toFixed(2)}%" title="${esc(t("refPriceLabel"))}: ${esc(formatSharePrice(refPrice, 2))}">${badge}</span>`;
    };
    const axisTicksHtml = `
      <div class="ff-axis-ticks" aria-hidden="true">
        <span>${esc(formatSharePrice(0, 0, true))}</span>
        <span>${esc(formatSharePrice(scaleMax / 2, 0, true))}</span>
        <span>${esc(formatSharePrice(scaleMax, 0, true))}</span>
      </div>`;

    let refImpliedText = "";
    if (finite(refPrice) && refPrice > 0) {
      const mktEquityReporting = (refPrice / fx) * shares;
      const mktPev = mktEquityReporting / evBase;
      const mktPopat = mktEquityReporting / opat;
      refImpliedText = `${t("refPriceLabel")}: ${formatSharePrice(refPrice, 2)} (${fy} P/EV ${number(mktPev, 2)}x · P/OPAT ${number(mktPopat, 1)}x)`;
    }
    const peersList = Array.isArray(comp.peers) && comp.peers.length ? `${t("ffPeersLabel")}: ${comp.peers.join(" · ")}` : "";

    container.innerHTML = `
      <div class="ff-row ff-row--first">
        <div class="ff-row-head">
          <span>${esc(t("ffAvBar"))}</span>
          <strong>${esc(formatSharePrice(result.perShareHkd, 2))} <small>(${esc(fy)} P/EV ${number(impliedPev, 2)}x · NBV ${number(impliedNbv, 2)}x · P/OPAT ${number(impliedPopat, 1)}x)</small></strong>
        </div>
        <div class="ff-track">
          <span class="ff-range-bar" style="left:0%;width:${pos(result.perShareHkd).toFixed(2)}%;background:var(--accent)"></span>
          <span class="ff-point-marker" style="left:${pos(result.perShareHkd).toFixed(2)}%"></span>
          ${buildRefLine(true)}
        </div>
      </div>
      <div class="ff-row">
        <div class="ff-row-head">
          <span>${esc(t("ffPevBar"))} <small>(${number(pevLow, 2)}x–${number(pevHigh, 2)}x ${esc(fy)} EV)</small></span>
          <strong>${esc(formatSharePrice(pevPriceLow, 2))} – ${esc(number(pevPriceHigh, 2))}</strong>
        </div>
        <div class="ff-track">
          <span class="ff-range-bar" style="left:${pos(pevPriceLow).toFixed(2)}%;width:${Math.max(1, pos(pevPriceHigh) - pos(pevPriceLow)).toFixed(2)}%"></span>
          ${buildRefLine(false)}
        </div>
      </div>
      <div class="ff-row">
        <div class="ff-row-head">
          <span>${esc(t("ffPopatBar"))} <small>(${number(popatLow, 1)}x–${number(popatHigh, 1)}x ${esc(fy)} OPAT)</small></span>
          <strong>${esc(formatSharePrice(popatPriceLow, 2))} – ${esc(number(popatPriceHigh, 2))}</strong>
        </div>
        <div class="ff-track">
          <span class="ff-range-bar" style="left:${pos(popatPriceLow).toFixed(2)}%;width:${Math.max(1, pos(popatPriceHigh) - pos(popatPriceLow)).toFixed(2)}%"></span>
          ${buildRefLine(false)}
        </div>
      </div>
      ${axisTicksHtml}
      <div class="ff-meta-footer">
        <span>${esc(peersList)}</span>
        <span>${esc(refImpliedText)}</span>
      </div>
    `;
    return;
  }

  if (bankMode) {
    const bookVal = input.baseBookValue;
    const impliedPe = finite(netProfit) && netProfit > 0 ? result.equityValue / netProfit : null;
    const impliedPb = result.impliedPb;
    $("#implied-pe").textContent = finite(impliedPb) ? `${number(impliedPb, 2)}x` : "—";
    $("#implied-ev-ebitda").textContent = finite(impliedPe) ? `${number(impliedPe, 1)}x` : "—";

    if (!comp || !Array.isArray(comp.targetPBRange) || !Array.isArray(comp.targetPERange) || !finite(bookVal) || !finite(netProfit)) {
      panel.hidden = true;
      return;
    }
    panel.hidden = false;

    const [pbLow, pbHigh] = comp.targetPBRange;
    const [peLow, peHigh] = comp.targetPERange;
    const pbPriceLow = ((pbLow * bookVal) / shares) * fx;
    const pbPriceHigh = ((pbHigh * bookVal) / shares) * fx;
    const pePriceLow = ((peLow * netProfit) / shares) * fx;
    const pePriceHigh = ((peHigh * netProfit) / shares) * fx;

    const maxCandidate = Math.max(result.perShareHkd, pbPriceHigh, pePriceHigh, finite(refPrice) ? refPrice : 0, 1);
    const scaleMax = maxCandidate * 1.15;
    const pos = (val) => Math.max(0, Math.min(100, (val / scaleMax) * 100));
    const buildRefLine = (withBadge = false) => {
      if (!finite(refPrice) || refPrice <= 0) return "";
      const leftPct = pos(refPrice);
      const alignCls = leftPct < 16 ? " is-left" : (leftPct > 84 ? " is-right" : "");
      const badge = withBadge
        ? `<span class="ff-ref-badge${alignCls}">${esc(tr("现价", "Ref"))} ${esc(formatSharePrice(refPrice, 2, true))}</span>`
        : "";
      return `<span class="ff-ref-line" style="left:${leftPct.toFixed(2)}%" title="${esc(t("refPriceLabel"))}: ${esc(formatSharePrice(refPrice, 2))}">${badge}</span>`;
    };
    const axisTicksHtml = `
      <div class="ff-axis-ticks" aria-hidden="true">
        <span>${esc(formatSharePrice(0, 0, true))}</span>
        <span>${esc(formatSharePrice(scaleMax / 2, 0, true))}</span>
        <span>${esc(formatSharePrice(scaleMax, 0, true))}</span>
      </div>`;

    const tceLatest = state.data.historicalFinancials.balanceSheet?.tangibleCommonEquity?.[i];
    const isTangible = finite(tceLatest) && Math.abs(bookVal - tceLatest) < 1;
    const pbLabel = isTangible ? "P/TBV" : "P/B";
    const bvLabel = isTangible ? "TCE" : "BV";

    let refImpliedText = "";
    if (finite(refPrice) && refPrice > 0) {
      const mktEquityReporting = (refPrice / fx) * shares;
      const mktPb = mktEquityReporting / bookVal;
      const mktPe = mktEquityReporting / netProfit;
      refImpliedText = `${t("refPriceLabel")}: ${formatSharePrice(refPrice, 2)} (${fy} ${pbLabel} ${number(mktPb, 2)}x · P/E ${number(mktPe, 1)}x)`;
    }
    const peersList = Array.isArray(comp.peers) && comp.peers.length ? `${t("ffPeersLabel")}: ${comp.peers.join(" · ")}` : "";

    container.innerHTML = `
      <div class="ff-row ff-row--first">
        <div class="ff-row-head">
          <span>${esc(t("ffRiBar"))}</span>
          <strong>${esc(formatSharePrice(result.perShareHkd, 2))} <small>(${esc(fy)} ${esc(pbLabel)} ${number(impliedPb, 2)}x · P/E ${number(impliedPe, 1)}x)</small></strong>
        </div>
        <div class="ff-track">
          <span class="ff-range-bar" style="left:0%;width:${pos(result.perShareHkd).toFixed(2)}%;background:var(--accent)"></span>
          <span class="ff-point-marker" style="left:${pos(result.perShareHkd).toFixed(2)}%"></span>
          ${buildRefLine(true)}
        </div>
      </div>
      <div class="ff-row">
        <div class="ff-row-head">
          <span>${esc(t("ffPbBar"))} <small>(${number(pbLow, 2)}x–${number(pbHigh, 2)}x ${esc(fy)} ${esc(bvLabel)})</small></span>
          <strong>${esc(formatSharePrice(pbPriceLow, 2))} – ${esc(number(pbPriceHigh, 2))}</strong>
        </div>
        <div class="ff-track">
          <span class="ff-range-bar" style="left:${pos(pbPriceLow).toFixed(2)}%;width:${Math.max(1, pos(pbPriceHigh) - pos(pbPriceLow)).toFixed(2)}%"></span>
          ${buildRefLine(false)}
        </div>
      </div>
      <div class="ff-row">
        <div class="ff-row-head">
          <span>${esc(t("ffPeBar"))} <small>(${number(peLow, 1)}x–${number(peHigh, 1)}x ${esc(fy)} ${esc(std)} NP)</small></span>
          <strong>${esc(formatSharePrice(pePriceLow, 2))} – ${esc(number(pePriceHigh, 2))}</strong>
        </div>
        <div class="ff-track">
          <span class="ff-range-bar" style="left:${pos(pePriceLow).toFixed(2)}%;width:${Math.max(1, pos(pePriceHigh) - pos(pePriceLow)).toFixed(2)}%"></span>
          ${buildRefLine(false)}
        </div>
      </div>
      ${axisTicksHtml}
      <div class="ff-meta-footer">
        <span>${esc(peersList)}</span>
        <span>${esc(refImpliedText)}</span>
      </div>
    `;
    return;
  }

  const ebitda = computeLatestEbitda();
  const netCash = input.netCashRmbMillion;
  const dcfPe = finite(netProfit) && netProfit > 0 ? result.equityValue / netProfit : null;
  const dcfEvEbitda = finite(ebitda) && ebitda > 0 ? result.enterpriseValue / ebitda : null;
  $("#implied-pe").textContent = finite(dcfPe) ? `${number(dcfPe, 1)}x` : "—";
  $("#implied-ev-ebitda").textContent = finite(dcfEvEbitda) ? `${number(dcfEvEbitda, 1)}x` : "—";

  if (!comp || !Array.isArray(comp.targetPERange) || !Array.isArray(comp.targetEvEbitdaRange) || !finite(netProfit) || !finite(ebitda)) {
    panel.hidden = true;
    return;
  }
  panel.hidden = false;

  const [peLow, peHigh] = comp.targetPERange;
  const [evLow, evHigh] = comp.targetEvEbitdaRange;
  const pePriceLow = ((peLow * netProfit) / shares) * fx;
  const pePriceHigh = ((peHigh * netProfit) / shares) * fx;
  const evPriceLow = ((evLow * ebitda + netCash) / shares) * fx;
  const evPriceHigh = ((evHigh * ebitda + netCash) / shares) * fx;
  const sotpMemo = state.data.dcfAssumptionsBase?.sotpInvestmentMemo;
  const hasSotp = Boolean(sotpMemo && finite(sotpMemo.investmentAddonPerShareHkd) && sotpMemo.investmentAddonPerShareHkd > 0);
  const sotpPerShare = hasSotp ? result.perShareHkd + sotpMemo.investmentAddonPerShareHkd : 0;
  const mtrSotp = state.data.dcfAssumptionsBase?.sotpRailPlusPropertyMemo;
  const hasMtrSotp = Boolean(mtrSotp && finite(mtrSotp.sotpImpliedPerShareHkd) && finite(mtrSotp.ordinaryBookValuePerShareHkd));
  const mtrSotpPerShare = hasMtrSotp ? Math.max(0, mtrSotp.sotpImpliedPerShareHkd) : 0;
  const mtrBvps = hasMtrSotp ? Math.max(0, mtrSotp.ordinaryBookValuePerShareHkd) : 0;

  const maxCandidate = Math.max(result.perShareHkd, sotpPerShare, mtrSotpPerShare, mtrBvps, pePriceHigh, evPriceHigh, finite(refPrice) ? refPrice : 0, 10);
  const scaleMax = maxCandidate * 1.15;
  const pos = (val) => Math.max(0, Math.min(100, (val / scaleMax) * 100));
  const buildRefLine = (withBadge = false) => {
    if (!finite(refPrice) || refPrice <= 0) return "";
    const leftPct = pos(refPrice);
    const alignCls = leftPct < 16 ? " is-left" : (leftPct > 84 ? " is-right" : "");
    const badge = withBadge
      ? `<span class="ff-ref-badge${alignCls}">${esc(tr("现价", "Ref"))} ${esc(formatSharePrice(refPrice, 2, true))}</span>`
      : "";
    return `<span class="ff-ref-line" style="left:${leftPct.toFixed(2)}%" title="${esc(t("refPriceLabel"))}: ${esc(formatSharePrice(refPrice, 2))}">${badge}</span>`;
  };
  const axisTicksHtml = `
    <div class="ff-axis-ticks" aria-hidden="true">
      <span>${esc(formatSharePrice(0, 0, true))}</span>
      <span>${esc(formatSharePrice(scaleMax / 2, 0, true))}</span>
      <span>${esc(formatSharePrice(scaleMax, 0, true))}</span>
    </div>`;

  let refImpliedText = "";
  if (finite(refPrice) && refPrice > 0) {
    const mktEquityReporting = (refPrice / fx) * shares;
    const mktEvReporting = mktEquityReporting - netCash;
    const mktPe = mktEquityReporting / netProfit;
    const mktEvEbitda = mktEvReporting / ebitda;
    refImpliedText = `${t("refPriceLabel")}: ${formatSharePrice(refPrice, 2)} (${fy} P/E ${number(mktPe, 1)}x · EV/EBITDA ${number(mktEvEbitda, 1)}x)`;
  }

  const peersList = Array.isArray(comp.peers) && comp.peers.length ? `${t("ffPeersLabel")}: ${comp.peers.join(" · ")}` : "";
  const sotpDiscount = finite(sotpMemo?.conglomerateDiscountPct) ? number(sotpMemo.conglomerateDiscountPct, 0) : "30";
  const sotpRowHtml = hasSotp ? `
    <div class="ff-row">
      <div class="ff-row-head">
        <span>${esc(t("ffSotpBar"))} <small>(+${esc(formatSharePrice(sotpMemo.investmentAddonPerShareHkd, 2, true))} @ ${sotpDiscount}% ${tr("控股折价", "disc.")})</small></span>
        <strong>${esc(formatSharePrice(sotpPerShare, 2))}</strong>
      </div>
      <div class="ff-track">
        <span class="ff-range-bar" style="left:0%;width:${pos(sotpPerShare).toFixed(2)}%;background:rgba(140,43,38,0.68)"></span>
        <span class="ff-point-marker" style="left:${pos(sotpPerShare).toFixed(2)}%"></span>
        ${buildRefLine(false)}
      </div>
    </div>` : (hasMtrSotp ? `
    <div class="ff-row">
      <div class="ff-row-head">
        <span>${esc(t("ffMtrSotpBar"))}</span>
        <strong>${esc(formatSharePrice(mtrSotpPerShare, 2))}</strong>
      </div>
      <div class="ff-track">
        <span class="ff-range-bar" style="left:0%;width:${pos(mtrSotpPerShare).toFixed(2)}%;background:rgba(140,43,38,0.68)"></span>
        <span class="ff-point-marker" style="left:${pos(mtrSotpPerShare).toFixed(2)}%"></span>
        ${buildRefLine(false)}
      </div>
    </div>
    <div class="ff-row">
      <div class="ff-row-head">
        <span>${esc(t("ffBvpsBar"))}</span>
        <strong>${esc(formatSharePrice(mtrBvps, 2))}</strong>
      </div>
      <div class="ff-track">
        <span class="ff-range-bar" style="left:0%;width:${pos(mtrBvps).toFixed(2)}%;background:rgba(75,93,115,0.65)"></span>
        <span class="ff-point-marker" style="left:${pos(mtrBvps).toFixed(2)}%"></span>
        ${buildRefLine(false)}
      </div>
    </div>` : "");

  container.innerHTML = `
    <div class="ff-row ff-row--first">
      <div class="ff-row-head">
        <span>${esc(t("ffDcfBar"))}</span>
        <strong>${esc(formatSharePrice(result.perShareHkd, 2))} <small>(${esc(fy)} P/E ${number(dcfPe, 1)}x · EV/EBITDA ${number(dcfEvEbitda, 1)}x)</small></strong>
      </div>
      <div class="ff-track">
        <span class="ff-range-bar" style="left:0%;width:${pos(result.perShareHkd).toFixed(2)}%;background:var(--accent)"></span>
        <span class="ff-point-marker" style="left:${pos(result.perShareHkd).toFixed(2)}%"></span>
        ${buildRefLine(true)}
      </div>
    </div>
    ${sotpRowHtml}
    <div class="ff-row">
      <div class="ff-row-head">
        <span>${esc(t("ffPeBar"))} <small>(${number(peLow, 0)}x–${number(peHigh, 0)}x ${esc(fy)} ${esc(std)} NP)</small></span>
        <strong>${esc(formatSharePrice(pePriceLow, 2))} – ${esc(number(pePriceHigh, 2))}</strong>
      </div>
      <div class="ff-track">
        <span class="ff-range-bar" style="left:${pos(pePriceLow).toFixed(2)}%;width:${Math.max(1, pos(pePriceHigh) - pos(pePriceLow)).toFixed(2)}%"></span>
        ${buildRefLine(false)}
      </div>
    </div>
    <div class="ff-row">
      <div class="ff-row-head">
        <span>${esc(t("ffEvEbitdaBar"))} <small>(${number(evLow, 0)}x–${number(evHigh, 0)}x ${esc(fy)} EBITDA + Net Cash)</small></span>
        <strong>${esc(formatSharePrice(evPriceLow, 2))} – ${esc(number(evPriceHigh, 2))}</strong>
      </div>
      <div class="ff-track">
        <span class="ff-range-bar" style="left:${pos(evPriceLow).toFixed(2)}%;width:${Math.max(1, pos(evPriceHigh) - pos(evPriceLow)).toFixed(2)}%"></span>
        ${buildRefLine(false)}
      </div>
    </div>
    ${axisTicksHtml}
    <div class="ff-meta-footer">
      <span>${esc(peersList)}</span>
      <span>${esc(refImpliedText)}</span>
    </div>
  `;
}

function updateValuationStaticLabels() {
  const bankMode = isBankModel();
  const insuranceMode = isInsuranceModel();
  const fy = state.data.meta.fiscalYears[latestIndex()];
  const curWord = tradingCurrencyWord();
  const hasLeaseAdj = Array.isArray(state.data.historicalFinancials?.cashFlow?.leaseAdjustedOCF);

  $("#valuation-heading").textContent = insuranceMode
    ? t("valuationTitleInsurance")
    : bankMode
      ? t("valuationTitleBank")
      : t("valuationTitle");
  $("#fair-value-unit").textContent = tr(
    `${curWord} / 股 · 动态情景测算（非投资建议）`,
    `${curWord} / SHARE · SCENARIO OUTPUT (NOT INVESTMENT ADVICE)`
  );
  $("#sensitivity-heading-title").textContent = insuranceMode
    ? t("sensitivityTitleInsurance")
    : bankMode
      ? t("sensitivityTitleBank")
      : t("sensitivityTitle");
  $("#sensitivity-unit-label").textContent = tr(
    `每股价值（${curWord} / 股）`,
    `Implied Value (${curWord} / Share)`
  );
  $("#projection-heading-title").textContent = insuranceMode
    ? t("projectionTitleInsurance")
    : bankMode
      ? t("projectionTitleBank")
      : t("projectionTitle");
  $("#projection-heading-note").textContent = insuranceMode
    ? t("projectionNoteInsurance")
    : bankMode
      ? t("projectionNoteBank")
      : (hasLeaseAdj ? t("projectionNote") : t("projectionNoteGeneric"));

  if (insuranceMode) {
    $("#ev-card-label").textContent = t("openingEmbeddedValue");
    $("#eq-card-label").textContent = t("appraisalEquityValue");
    $("#tv-card-label").textContent = t("pvNewBusinessLabel");
    $("#implied-pe-label").textContent = tr(`隐含 ${fy} 内含价值倍数 (P/EV)`, `Implied ${fy} P/EV`);
    $("#implied-second-label").textContent = t("impliedNbvMultipleLabel");
  } else if (bankMode) {
    const tceLatest = state.data.historicalFinancials.balanceSheet?.tangibleCommonEquity?.[latestIndex()];
    const isTangible = finite(tceLatest) && finite(state.assumptions?.baseBookValue) && Math.abs(state.assumptions.baseBookValue - tceLatest) < 1;
    const pbMetric = isTangible ? "P/TBV" : "P/B";
    $("#ev-card-label").textContent = isTangible
      ? tr("期初有形普通股权益 (TCE₀)", "Opening Tangible Equity (TCE₀)")
      : t("openingBookValue");
    $("#eq-card-label").textContent = t("equityValue");
    $("#tv-card-label").textContent = t("pvExcessReturns");
    $("#implied-pe-label").textContent = tr(`隐含 ${fy} 市净率 (${pbMetric})`, `Implied ${fy} ${pbMetric}`);
    $("#implied-second-label").textContent = tr(`隐含 ${fy} 市盈率 (P/E)`, `Implied ${fy} P/E`);
  } else {
    $("#ev-card-label").textContent = t("enterpriseValue");
    $("#eq-card-label").textContent = t("equityValue");
    $("#tv-card-label").textContent = t("terminalWeight");
    $("#implied-pe-label").textContent = tr(`隐含 ${fy} 市盈率 (P/E)`, `Implied ${fy} P/E`);
    $("#implied-second-label").textContent = t("impliedEvEbitda");
  }
}

function renderValuation(syncControls = false) {
  if (syncControls) syncDcfControls();
  updateValuationStaticLabels();
  const bankMode = isBankModel();
  const insuranceMode = isInsuranceModel();
  const unitShort = reportingUnitShort();

  try {
    const input = dcfInput();
    const result = runDCF(input);
    state.dcfResult = result;
    $("#dcf-error").hidden = true;
    $("#fair-value").textContent = formatSharePrice(result.perShareHkd, 2);

    if (insuranceMode) {
      $("#enterprise-value").textContent = `${number(result.adjustedEmbeddedValue, 0)} ${unitShort}`;
      $("#equity-value").textContent = `${number(result.equityValue, 0)} ${unitShort}`;
      $("#terminal-weight").textContent = `${number(result.pvNewBusiness, 0)} ${unitShort}`;
    } else if (bankMode) {
      $("#enterprise-value").textContent = `${number(result.baseBookValue, 0)} ${unitShort}`;
      $("#equity-value").textContent = `${number(result.equityValue, 0)} ${unitShort}`;
      $("#terminal-weight").textContent = `${signedNumber(result.totalExcessPv, 0)} ${unitShort}`;
    } else {
      $("#enterprise-value").textContent = `${number(result.enterpriseValue, 0)} ${unitShort}`;
      $("#equity-value").textContent = `${number(result.equityValue, 0)} ${unitShort}`;
      $("#terminal-weight").textContent = percent(result.terminalValuePct);
    }

    $("#download-assumptions").disabled = false;
    renderMultiplesFootballField(input, result);

    const discountBase = insuranceMode
      ? state.assumptions.riskDiscountRatePct
      : bankMode
        ? state.assumptions.costOfEquityPct
        : state.assumptions.waccBasePct;
    const colBase = insuranceMode ? state.assumptions.vonbGrowth5YrPct : state.assumptions.terminalGrowthPct;
    const discountValues = [-2, -1, 0, 1, 2].map((delta) => Number((discountBase + delta).toFixed(1)));
    const colValues = insuranceMode
      ? [-4, -2, 0, 2, 4].map((delta) => Number((colBase + delta).toFixed(1)))
      : [-1, -.5, 0, .5, 1].map((delta) => Math.max(0, Number((colBase + delta).toFixed(1))));
    const uniqueCols = [...new Set(colValues)];
    const matrix = buildSensitivityMatrix(input, discountValues, uniqueCols);
    const discountHeader = (bankMode || insuranceMode) ? "Ke" : t("wacc");
    const colHeader = insuranceMode ? t("vonb5YrCol") : t("terminalG");
    $("#sensitivity-head").innerHTML = `<tr><th>${esc(discountHeader)} ↓ / ${esc(colHeader)} →</th>${uniqueCols.map((value) => `<th>${percent(value)}</th>`).join("")}</tr>`;
    $("#sensitivity-body").innerHTML = matrix.map((row, rowIndex) => `<tr><th>${percent(discountValues[rowIndex])}</th>${row.map((cell) => {
      const base = Math.abs(cell.waccPct - discountBase) < .01 && Math.abs(cell.terminalGrowthPct - colBase) < .01;
      return `<td class="${base ? "is-base" : ""}" title="${cell.error ? esc(cell.error) : ""}">${cell.status === "ok" ? number(cell.perShareHkd, 2) : "—"}</td>`;
    }).join("")}</tr>`).join("");
    $("#projection-chart").innerHTML = projectionChart(
      result.yearlyProjection,
      (value) => number(value, 0),
      insuranceMode ? t("projectionTitleInsurance") : bankMode ? t("projectionTitleBank") : t("projectionTitle"),
      unitShort
    );
  } catch (error) {
    state.dcfResult = null;
    $("#dcf-error").hidden = false;
    $("#dcf-error").textContent = `${insuranceMode ? t("invalidAv") : bankMode ? t("invalidRi") : t("invalidDcf")} (${error.message})`;
    $("#fair-value").textContent = "—";
    $("#enterprise-value").textContent = "—";
    $("#equity-value").textContent = "—";
    $("#terminal-weight").textContent = "—";
    $("#implied-pe").textContent = "—";
    $("#implied-ev-ebitda").textContent = "—";
    $("#ref-delta-badge").hidden = true;
    $("#multiples-panel").hidden = true;
    $("#download-assumptions").disabled = true;
    $("#sensitivity-head").innerHTML = "";
    $("#sensitivity-body").innerHTML = "";
    $("#projection-chart").innerHTML = "";
  }
}

function renderCredibility() {
  const promises = state.data.managementCredibility?.promises || [];
  const result = calculateCredibility(promises.map((promise) => ({ ...promise, ratio: finite(promise.achievementRatioPct) ? promise.achievementRatioPct / 100 : null })));
  $("#credibility-score").textContent = number(result.overallScorePct, 1);
  $("#credibility-verdict").textContent = localize(state.data.managementCredibility?.verdict);
  const statusLabel = (status) => {
    const raw = String(status || "unknown");
    return t(`status${raw.charAt(0).toUpperCase()}${raw.slice(1)}`);
  };
  const isFull = state.readingMode === "full";
  $("#promise-list").innerHTML = promises.map((promise) => `<article class="promise-item"><div class="promise-meta"><span>${esc(localize(promise.dateOrReportMade))}</span><span>${esc(localize(promise.executive))}</span><span class="promise-status ${esc(promise.status)}">${esc(statusLabel(promise.status))}</span></div><h3>${esc(localize(promise.promiseStatement))}</h3><div class="promise-result"><div><span>${esc(t("target"))} · ${esc(localize(promise.targetPeriod))}</span><p>${esc(localize(promise.targetMetric))}</p></div><div><span>${esc(t("actual"))}${finite(promise.achievementRatioPct) ? ` · ${esc(t("achievement"))} ${percent(promise.achievementRatioPct)}` : ""}</span><p>${esc(localize(promise.actualResult))}</p></div></div><details class="promise-sources"${isFull ? " open" : ""}><summary>${esc(t("promiseSources"))}</summary><p>${esc(localize(promise.sourcePromise))}</p><p>${esc(localize(promise.sourceActual))}</p></details></article>`).join("") || `<p class="empty-state">${esc(t("noData"))}</p>`;
}

function renderSources() {
  const ticker = state.data.meta.ticker;
  const trail = state.data.meta.auditTrail || state.activeCompanyMeta?.auditTrail || defaultAuditTrails[ticker] || {
    jsonPath: `../data/companies/${ticker}.json`
  };
  const reportLink = $("#audit-report-link");
  const jsonLink = $("#audit-json-link");
  const validatorLink = $("#audit-validator-link");
  const reportHref = safeAuditPath(trail.reportPath);
  const jsonHref = safeAuditPath(trail.jsonPath);
  const validatorHref = safeAuditPath(trail.validatorPath);
  if (reportLink) {
    reportLink.hidden = !reportHref;
    if (reportHref) reportLink.href = reportHref;
    else reportLink.removeAttribute("href");
  }
  if (jsonLink) {
    jsonLink.hidden = !jsonHref;
    if (jsonHref) jsonLink.href = jsonHref;
    else jsonLink.removeAttribute("href");
  }
  if (validatorLink) {
    validatorLink.hidden = !validatorHref;
    if (validatorHref) validatorLink.href = validatorHref;
    else validatorLink.removeAttribute("href");
  }

  const citations = { ...(state.data.historicalFinancials.citations || {}), ...(state.data.citations || {}) };
  const citationHtml = Object.entries(citations).map(([key, value]) => `<details><summary>${esc(label(key) || key)}</summary><p>${esc(localize(value))}</p></details>`).join("");
  const official = (state.data.evidenceSources || []).map((source) => {
    const safeUrl = safeHttpUrl(source?.url);
    const linkHtml = safeUrl
      ? `<p><a href="${esc(safeUrl)}" target="_blank" rel="noopener noreferrer">${esc(safeUrl)}</a></p>`
      : `<p>${esc(source?.url || "")}</p>`;
    return `<details><summary>${esc(localize(source.title))}</summary><p>${esc(localize(source.scope))}</p>${linkHtml}</details>`;
  }).join("");
  const introText = state.data.meta.sourcesIntro ? localize(state.data.meta.sourcesIntro) : t("sourcesIntro");
  $("#source-register").innerHTML = `<p class="citation-line">${esc(introText)}</p>${official}${citationHtml}`;
}

function renderAll() {
  if (!state.data) return;
  renderOverview();
  renderBehavior();
  renderFinancials();
  renderForensics();
  renderValuation(true);
  renderCredibility();
  renderSources();
}

async function loadCompany(ticker, useQueryPrice = false) {
  $("#loading-state").hidden = false;
  $("#error-state").hidden = true;
  $("#workbench-content").hidden = true;
  try {
    const company = state.companies.find((item) => item.ticker === ticker) || state.companies[0];
    if (!company) throw new Error("No live company in index");
    state.activeCompanyMeta = company;
    syncCompanySelectValues(company.ticker);
    const response = await fetch(company.dataPath, { cache: "no-cache" });
    if (!response.ok) throw new Error(`${response.status} ${response.statusText}`);
    state.data = await response.json();
    state.assumptions = clone(state.data.dcfAssumptionsBase);
    state.statement = "incomeStatement";
    state.forensicFilter = "all";
    renderAll();
    $("#loading-state").hidden = true;
    $("#workbench-content").hidden = false;
    requestAnimationFrame(updateActiveNav);
    fetch("../data/market-pulse.json", { cache: "no-cache" }).then((res) => res.ok ? res.json() : null).then((pulse) => {
      const price = pulse?.equities?.[company.ticker]?.price;
      if (finite(price) && price > 0 && state.data?.meta.ticker === company.ticker) {
        state.data.meta.latestMarketSnapshot.referenceSharePriceHkd = price;
        renderValuation(false);
      }
    }).catch(() => {});
  } catch (error) {
    $("#loading-state").hidden = true;
    $("#error-state").hidden = false;
    $("#error-state").textContent = `${t("loadError")} (${error.message})`;
  }
}

function closeMenu() {
  document.body.classList.remove("nav-open");
  $("#menu-toggle").setAttribute("aria-expanded", "false");
}

function applyReadingModeUI() {
  document.body.dataset.readingMode = state.readingMode;
  $$("[data-reading-mode]").forEach((btn) => {
    const active = btn.dataset.readingMode === state.readingMode;
    btn.classList.toggle("is-active", active);
    btn.setAttribute("aria-pressed", String(active));
  });
}

function setReadingMode(mode) {
  if (mode !== "brief" && mode !== "full") return;
  state.readingMode = mode;
  try { localStorage.setItem("cool01-reading-mode", mode); } catch (_) {}
  applyReadingModeUI();
  const openAll = mode === "full";
  $$(".mck-drawer, .behavior-details, .forensic-details, .promise-sources").forEach((el) => {
    el.open = openAll;
  });
}

async function init() {
  initI18n();
  applyReadingModeUI();
  try {
    const response = await fetch("../data/companies.json", { cache: "no-cache" });
    if (!response.ok) throw new Error(`${response.status} ${response.statusText}`);
    const index = await response.json();
    state.allCompanies = index.companies || [];
    state.companies = state.allCompanies.filter((company) => company.status === "live");
    renderCompanyOptions();
    const requestedTicker = new URLSearchParams(location.search).get("ticker");
    const initialTicker = state.companies.some((company) => company.ticker === requestedTicker) ? requestedTicker : index.defaultTicker;
    syncCompanySelectValues(initialTicker);
    await loadCompany(initialTicker, true);
  } catch (error) {
    $("#loading-state").hidden = true;
    $("#error-state").hidden = false;
    $("#error-state").textContent = `${t("loadError")} (${error.message})`;
  }
}

document.addEventListener("click", (event) => {
  const btn = event.target.closest("[data-reading-mode]");
  if (btn) setReadingMode(btn.dataset.readingMode);
});

function handleCompanySelection(nextTicker) {
  if (!nextTicker) return;
  syncCompanySelectValues(nextTicker);
  closeMenu();
  const nextUrl = new URL(location.href);
  nextUrl.searchParams.set("ticker", nextTicker);
  history.replaceState(null, "", nextUrl);
  loadCompany(nextTicker);
}

["#company-select", "#mobile-company-select", "#drawer-company-select"].forEach((sel) => {
  $(sel)?.addEventListener("change", (event) => handleCompanySelection(event.target.value));
});
$("#chart-metric").addEventListener("change", (event) => { state.chartMetric = event.target.value; renderMainChart(); });
$("#financial-tabs").addEventListener("click", (event) => {
  const button = event.target.closest("[data-statement]");
  if (!button) return;
  state.statement = button.dataset.statement;
  renderFinancials();
});
$("#forensic-summary").addEventListener("click", (event) => {
  const button = event.target.closest("[data-filter]");
  if (!button) return;
  state.forensicFilter = button.dataset.filter;
  renderForensics();
});
$("#dcf-controls").addEventListener("input", (event) => {
  const input = event.target.closest("[data-dcf-key]");
  if (!input || !finite(input.valueAsNumber)) return;
  const key = input.dataset.dcfKey;
  state.assumptions[key] = input.valueAsNumber;
  renderValuation(false);
  if (input.type === "range") {
    input.closest(".control-group").querySelector("output").textContent = percent(input.valueAsNumber, (key === "payoutRatioPct" || key === "evMultiplierPct") ? 0 : 1);
  }
});
$("#reset-dcf").addEventListener("click", () => { state.assumptions = clone(state.data.dcfAssumptionsBase); renderValuation(true); });
$("#download-assumptions").addEventListener("click", () => {
  if (!state.dcfResult) return;
  const payload = { ticker: state.data.meta.ticker, generatedAt: new Date().toISOString(), assumptions: state.assumptions, result: state.dcfResult, disclaimer: t("disclaimer") };
  const url = URL.createObjectURL(new Blob([JSON.stringify(payload, null, 2)], { type: "application/json" }));
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = `${state.data.meta.ticker.replace(".", "-")}-valuation-scenario.json`;
  anchor.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
});
$("#menu-toggle").addEventListener("click", () => {
  const open = document.body.classList.toggle("nav-open");
  $("#menu-toggle").setAttribute("aria-expanded", String(open));
});
let navScrollTicking = false;

function setActiveNav(id) {
  if (!id) return;
  $$(".research-nav nav a").forEach((anchor) => {
    anchor.classList.toggle("is-active", anchor.getAttribute("href") === `#${id}`);
  });
}

function updateActiveNav() {
  navScrollTicking = false;
  const sections = $$(".research-section");
  if (!sections.length || $("#workbench-content")?.hidden) return;
  if (window.scrollY <= 40) {
    setActiveNav(sections[0].id);
    return;
  }
  const atBottom = window.innerHeight + window.scrollY >= document.documentElement.scrollHeight - 24;
  if (atBottom) {
    setActiveNav(sections[sections.length - 1].id);
    return;
  }
  const headerHeight = parseFloat(getComputedStyle(document.documentElement).getPropertyValue("--header-height")) || 78;
  const anchorY = headerHeight + 90;
  let current = sections[0].id;
  for (const section of sections) {
    if (section.getBoundingClientRect().top <= anchorY) {
      current = section.id;
    } else {
      break;
    }
  }
  setActiveNav(current);
}

function scheduleActiveNav() {
  if (!navScrollTicking) {
    navScrollTicking = true;
    requestAnimationFrame(updateActiveNav);
  }
}

$("#nav-backdrop").addEventListener("click", closeMenu);
$$(".research-nav a").forEach((anchor) => anchor.addEventListener("click", () => {
  const targetId = anchor.getAttribute("href")?.replace(/^#/, "");
  if (targetId) setActiveNav(targetId);
  closeMenu();
}));
document.addEventListener("keydown", (event) => { if (event.key === "Escape") closeMenu(); });
document.addEventListener("cool01:language", () => {
  renderCompanyOptions();
  if (state.data) renderAll();
});
window.addEventListener("scroll", scheduleActiveNav, { passive: true });
window.addEventListener("resize", scheduleActiveNav, { passive: true });

init();
