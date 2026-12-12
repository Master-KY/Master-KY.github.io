import { initI18n, currentLanguage, localize, t } from "./i18n.js";
import { lineChart, projectionChart } from "./charts.js";
import { runDCF, buildSensitivityMatrix } from "../engines/dcf.js";
import { evaluateForensics } from "../engines/forensics.js";
import { calculateCredibility } from "../engines/credibility.js";

const $ = (selector) => document.querySelector(selector);
const $$ = (selector) => [...document.querySelectorAll(selector)];
const esc = (value) => String(value ?? "").replace(/[&<>"']/g, (char) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[char]));
const clone = (value) => JSON.parse(JSON.stringify(value));
const last = (array) => Array.isArray(array) ? array.at(-1) : null;
const finite = (value) => typeof value === "number" && Number.isFinite(value);
const number = (value, digits = 1) => finite(value) ? value.toLocaleString(currentLanguage() === "zh" ? "zh-CN" : "en-US", { minimumFractionDigits: digits, maximumFractionDigits: digits }) : "—";
const signedPercent = (value, digits = 1) => finite(value) ? `${value >= 0 ? "+" : ""}${number(value, digits)}%` : "—";
const percent = (value, digits = 1) => finite(value) ? `${number(value, digits)}%` : "—";
const latestIndex = () => state.data.meta.fiscalYears.length - 1;

const fieldLabels = {
  revenueTotal: ["总收入", "Total revenue"], revenueMainland: ["中国内地收入", "Mainland China revenue"], revenueOverseasAndHKMT: ["港澳台及海外收入", "HK, Macao, Taiwan & overseas revenue"],
  costOfSales: ["销售成本", "Cost of sales"], grossProfit: ["毛利", "Gross profit"], grossMarginPct: ["整体毛利率", "Gross margin"], grossMarginMainlandPct: ["内地毛利率", "Mainland gross margin"], grossMarginOverseasPct: ["港澳台及海外毛利率", "HKMT & overseas gross margin"],
  sellingAndDistributionExp: ["销售及分销开支", "Selling & distribution expenses"], adminExp: ["行政开支", "Administrative expenses"], operatingProfitEBIT: ["经营利润 / EBIT", "Operating profit / EBIT"], operatingMarginPct: ["经营利润率", "Operating margin"],
  netProfitIFRS: ["IFRS 净利润", "IFRS net profit"], netProfitNonIFRS: ["Non-IFRS 经调整净利润", "Non-IFRS adjusted net profit"], shareBasedCompensation: ["股份支付薪酬", "Share-based compensation"],
  depreciationPPE: ["物业厂房设备折旧", "Depreciation of PP&E"], depreciationROUAssets_IFRS16: ["使用权资产折旧（IFRS 16）", "ROU depreciation (IFRS 16)"], amortizationIntangibles: ["无形资产摊销", "Intangible amortization"],
  cashAndEquivalents: ["现金及现金等价物", "Cash & cash equivalents"], termDepositsAndShortTermInvestments: ["定期存款及短期投资", "Term deposits & short-term investments"], tradeReceivables: ["贸易应收款项", "Trade receivables"],
  inventoryGross: ["存货原值", "Gross inventory"], inventoryProvision: ["存货跌价准备", "Inventory provision"], inventoryNet: ["存货净值", "Net inventory"], rightOfUseAssets_IFRS16: ["使用权资产", "Right-of-use assets"], intangibleAssets: ["无形资产", "Intangible assets"],
  tradePayables: ["贸易应付款项", "Trade payables"], contractLiabilities: ["合同负债", "Contract liabilities"], bankBorrowingsTotal: ["银行借款总额", "Total bank borrowings"], leaseLiabilitiesTotal_IFRS16: ["租赁负债总额", "Total lease liabilities"], totalEquity: ["总权益", "Total equity"],
  operatingCashFlow_IFRS: ["经营现金流（IFRS）", "Operating cash flow (IFRS)"], capexPPE: ["物业厂房设备资本开支", "PP&E capital expenditure"], capexIntangibles: ["无形资产资本开支", "Intangible capital expenditure"],
  leasePrincipalAndInterestPaid_IFRS16: ["租赁本金及利息付款", "Lease principal & interest paid"], leaseAdjustedOCF: ["租赁还原后经营现金流", "Lease-adjusted OCF"], freeCashFlow_LeaseAdjusted: ["租赁还原后自由现金流", "Lease-adjusted free cash flow"], dividendsPaid: ["已付股利", "Dividends paid"], shareBuybacks: ["股份回购", "Share buybacks"],
  registeredMembersMillion: ["注册会员（百万）", "Registered members (million)"], memberRepeatPurchaseRatePct: ["会员复购率", "Member repeat purchase rate"], proprietaryAndExclusiveIPRevenuePct: ["自主及独家 IP 收入占比", "Proprietary & exclusive IP revenue share"],
  top1IPRevenuePct: ["Top 1 IP 收入占比", "Top 1 IP revenue share"], top5IPsRevenuePct: ["Top 5 IP 收入占比", "Top 5 IP revenue share"], mainlandRetailStores: ["中国内地零售门店", "Mainland China retail stores"], overseasRetailStores: ["港澳台及海外零售门店", "HKMT & overseas retail stores"],
  inventoryGrowthPct: ["存货增速", "Inventory growth"], revenueGrowthPct: ["收入增速", "Revenue growth"], dioDays: ["存货周转天数", "Days inventory outstanding"], provisionRatePct: ["存货拨备率", "Inventory provision rate"],
  nonIfrsGapPct: ["Non-IFRS 差异率", "Non-IFRS profit gap"], sbcToNetIfsPct: ["SBC / IFRS 净利润", "SBC / IFRS net profit"], receivablesGrowthPct: ["应收款增速", "Receivables growth"], overseasRevenueGrowthPct: ["海外收入增速", "Overseas revenue growth"], dsoDays: ["应收款周转天数", "Days sales outstanding"], leaseLiabilitiesToEbitX: ["租赁负债 / EBIT", "Lease liabilities / EBIT"],
  incomeStatement: ["综合损益表出处", "Income statement citations"], balanceSheetAndNotes: ["资产负债表及附注出处", "Balance sheet & footnote citations"], cashFlowAndLeaseOutflow: ["现金流与租赁付款出处", "Cash flow & lease payment citations"], operationalKPIs: ["核心经营指标出处", "Operating KPI citations"]
};
const label = (key) => fieldLabels[key]?.[currentLanguage() === "zh" ? 0 : 1] || key;
const statementFields = {
  incomeStatement: ["revenueTotal", "revenueMainland", "revenueOverseasAndHKMT", "costOfSales", "grossProfit", "grossMarginPct", "grossMarginMainlandPct", "grossMarginOverseasPct", "sellingAndDistributionExp", "adminExp", "operatingProfitEBIT", "operatingMarginPct", "netProfitIFRS", "netProfitNonIFRS", "shareBasedCompensation", "depreciationPPE", "depreciationROUAssets_IFRS16", "amortizationIntangibles"],
  balanceSheet: ["cashAndEquivalents", "termDepositsAndShortTermInvestments", "tradeReceivables", "inventoryGross", "inventoryProvision", "inventoryNet", "rightOfUseAssets_IFRS16", "intangibleAssets", "tradePayables", "contractLiabilities", "bankBorrowingsTotal", "leaseLiabilitiesTotal_IFRS16", "totalEquity"],
  cashFlow: ["operatingCashFlow_IFRS", "capexPPE", "capexIntangibles", "leasePrincipalAndInterestPaid_IFRS16", "leaseAdjustedOCF", "freeCashFlow_LeaseAdjusted", "dividendsPaid", "shareBuybacks"],
  operationalKPIs: ["registeredMembersMillion", "memberRepeatPurchaseRatePct", "proprietaryAndExclusiveIPRevenuePct", "top1IPRevenuePct", "top5IPsRevenuePct", "mainlandRetailStores", "overseasRetailStores"]
};

const state = { data: null, allCompanies: [], companies: [], assumptions: null, statement: "incomeStatement", chartMetric: "revenue", forensicFilter: "all", dcfResult: null };

function formatCell(key, value) {
  if (!finite(value)) return "—";
  if (/Pct$/.test(key)) return percent(value);
  if (/Days$/.test(key)) return `${number(value, 1)} ${currentLanguage() === "zh" ? "天" : "days"}`;
  if (key === "registeredMembersMillion") return number(value, 1);
  if (/Stores$/.test(key)) return number(value, 0);
  if (/ToEbitX$/.test(key)) return `${number(value, 2)}x`;
  return number(value, 1);
}

function renderCompanyOptions() {
  const select = $("#company-select");
  if (!select || !state.allCompanies.length) return;
  const currentVal = select.value;
  select.innerHTML = state.allCompanies.map((company) => {
    const isLive = company.status === "live";
    const suffix = isLive ? "" : t("comingSoonSuffix");
    return `<option value="${esc(company.ticker)}"${isLive ? "" : " disabled"}>${esc(company.ticker)} · ${esc(localize(company.name))}${esc(suffix)}</option>`;
  }).join("");
  if (state.companies.some((c) => c.ticker === currentVal)) {
    select.value = currentVal;
  }
}

function renderOverview() {
  const { data } = state;
  const years = data.meta.fiscalYears;
  const index = latestIndex();
  const income = data.historicalFinancials.incomeStatement;
  const cash = data.historicalFinancials.cashFlow;
  $("#company-name").textContent = `${localize(data.meta.name)} · ${data.meta.ticker}`;
  $("#company-tagline").textContent = localize(data.meta.tagline);
  $("#nav-company-ticker").textContent = data.meta.ticker;
  $("#nav-company-market").textContent = `${data.meta.accountingStandard || "IFRS"} / ${data.meta.tradingCurrency || "HKD"}`;
  $("#badge-standard").textContent = data.meta.accountingStandard || "IFRS";
  $("#badge-years").textContent = `${years[0]}—${years[index]}`;
  $("#badge-unit").textContent = (localize(data.meta.unitLabel) || data.meta.unit).toUpperCase();

  const revenue = income.revenueTotal[index];
  const previousRevenue = income.revenueTotal[index - 1];
  const yoy = finite(previousRevenue) && previousRevenue !== 0 ? (revenue / previousRevenue - 1) * 100 : null;
  const netProfit = income.netProfitIFRS[index];
  const leaseAdjOcf = finite(cash.leaseAdjustedOCF?.[index]) ? cash.leaseAdjustedOCF[index] : cash.operatingCashFlow_IFRS[index];
  const cashConv = finite(leaseAdjOcf) && finite(netProfit) && netProfit > 0 ? `${number(leaseAdjOcf / netProfit, 2)}x OCF/NI` : years[index];

  const kpis = [
    { name: label("revenueTotal"), value: number(revenue), note: `${years[index]} · ${t("yoy")} ${signedPercent(yoy)}` },
    { name: label("grossMarginPct"), value: percent(income.grossMarginPct[index]), note: `${years[index]} (${years[0]}: ${percent(income.grossMarginPct[0])})` },
    { name: label("netProfitIFRS"), value: number(netProfit), note: `${years[index]} · IFRS` },
    { name: t("operatingCashFlow"), value: number(leaseAdjOcf), note: `${years[index]} · ${cashConv}` }
  ];
  $("#overview-kpis").innerHTML = kpis.map((item) => `<div class="kpi-item"><span>${esc(item.name)}</span><strong>${esc(item.value)}</strong><small>${esc(item.note)}</small></div>`).join("");
  $("#regional-year").textContent = years[index];
  const regions = [
    { name: t("mainlandRevenue"), value: income.revenueMainland[index] },
    { name: t("overseasRevenue"), value: income.revenueOverseasAndHKMT[index] }
  ];
  $("#regional-mix").innerHTML = regions.map((region) => {
    const share = finite(region.value) && finite(revenue) && revenue ? region.value / revenue * 100 : null;
    return `<div class="region-row"><div><span>${esc(region.name)}</span><strong>${percent(share)}</strong></div><div class="region-track"><div class="region-fill" style="transform:scaleX(${Math.max(0, Math.min(1, (share || 0) / 100))})"></div></div><span>${number(region.value)} ${esc(localize(data.meta.unitLabel))}</span></div>`;
  }).join("");
  renderMainChart();
}

function renderMainChart() {
  const income = state.data.historicalFinancials.incomeStatement;
  const config = {
    revenue: { values: income.revenueTotal, title: t("revenue"), formatter: (v) => number(v, Math.abs(v) >= 1000 ? 0 : 1) },
    profit: { values: income.netProfitIFRS, title: t("profit"), formatter: (v) => number(v, 0) },
    margin: { values: income.grossMarginPct, title: t("margin"), formatter: (v) => percent(v, 1) }
  }[state.chartMetric];
  $("#main-chart").innerHTML = lineChart({ labels: state.data.meta.fiscalYears, values: config.values, title: config.title, formatter: config.formatter });
  const select = $("#chart-metric");
  select.options[0].textContent = t("revenue");
  select.options[1].textContent = t("profit");
  select.options[2].textContent = t("margin");
  select.value = state.chartMetric;
}

function renderBehavior() {
  const moatMeta = state.data.meta?.moatSection;
  $("#nav-behavior-label").textContent = moatMeta?.nav ? localize(moatMeta.nav) : t("navBehavior");
  $("#behavior-heading").textContent = moatMeta?.title ? localize(moatMeta.title) : t("behaviorTitle");
  $("#behavior-note").textContent = moatMeta?.note ? localize(moatMeta.note) : t("behaviorNote");

  const items = state.data.behavioralMoat || [];
  $("#behavior-list").innerHTML = items.map((item, index) => `<article class="behavior-item"><span class="behavior-id">${String(index + 1).padStart(2, "0")}</span><h3>${esc(localize(item.title))}</h3><p class="behavior-logic">${esc(localize(item.psychologyLogic))}</p><p class="behavior-impact"><strong>${esc(t("financialImpact"))}</strong><br>${esc(localize(item.financialImpact))}</p><details><summary>${esc(t("evidence"))}</summary><p>${esc(localize(item.source))}</p></details></article>`).join("") || `<p class="empty-state">${esc(t("noData"))}</p>`;
}

function renderFinancials() {
  const historical = state.data.historicalFinancials;
  const fields = statementFields[state.statement];
  const years = state.data.meta.fiscalYears;
  $("#financial-head").innerHTML = `<tr><th>${esc(t("year"))}</th>${years.map((year) => `<th>${esc(year)}</th>`).join("")}</tr>`;
  $("#financial-body").innerHTML = fields.map((key) => `<tr><td>${esc(label(key))}</td>${(historical[state.statement][key] || []).map((value) => `<td>${esc(formatCell(key, value))}</td>`).join("")}</tr>`).join("");
  $$("#financial-tabs button").forEach((button) => button.classList.toggle("is-active", button.dataset.statement === state.statement));
  const citationKey = { incomeStatement: "incomeStatement", balanceSheet: "balanceSheetAndNotes", cashFlow: "cashFlowAndLeaseOutflow", operationalKPIs: "operationalKPIs" }[state.statement];
  $("#financial-citation").textContent = `${t("source")}: ${localize(historical.citations[citationKey])}`;
}

function checkValue(check) {
  if (!finite(check.latestValue)) return "—";
  if (check.unit === "x") return `${number(check.latestValue, 2)}x`;
  if (check.unit === "pp") return `${check.latestValue > 0 ? "+" : ""}${number(check.latestValue, 1)} pp`;
  if (check.unit === "days") return `${number(check.latestValue, 1)} ${currentLanguage() === "zh" ? "天" : "d"}`;
  return percent(check.latestValue);
}

function renderForensics() {
  const checks = evaluateForensics(state.data.forensicChecks || []);
  const statuses = ["all", "green", "yellow", "red"];
  $("#forensic-summary").innerHTML = statuses.map((status) => {
    const count = status === "all" ? checks.length : checks.filter((check) => check.status === status).length;
    return `<button type="button" data-filter="${status}" class="${state.forensicFilter === status ? "is-active" : ""}">${status === "all" ? "" : `<span class="status-dot ${status}"></span>`}<span>${esc(t(status))}</span><strong>${count}</strong></button>`;
  }).join("");
  const visible = checks.filter((check) => state.forensicFilter === "all" || check.status === state.forensicFilter);
  $("#forensic-list").innerHTML = visible.map((check) => {
    const metrics = Object.entries(check.metrics || {}).map(([key, values]) => `<div><dt>${esc(label(key))}</dt><dd>${esc(formatCell(key, last(values)))}</dd></div>`).join("");
    return `<article class="forensic-item forensic-item--${esc(check.status)}"><div class="forensic-title"><span class="status-dot ${esc(check.status)}"></span><div><h3>${esc(localize(check.name))}</h3><p>${esc(check.formula)}</p></div></div><div class="forensic-value"><strong>${esc(checkValue(check))}</strong><span>${esc(t("latest"))}</span></div><p class="forensic-commentary">${esc(localize(check.cpaCommentary))}</p><details class="forensic-details"><summary>${esc(t("details"))}</summary><dl>${metrics}</dl><p class="forensic-source">${esc(localize(check.source))}</p></details></article>`;
  }).join("") || `<p class="empty-state">${esc(t("noData"))}</p>`;
}

function dcfInput() {
  const { data } = state;
  const i = latestIndex();
  const income = data.historicalFinancials.incomeStatement;
  const balance = data.historicalFinancials.balanceSheet;
  const parts = [balance.cashAndEquivalents[i], balance.termDepositsAndShortTermInvestments[i], balance.bankBorrowingsTotal[i], balance.leaseLiabilitiesTotal_IFRS16[i]];
  if (!parts.every(finite)) throw new Error(t("noData"));
  const netCash = parts[0] + parts[1] - parts[2] - parts[3];
  return {
    baseRevenue: income.revenueTotal[i], baseEbitMarginPct: income.operatingMarginPct[i], assumptions: state.assumptions,
    netCashRmbMillion: netCash, dilutedSharesMillion: data.meta.latestMarketSnapshot.dilutedSharesMillion, fxRateRmbToHkd: data.meta.fxRateRmbToHkd
  };
}

function syncDcfControls() {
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
  const income = state.data.historicalFinancials.incomeStatement;
  const ebit = income.operatingProfitEBIT?.[i];
  if (!finite(ebit)) return null;
  const da = (income.depreciationPPE?.[i] || 0) + (income.depreciationROUAssets_IFRS16?.[i] || 0) + (income.amortizationIntangibles?.[i] || 0);
  return ebit + da;
}

function renderMultiplesFootballField(input, result) {
  const panel = $("#multiples-panel");
  const container = $("#football-field");
  const comp = state.data.dcfAssumptionsBase?.comparableMultiples;
  const i = latestIndex();
  const fy = state.data.meta.fiscalYears[i];
  const netProfit = state.data.historicalFinancials.incomeStatement.netProfitIFRS?.[i];
  const ebitda = computeLatestEbitda();
  const refPrice = state.data.meta.latestMarketSnapshot?.referenceSharePriceHkd;
  const { dilutedSharesMillion: shares, fxRateRmbToHkd: fx, netCashRmbMillion: netCash } = input;

  const dcfPe = finite(netProfit) && netProfit > 0 ? result.equityValue / netProfit : null;
  const dcfEvEbitda = finite(ebitda) && ebitda > 0 ? result.enterpriseValue / ebitda : null;
  $("#implied-pe").textContent = finite(dcfPe) ? `${number(dcfPe, 1)}x` : "—";
  $("#implied-ev-ebitda").textContent = finite(dcfEvEbitda) ? `${number(dcfEvEbitda, 1)}x` : "—";

  const deltaBadge = $("#ref-delta-badge");
  if (finite(refPrice) && refPrice > 0) {
    const deltaPct = (result.perShareHkd / refPrice - 1) * 100;
    deltaBadge.hidden = false;
    deltaBadge.className = `ref-delta-badge ${deltaPct >= 0 ? "is-upside" : "is-downside"}`;
    deltaBadge.textContent = `${t("vsRefPrice")} HK$${number(refPrice, 1)}: ${signedPercent(deltaPct, 1)}`;
  } else {
    deltaBadge.hidden = true;
  }

  if (!comp || !Array.isArray(comp.targetPERange) || !Array.isArray(comp.targetEvEbitdaRange) || !finite(netProfit) || !finite(ebitda)) {
    panel.hidden = true;
    return;
  }
  panel.hidden = false;

  const [peLow, peHigh] = comp.targetPERange;
  const [evLow, evHigh] = comp.targetEvEbitdaRange;
  const pePriceLow = (peLow * netProfit / shares) * fx;
  const pePriceHigh = (peHigh * netProfit / shares) * fx;
  const evPriceLow = ((evLow * ebitda + netCash) / shares) * fx;
  const evPriceHigh = ((evHigh * ebitda + netCash) / shares) * fx;

  const maxCandidate = Math.max(result.perShareHkd, pePriceHigh, evPriceHigh, finite(refPrice) ? refPrice : 0, 10);
  const scaleMax = maxCandidate * 1.15;
  const pos = (val) => Math.max(0, Math.min(100, (val / scaleMax) * 100));
  const refLineHtml = finite(refPrice) && refPrice > 0
    ? `<span class="ff-ref-line" style="left:${pos(refPrice).toFixed(2)}%" title="${esc(t("refPriceLabel"))}: HK$ ${number(refPrice, 2)}"></span>`
    : "";

  let refImpliedText = "";
  if (finite(refPrice) && refPrice > 0) {
    const mktEquityRmb = (refPrice / fx) * shares;
    const mktEvRmb = mktEquityRmb - netCash;
    const mktPe = mktEquityRmb / netProfit;
    const mktEvEbitda = mktEvRmb / ebitda;
    refImpliedText = `${t("refPriceLabel")}: HK$ ${number(refPrice, 1)} (${fy} P/E ${number(mktPe, 1)}x · EV/EBITDA ${number(mktEvEbitda, 1)}x)`;
  }

  const peersList = Array.isArray(comp.peers) && comp.peers.length ? `${t("ffPeersLabel")}: ${comp.peers.join(" · ")}` : "";

  container.innerHTML = `
    <div class="ff-row">
      <div class="ff-row-head">
        <span>${esc(t("ffDcfBar"))}</span>
        <strong>HK$ ${number(result.perShareHkd, 2)} <small>(${fy} P/E ${number(dcfPe, 1)}x · EV/EBITDA ${number(dcfEvEbitda, 1)}x)</small></strong>
      </div>
      <div class="ff-track">
        <span class="ff-range-bar" style="left:0%;width:${pos(result.perShareHkd).toFixed(2)}%;background:var(--accent)"></span>
        <span class="ff-point-marker" style="left:${pos(result.perShareHkd).toFixed(2)}%"></span>
        ${refLineHtml}
      </div>
    </div>
    <div class="ff-row">
      <div class="ff-row-head">
        <span>${esc(t("ffPeBar"))} <small>(${number(peLow, 0)}x–${number(peHigh, 0)}x ${fy} IFRS NP)</small></span>
        <strong>HK$ ${number(pePriceLow, 2)} – ${number(pePriceHigh, 2)}</strong>
      </div>
      <div class="ff-track">
        <span class="ff-range-bar" style="left:${pos(pePriceLow).toFixed(2)}%;width:${Math.max(1, pos(pePriceHigh) - pos(pePriceLow)).toFixed(2)}%"></span>
        ${refLineHtml}
      </div>
    </div>
    <div class="ff-row">
      <div class="ff-row-head">
        <span>${esc(t("ffEvEbitdaBar"))} <small>(${number(evLow, 0)}x–${number(evHigh, 0)}x ${fy} EBITDA + Net Cash)</small></span>
        <strong>HK$ ${number(evPriceLow, 2)} – ${number(evPriceHigh, 2)}</strong>
      </div>
      <div class="ff-track">
        <span class="ff-range-bar" style="left:${pos(evPriceLow).toFixed(2)}%;width:${Math.max(1, pos(evPriceHigh) - pos(evPriceLow)).toFixed(2)}%"></span>
        ${refLineHtml}
      </div>
    </div>
    <div class="ff-meta-footer">
      <span>${esc(peersList)}</span>
      <span>${esc(refImpliedText)}</span>
    </div>
  `;
}

function renderValuation(syncControls = false) {
  if (syncControls) syncDcfControls();
  try {
    const input = dcfInput();
    const result = runDCF(input);
    state.dcfResult = result;
    $("#dcf-error").hidden = true;
    $("#fair-value").textContent = `HK$ ${number(result.perShareHkd, 2)}`;
    $("#enterprise-value").textContent = `${number(result.enterpriseValue, 0)} RMB mn`;
    $("#equity-value").textContent = `${number(result.equityValue, 0)} RMB mn`;
    $("#terminal-weight").textContent = percent(result.terminalValuePct);
    $("#download-assumptions").disabled = false;
    renderMultiplesFootballField(input, result);

    const waccBase = state.assumptions.waccBasePct;
    const growthBase = state.assumptions.terminalGrowthPct;
    const waccValues = [-2, -1, 0, 1, 2].map((delta) => Number((waccBase + delta).toFixed(1)));
    const growthValues = [-1, -.5, 0, .5, 1].map((delta) => Math.max(0, Number((growthBase + delta).toFixed(1))));
    const uniqueGrowth = [...new Set(growthValues)];
    const matrix = buildSensitivityMatrix(input, waccValues, uniqueGrowth);
    $("#sensitivity-head").innerHTML = `<tr><th>${esc(t("wacc"))} ↓ / ${esc(t("terminalG"))} →</th>${uniqueGrowth.map((value) => `<th>${percent(value)}</th>`).join("")}</tr>`;
    $("#sensitivity-body").innerHTML = matrix.map((row, rowIndex) => `<tr><th>${percent(waccValues[rowIndex])}</th>${row.map((cell) => {
      const base = Math.abs(cell.waccPct - waccBase) < .01 && Math.abs(cell.terminalGrowthPct - growthBase) < .01;
      return `<td class="${base ? "is-base" : ""}" title="${cell.error ? esc(cell.error) : ""}">${cell.status === "ok" ? number(cell.perShareHkd, 2) : "—"}</td>`;
    }).join("")}</tr>`).join("");
    $("#projection-chart").innerHTML = projectionChart(result.yearlyProjection, (value) => number(value, 0));
  } catch (error) {
    state.dcfResult = null;
    $("#dcf-error").hidden = false;
    $("#dcf-error").textContent = `${t("invalidDcf")} (${error.message})`;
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
  const statusLabel = (status) => t(`status${status.charAt(0).toUpperCase()}${status.slice(1)}`);
  $("#promise-list").innerHTML = promises.map((promise) => `<article class="promise-item"><div class="promise-meta"><span>${esc(localize(promise.dateOrReportMade))}</span><span>${esc(localize(promise.executive))}</span><span class="promise-status ${esc(promise.status)}">${esc(statusLabel(promise.status))}</span></div><h3>${esc(localize(promise.promiseStatement))}</h3><div class="promise-result"><div><span>${esc(t("target"))} · ${esc(localize(promise.targetPeriod))}</span><p>${esc(localize(promise.targetMetric))}</p></div><div><span>${esc(t("actual"))}${finite(promise.achievementRatioPct) ? ` · ${esc(t("achievement"))} ${percent(promise.achievementRatioPct)}` : ""}</span><p>${esc(localize(promise.actualResult))}</p></div></div><details class="promise-sources"><summary>${esc(t("promiseSources"))}</summary><p>${esc(localize(promise.sourcePromise))}</p><p>${esc(localize(promise.sourceActual))}</p></details></article>`).join("") || `<p class="empty-state">${esc(t("noData"))}</p>`;
}

function renderSources() {
  const citations = state.data.historicalFinancials.citations;
  const citationHtml = Object.entries(citations).map(([key, value]) => `<details><summary>${esc(label(key) || key)}</summary><p>${esc(localize(value))}</p></details>`).join("");
  const official = (state.data.evidenceSources || []).map((source) => `<details><summary>${esc(localize(source.title))}</summary><p>${esc(localize(source.scope))}</p><p><a href="${esc(source.url)}" target="_blank" rel="noopener noreferrer">${esc(source.url)}</a></p></details>`).join("");
  $("#source-register").innerHTML = `<p class="citation-line">${esc(t("sourcesIntro"))}</p>${official}${citationHtml}`;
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

async function loadCompany(ticker) {
  $("#loading-state").hidden = false;
  $("#error-state").hidden = true;
  $("#workbench-content").hidden = true;
  try {
    const company = state.companies.find((item) => item.ticker === ticker) || state.companies[0];
    if (!company) throw new Error("No live company in index");
    const response = await fetch(company.dataPath);
    if (!response.ok) throw new Error(`${response.status} ${response.statusText}`);
    state.data = await response.json();
    state.assumptions = clone(state.data.dcfAssumptionsBase);
    state.statement = "incomeStatement";
    state.forensicFilter = "all";
    renderAll();
    $("#loading-state").hidden = true;
    $("#workbench-content").hidden = false;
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

async function init() {
  initI18n();
  try {
    const response = await fetch("../data/companies.json");
    if (!response.ok) throw new Error(`${response.status} ${response.statusText}`);
    const index = await response.json();
    state.allCompanies = index.companies || [];
    state.companies = state.allCompanies.filter((company) => company.status === "live");
    renderCompanyOptions();
    $("#company-select").value = index.defaultTicker;
    await loadCompany(index.defaultTicker);
  } catch (error) {
    $("#loading-state").hidden = true;
    $("#error-state").hidden = false;
    $("#error-state").textContent = `${t("loadError")} (${error.message})`;
  }
}

$("#company-select").addEventListener("change", (event) => loadCompany(event.target.value));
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
  state.assumptions[input.dataset.dcfKey] = input.valueAsNumber;
  renderValuation(false);
  if (input.type === "range") input.closest(".control-group").querySelector("output").textContent = percent(input.valueAsNumber);
});
$("#reset-dcf").addEventListener("click", () => { state.assumptions = clone(state.data.dcfAssumptionsBase); renderValuation(true); });
$("#download-assumptions").addEventListener("click", () => {
  if (!state.dcfResult) return;
  const payload = { ticker: state.data.meta.ticker, generatedAt: new Date().toISOString(), assumptions: state.assumptions, result: state.dcfResult, disclaimer: t("disclaimer") };
  const url = URL.createObjectURL(new Blob([JSON.stringify(payload, null, 2)], { type: "application/json" }));
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = `${state.data.meta.ticker.replace(".", "-")}-dcf-assumptions.json`;
  anchor.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
});
$("#menu-toggle").addEventListener("click", () => {
  const open = document.body.classList.toggle("nav-open");
  $("#menu-toggle").setAttribute("aria-expanded", String(open));
});
$("#nav-backdrop").addEventListener("click", closeMenu);
$$(".research-nav a").forEach((anchor) => anchor.addEventListener("click", closeMenu));
document.addEventListener("keydown", (event) => { if (event.key === "Escape") closeMenu(); });
document.addEventListener("cool01:language", () => {
  renderCompanyOptions();
  if (state.data) renderAll();
});

const observer = new IntersectionObserver((entries) => {
  const visible = entries.filter((entry) => entry.isIntersecting).sort((a, b) => b.intersectionRatio - a.intersectionRatio)[0];
  if (!visible) return;
  $$(".research-nav nav a").forEach((anchor) => anchor.classList.toggle("is-active", anchor.getAttribute("href") === `#${visible.target.id}`));
}, { rootMargin: "-20% 0px -60%", threshold: [0, .1, .4] });
$$(".research-section").forEach((section) => observer.observe(section));

init();
