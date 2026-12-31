import {
  applyLanguage,
  currentLanguage,
  initI18n,
  loadLocaleBundle,
  localize,
  t,
} from "../../assets/js/ui/i18n.js?v=20261223";
import { toTraditionalHK } from "../../assets/js/ui/zh-hk-converter.js";
import {
  countRowsBy,
  countRowsByIndex,
  decodeIndexCompanies,
  filterRows,
  isSafeReadOnlySql,
  paginateRows,
  parseCsv,
  simulateCompounder,
  sortRows,
} from "./vault-engine.js?v=20261223";

const byId = (id) => document.getElementById(id);
const ROUTES = ["profit", "capital", "sandbox"];
const DETAIL_CACHE_LIMIT = 40;
const SQL_WORKER_URL = "./js/sql-worker.js?v=20261223";
const SQL_INIT_TIMEOUT_MS = 20_000;
const SQL_QUERY_TIMEOUT_MS = 5_000;

const SQL_PRESETS = {
  leaders: `SELECT
  ticker,
  name_zh,
  track,
  market,
  latest_fiscal_year AS fy,
  revenue_usd_mn,
  net_income_usd_mn,
  core_return_pct,
  cash_quality_tier
FROM vw_tab1_profit_power
ORDER BY net_income_usd_mn DESC
LIMIT 20;`,
  compounders: `SELECT
  ticker,
  name_zh,
  track,
  health_score_latest AS health,
  health_delta_multiyear AS delta_pts,
  avg_core_return_pct AS avg_ret_pct,
  share_count_change_pct AS shares_chg_pct,
  cum_capital_return_usd_mn AS cap_ret_usd_mn
FROM vw_tab2_health_capital
WHERE is_buffett_compounder = 1
ORDER BY health_score_latest DESC, avg_core_return_pct DESC
LIMIT 25;`,
  reitUtility: `SELECT
  t1.ticker,
  t1.name_zh,
  t1.track,
  t1.market,
  t1.latest_fiscal_year AS fy,
  t1.revenue_usd_mn,
  t1.net_income_usd_mn,
  t2.health_score_latest AS health,
  t2.capital_return_to_ni_pct AS payout_pct
FROM vw_tab1_profit_power t1
JOIN vw_tab2_health_capital t2 ON t1.ticker = t2.ticker
WHERE t1.track IN ('REIT', 'UTILITY')
ORDER BY t2.health_score_latest DESC, t1.net_income_usd_mn DESC
LIMIT 25;`,
  tier1History: `SELECT
  c.ticker,
  c.name_zh,
  c.track,
  f.fiscal_year AS fy,
  ROUND(f.revenue_usd_mn, 1) AS rev_usd_mn,
  ROUND(f.net_income_usd_mn, 1) AS ni_usd_mn,
  ROUND(COALESCE(f.roic_pct, f.roe_pct), 1) AS core_ret_pct,
  f.health_score AS health
FROM fact_annual_financials f
JOIN dim_companies c ON c.ticker = f.ticker
WHERE c.trust_tier = 'TIER1'
ORDER BY c.ticker ASC, f.fiscal_year DESC;`,
};

const state = {
  dataset: null,
  companies: [],
  companiesByTicker: new Map(),
  route: "profit",
  query: "",
  indexPool: "ALL",
  market: "ALL",
  track: "ALL",
  sector: "ALL",
  compounderOnly: false,
  currency: "usd",
  pageSize: 50,
  pages: { profit: 1, capital: 1 },
  sort: {
    profit: { key: "net_income_usd_mn", direction: "desc" },
    capital: { key: "health_score_latest", direction: "desc" },
  },
  selectedTicker: null,
  sandbox: { years: 5, growthPct: 8, buybackShrinkPct: 0, dividendYieldPct: 0, exitPe: 18 },
  entryPe: 18,
  entryPeAssumed: false,
  sqlView: "tab1",
  sqlViewsFormatted: null,
  sqlPreset: "leaders",
  sqlLab: {
    status: "idle", // idle | loading | wasm | fallback | error
    promise: null,
    worker: null,
    nextQueryId: 1,
    pendingQueries: new Map(),
    csvRecords: null,
    companyCount: 0,
    rowCount: 0,
    error: "",
  },
  drawer: {
    ticker: null,
    returnFocusEl: null,
  },
  detailCache: new Map(),
  companyQuery: "",
  companyActiveIndex: 0,
  companyOptionTickers: [],
};

const escapeHtml = (value) => String(value ?? "").replace(/[&<>"']/g, (character) => ({
  "&": "&amp;",
  "<": "&lt;",
  ">": "&gt;",
  '"': "&quot;",
  "'": "&#39;",
}[character]));

function text(key, parameters = {}) {
  return Object.entries(parameters).reduce(
    (result, [name, value]) => result.replaceAll(`{${name}}`, String(value)),
    t(key),
  );
}

function number(value, maximumFractionDigits = 1) {
  const parsed = typeof value === "number" ? value : Number(value);
  if (value === null || value === undefined || value === "" || !Number.isFinite(parsed)) return "—";
  const locale = currentLanguage() === "en" ? "en-HK" : "zh-HK";
  return new Intl.NumberFormat(locale, { maximumFractionDigits }).format(parsed);
}

function fixedNumber(value, digits = 1) {
  const parsed = typeof value === "number" ? value : Number(value);
  if (value === null || value === undefined || value === "" || !Number.isFinite(parsed)) return "—";
  const locale = currentLanguage() === "en" ? "en-HK" : "zh-HK";
  return new Intl.NumberFormat(locale, {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  }).format(parsed);
}

function percent(value, digits = 1, signed = false) {
  const parsed = Number(value);
  if (value === null || value === undefined || value === "" || !Number.isFinite(parsed)) return "—";
  const sign = signed && parsed > 0 ? "+" : "";
  return `${sign}${fixedNumber(parsed, digits)}%`;
}

function signedNumber(value, digits = 1) {
  const parsed = Number(value);
  if (value === null || value === undefined || value === "" || !Number.isFinite(parsed)) return "—";
  const sign = parsed > 0 ? "+" : "";
  return `${sign}${fixedNumber(parsed, digits)}`;
}

function multiple(value, digits = 2, signed = false) {
  const parsed = Number(value);
  if (value === null || value === undefined || value === "" || !Number.isFinite(parsed)) return "—";
  const sign = signed && parsed > 0 ? "+" : "";
  return `${sign}${fixedNumber(parsed, digits)}x`;
}

function cleanZhCompanyLabel(rawName) {
  const cleaned = String(rawName ?? "").split(/[｜|]/)[0].trim();
  return currentLanguage() === "tc" ? toTraditionalHK(cleaned) : cleaned;
}

function companyName(row) {
  if (currentLanguage() === "en") return row.name_en || row.ticker || "—";
  const zhClean = cleanZhCompanyLabel(row.name_zh);
  return zhClean || row.name_en || row.ticker || "—";
}

const SECTOR_ZH_SIMPLIFIED = {
  tech_ai: "科技与 AI 半导体",
  internet_platform: "互联网与平台生态",
  consumer_retail: "消费零售与餐饮",
  healthcare: "医疗制药与器械",
  industrials_moat: "工业基建与材料",
  financials_fig: "银行保险与金融基础设施",
  real_estate_reit: "房地产与信托",
  utilities_energy: "公用事业与能源",
};

function sectorName(code) {
  const sector = state.dataset?.sectors?.find((item) => item.code === code);
  if (!sector) return code || "—";
  if (currentLanguage() === "zh" && SECTOR_ZH_SIMPLIFIED[code]) {
    return SECTOR_ZH_SIMPLIFIED[code];
  }
  return localize(sector.name) || code || "—";
}

function isFinancial(row) {
  return row.track === "FINANCIAL" || row.accounting_regime === "BANK" || row.accounting_regime === "INSURER";
}

function isReit(row) {
  return row.track === "REIT";
}

function isUtility(row) {
  return row.track === "UTILITY";
}

function regimeLabel(row) {
  const sub = String(row.sub_regime || row.accounting_regime || "").toUpperCase();
  if (sub === "BANK") return t("regimeBank");
  if (sub === "INSURER") return t("regimeInsurer");
  if (sub === "EXCHANGE") return t("regimeExchange");
  if (sub === "FINANCIAL_OTHER") return t("regimeFinOther");
  if (sub === "REIT" || row.track === "REIT") return t("regimeReit");
  if (sub === "REGULATED_INFRA") return t("regimeInfra");
  if (sub === "REGULATED_UTILITY" || row.track === "UTILITY") return t("regimeUtility");
  if (sub === "PROPERTY") return t("regimeProperty");
  return t("regimeNonFin");
}

function isSafeWorkbenchHref(url) {
  if (typeof url !== "string" || !url.trim()) return false;
  return /^\.\.\/workbench\/\?ticker=[A-Z0-9._-]+$/i.test(url.trim())
    || /^https:\/\/master-ky\.github\.io\/workbench\/\?ticker=[A-Z0-9._-]+$/i.test(url.trim());
}

function deepDiveLink(row) {
  if (Number(row.has_deep_dive) !== 1) return "";
  const candidate = typeof row.deep_dive_url === "string" ? row.deep_dive_url.trim() : "";
  const href = isSafeWorkbenchHref(candidate)
    ? candidate
    : `../workbench/?ticker=${encodeURIComponent(row.ticker)}`;
  return `<a class="company-tag company-tag--link" href="${escapeHtml(href)}" aria-label="${escapeHtml(`${companyName(row)} · ${t("deepDive")}`)}">${escapeHtml(t("deepDive"))}</a>`;
}

function trustBadge(row) {
  if (row.trust_tier === "TIER1") {
    return `<span class="company-tag company-tag--tier1">${escapeHtml(t("tier1Badge"))}</span>`;
  }
  const isSec = String(row.data_source || "").startsWith("SEC_EDGAR");
  return `<span class="company-tag company-tag--tier2">${escapeHtml(t(isSec ? "tier2SecBadge" : "tier2AutoBadge"))}</span>`;
}

function amountView(row, usdKey, nativeKey) {
  const useNative = state.currency === "native";
  const nativeValue = useNative ? row[nativeKey] : null;
  const hasNative = nativeValue !== null && nativeValue !== undefined && Number.isFinite(Number(nativeValue));
  const value = hasNative ? Number(nativeValue) : row[usdKey];
  const currency = hasNative ? row.reporting_currency || "USD" : "USD";
  return {
    value,
    currency,
    fallback: useNative && !hasNative,
  };
}

function amountMarkup(view, fiscalYear, extra = "") {
  return `<span class="metric-main">${number(view.value)}</span><small class="metric-sub">${escapeHtml(view.currency)} mn${fiscalYear ? ` · FY${escapeHtml(fiscalYear)}` : ""}</small>${view.fallback ? `<small class="metric-sub">${escapeHtml(t("nativeFallback"))}</small>` : ""}${extra}`;
}

function headerMarkup(route, columns) {
  const active = state.sort[route];
  return `<tr>${columns.map((column) => {
    if (!column.key) return `<th scope="col"><span class="th-label">${escapeHtml(t(column.label))}</span></th>`;
    const selected = active.key === column.key;
    const ariaSort = selected ? (active.direction === "asc" ? "ascending" : "descending") : "none";
    const marker = selected ? (active.direction === "asc" ? "↑" : "↓") : "↕";
    return `<th scope="col" aria-sort="${ariaSort}"><button type="button" data-sort-route="${route}" data-sort-key="${column.key}" aria-label="${escapeHtml(t(column.label))}"><span>${escapeHtml(t(column.label))}</span><span class="${selected ? "sort-mark" : "sort-placeholder sort-mark"}" aria-hidden="true">${marker}</span></button></th>`;
  }).join("")}</tr>`;
}

function companyCell(row, rank) {
  const name = companyName(row);
  const dossierAria = text("openDossierAria", { company: name });
  const sandboxAria = text("openSandboxAria", { company: name });
  const candidate = Number(row.is_buffett_compounder) === 1
    ? `<span class="company-tag company-tag--candidate">${escapeHtml(t("compounderBadge"))}</span>`
    : "";
  const dossierBtn = `<button type="button" class="company-tag company-tag--dossier" data-open-dossier="${escapeHtml(row.ticker)}" aria-label="${escapeHtml(dossierAria)}">${escapeHtml(t("openDossier"))}</button>`;
  const sandboxBtn = `<button type="button" class="company-tag company-tag--sandbox" data-open-sandbox="${escapeHtml(row.ticker)}" aria-label="${escapeHtml(sandboxAria)}">${escapeHtml(t("openSandbox"))}</button>`;
  const indexText = Array.isArray(row.indices) && row.indices.length ? ` · ${row.indices.join("/")}` : "";
  return `<td><div class="company-cell"><span class="company-rank-mark">#${rank}</span><div class="company-cell-text"><button type="button" class="company-name company-name-btn" data-open-dossier="${escapeHtml(row.ticker)}" aria-label="${escapeHtml(dossierAria)}">${escapeHtml(name)}</button><span class="company-meta">${escapeHtml(row.ticker)} · ${escapeHtml(row.market)} · ${escapeHtml(regimeLabel(row))}${escapeHtml(indexText)}</span><span class="company-tags">${trustBadge(row)}${deepDiveLink(row)}${dossierBtn}${sandboxBtn}${candidate}</span></div></div></td>`;
}

function rankCell(row, rankKey, sectorRankKey) {
  const sectorRank = text("sectorRank", { sector: sectorName(row.sector_code), rank: row[sectorRankKey] ?? "—" });
  return `<td data-numeric><span class="metric-main">${number(row[rankKey], 0)}</span><small class="metric-sub">${escapeHtml(sectorRank)}</small></td>`;
}

function cashQuality(row) {
  const tier = String(row.cash_quality_tier || "");
  if (isFinancial(row) || tier === "FINANCIAL_REGIME" || tier === "FIG_REGIME") {
    return `<span class="metric-main text-muted">—</span><span class="quality-tag quality-tag--track">${escapeHtml(t("financialBasis"))}</span>`;
  }
  if (isReit(row) || tier === "REIT_REGIME") {
    const ratio = Number(row.ocf_to_ni_ratio);
    const val = row.ocf_to_ni_ratio !== null && Number.isFinite(ratio) ? `${fixedNumber(ratio, 2)}x` : "—";
    return `<span class="metric-main text-muted">${escapeHtml(val)}</span><span class="quality-tag quality-tag--track">${escapeHtml(t("reitBasis"))}</span>`;
  }
  if (isUtility(row) || tier === "UTILITY_REGIME") {
    const ratio = Number(row.ocf_to_ni_ratio);
    const val = row.ocf_to_ni_ratio !== null && Number.isFinite(ratio) ? `${fixedNumber(ratio, 2)}x` : "—";
    return `<span class="metric-main text-muted">${escapeHtml(val)}</span><span class="quality-tag quality-tag--track">${escapeHtml(t("utilityBasis"))}</span>`;
  }
  if (tier === "LOSS_MAKING" || Number(row.net_income_usd_mn) <= 0) {
    return `<span class="metric-main text-muted">—</span><span class="quality-tag quality-tag--watch">${escapeHtml(t("lossMaking"))}</span>`;
  }
  const ratio = Number(row.ocf_to_ni_ratio);
  if (row.ocf_to_ni_ratio === null || !Number.isFinite(ratio)) {
    return `<span class="metric-main">—</span><small class="metric-sub">${escapeHtml(t("insufficientData"))}</small>`;
  }
  const good = ratio >= 1.1;
  const solid = ratio >= 0.85 && ratio < 1.1;
  const label = good ? t("cashCow") : solid ? t("cashSolid") : t("cashWatch");
  return `<span class="metric-main">${fixedNumber(ratio, 2)}x</span><span class="quality-tag ${good || solid ? "quality-tag--good" : "quality-tag--watch"}">${escapeHtml(label)}</span>`;
}

function coreReturnLabel(row) {
  if (isReit(row)) return t("returnOcfAssets");
  if (isFinancial(row)) return t("returnRoe");
  return row.roic_pct !== null && row.roic_pct !== undefined ? t("returnRoic") : t("returnRoe");
}

function profitRow(row, index, start) {
  const netProfit = amountView(row, "net_income_usd_mn", "net_income_native_mn");
  const revenue = amountView(row, "revenue_usd_mn", "revenue_native_mn");
  const revenueNote = `<small class="metric-sub">${escapeHtml(t("revenueLabel"))} · ${escapeHtml(revenue.currency)} ${number(revenue.value)} mn</small>`;
  const grossMargin = isFinancial(row)
    ? `<span class="metric-main text-muted">—</span><small class="metric-sub">${escapeHtml(t("financialBasis"))}</small>`
    : `<span class="metric-main">${percent(row.gross_margin_pct)}</span>`;
  const coreRetSub = row.core_return_pct === null || row.core_return_pct === undefined
    ? t("returnNotApplicable")
    : coreReturnLabel(row);
  return `<tr>${companyCell(row, start + index)}${rankCell(row, "global_profit_rank", "sector_profit_rank")}<td data-numeric>${amountMarkup(netProfit, row.latest_fiscal_year, revenueNote)}</td><td data-numeric>${grossMargin}</td><td data-numeric><span class="metric-main">${percent(row.net_margin_pct)}</span></td><td data-numeric><span class="metric-main">${percent(row.core_return_pct)}</span><small class="metric-sub">${escapeHtml(coreRetSub)}</small></td><td data-numeric>${cashQuality(row)}</td></tr>`;
}

function healthCell(row) {
  const score = Number(row.health_score_latest);
  if (row.health_score_latest === null || !Number.isFinite(score)) {
    return `<span class="metric-main">—</span><small class="metric-sub">${escapeHtml(t("noData"))}</small>`;
  }
  const deltaValue = Number(row.health_delta_multiyear ?? 0);
  const delta = Number.isFinite(deltaValue) ? deltaValue : 0;
  const trend = row.health_trend_flag === "IMPROVING" || delta >= 3
    ? { arrow: "▲", label: t("healthImproving"), className: "text-positive" }
    : row.health_trend_flag === "ERODING" || delta <= -3
      ? { arrow: "▼", label: t("healthEroding"), className: "text-negative" }
      : { arrow: "→", label: t("healthStable"), className: "text-muted" };
  const clamped = Math.min(100, Math.max(0, score));
  const tone = clamped >= 75 ? "is-high" : clamped < 45 ? "is-low" : "";
  const deltaText = text("healthDeltaPts", { value: signedNumber(delta, 1) });
  return `<div class="health-meter-row"><span class="metric-main">${number(score, 1)}</span><span class="health-meter-bar" aria-hidden="true"><span class="health-meter-fill ${tone}" style="width:${clamped.toFixed(1)}%"></span></span></div><span class="health-delta ${trend.className}">${trend.arrow} ${escapeHtml(deltaText)} · ${escapeHtml(trend.label)}<button type="button" class="health-history-btn" data-open-dossier="${escapeHtml(row.ticker)}">${escapeHtml(t("openTrajectory"))}</button></span>`;
}

function shareChangeCell(row) {
  const value = Number(row.share_count_change_pct);
  if (row.share_count_change_pct === null || !Number.isFinite(value)) return `<span class="metric-main">—</span><small class="metric-sub">${escapeHtml(t("noData"))}</small>`;
  const label = value < -0.05 ? t("shareShrink") : value > 0.05 ? t("shareDilution") : t("shareFlat");
  const className = value < -0.05 ? "text-positive" : value > 0.05 ? "text-negative" : "text-muted";
  return `<span class="metric-main ${className}">${percent(value, 2, true)}</span><small class="metric-sub ${className}">${escapeHtml(label)}</small>`;
}

function capitalRow(row, index, start) {
  const netCash = amountView(row, "net_cash_usd_mn", "net_cash_native_mn");
  const returned = amountView(row, "cum_capital_return_usd_mn", "cum_capital_return_native_mn");
  const hasNetCash = netCash.value !== null && netCash.value !== undefined && Number.isFinite(Number(netCash.value));
  const cashMarkup = isFinancial(row)
    ? `<span class="metric-main text-muted">—</span><small class="metric-sub">${escapeHtml(t("financialCapitalBasis"))}</small>`
    : !hasNetCash
      ? `<span class="metric-main text-muted">—</span><small class="metric-sub">${escapeHtml(t("noData"))}</small>`
      : `${amountMarkup(netCash, row.latest_fiscal_year)}<small class="metric-sub ${Number(netCash.value) >= 0 ? "text-positive" : "text-negative"}">${escapeHtml(Number(netCash.value) >= 0 ? t("netCash") : t("netDebt"))}</small>`;
  const returnRatio = row.capital_return_to_ni_pct === null || row.capital_return_to_ni_pct === undefined
    ? `<small class="metric-sub">${escapeHtml(t("noData"))}</small>`
    : `<small class="metric-sub">${escapeHtml(text("capitalReturnRatio", { value: number(row.capital_return_to_ni_pct) }))}</small>`;
  const avgRetSub = row.avg_core_return_pct === null || row.avg_core_return_pct === undefined
    ? t("returnNotApplicable")
    : `${coreReturnLabel(row)} · ${number(row.years_count, 0)} FY`;
  return `<tr>${companyCell(row, start + index)}${rankCell(row, "global_health_rank", "sector_health_rank")}<td class="health-cell" data-numeric>${healthCell(row)}</td><td data-numeric>${cashMarkup}</td><td data-numeric><span class="metric-main">${percent(row.avg_core_return_pct)}</span><small class="metric-sub">${escapeHtml(avgRetSub)}</small></td><td data-numeric>${shareChangeCell(row)}</td><td data-numeric>${amountMarkup(returned, null)}${returnRatio}</td></tr>`;
}

const PROFIT_COLUMNS = [
  { label: "colCompany" },
  { label: "colProfitRank", key: "global_profit_rank" },
  { label: "colNetProfit", key: "net_income_usd_mn" },
  { label: "colGrossMargin", key: "gross_margin_pct" },
  { label: "colNetMargin", key: "net_margin_pct" },
  { label: "colCoreReturn", key: "core_return_pct" },
  { label: "colCashQuality", key: "ocf_to_ni_ratio" },
];
const CAPITAL_COLUMNS = [
  { label: "colCompany" },
  { label: "colHealthRank", key: "global_health_rank" },
  { label: "colHealth", key: "health_score_latest" },
  { label: "colNetCash", key: "net_cash_usd_mn" },
  { label: "colAvgReturn", key: "avg_core_return_pct" },
  { label: "colShareChange", key: "share_count_change_pct" },
  { label: "colCapitalReturn", key: "cum_capital_return_usd_mn" },
];

function currentFilters(overrides = {}) {
  return {
    query: state.query,
    indexPool: state.indexPool,
    market: state.market,
    track: state.track,
    sector: state.sector,
    compounderOnly: state.compounderOnly,
    ...overrides,
  };
}

function emptyRow(colspan) {
  return `<tr><td colspan="${colspan}" class="empty-cell"><strong>${escapeHtml(t("emptyTitle"))}</strong><p>${escapeHtml(t("emptyBody"))}</p><button type="button" class="vault-button" data-reset-filters>${escapeHtml(t("resetFilters"))}</button></td></tr>`;
}

function paginationTokens(current, total) {
  if (total <= 7) return Array.from({ length: total }, (_, index) => index + 1);
  const pages = new Set([1, total, current - 1, current, current + 1]);
  const valid = [...pages].filter((page) => page >= 1 && page <= total).sort((a, b) => a - b);
  const tokens = [];
  valid.forEach((page, index) => {
    if (index && page - valid[index - 1] > 1) tokens.push("…");
    tokens.push(page);
  });
  return tokens;
}

function renderPagination(page) {
  byId("pagination-summary").textContent = text("paginationSummary", { start: page.start, end: page.end, total: page.total });
  const parts = [`<button type="button" data-page="${page.page - 1}" aria-label="${escapeHtml(t("previousPage"))}" ${page.page <= 1 ? "disabled" : ""}>‹</button>`];
  for (const token of paginationTokens(page.page, page.totalPages)) {
    if (token === "…") parts.push('<span class="page-ellipsis" aria-hidden="true">…</span>');
    else parts.push(`<button type="button" data-page="${token}" aria-label="${escapeHtml(text("pageLabel", { page: token }))}" ${token === page.page ? 'aria-current="page"' : ""}>${token}</button>`);
  }
  parts.push(`<button type="button" data-page="${page.page + 1}" aria-label="${escapeHtml(t("nextPage"))}" ${page.page >= page.totalPages ? "disabled" : ""}>›</button>`);
  byId("page-buttons").innerHTML = parts.join("");
}

function buildSectorFilters() {
  if (!state.dataset) return;
  const sectors = Array.isArray(state.dataset.sectors) ? state.dataset.sectors : [];
  byId("sector-filters").innerHTML = [
    `<button type="button" data-sector="ALL"><span>${escapeHtml(t("allSectors"))}</span> <b data-sector-count="ALL">0</b></button>`,
    ...sectors.map((sector) => `<button type="button" data-sector="${escapeHtml(sector.code)}"><span>${escapeHtml(sectorName(sector.code))}</span> <b data-sector-count="${escapeHtml(sector.code)}">0</b></button>`),
  ].join("");
}

function renderFilterCounts() {
  const rows = state.companies;
  const indexCounts = countRowsByIndex(filterRows(rows, currentFilters({ indexPool: "ALL" })));
  const marketCounts = countRowsBy(filterRows(rows, currentFilters({ market: "ALL" })), "market");
  const trackCounts = countRowsBy(filterRows(rows, currentFilters({ track: "ALL" })), "track");
  const sectorCounts = countRowsBy(filterRows(rows, currentFilters({ sector: "ALL" })), "sector_code");

  byId("index-count-all").textContent = indexCounts.ALL || 0;
  byId("index-count-tier1").textContent = indexCounts.TIER1 || 0;
  byId("index-count-sp500").textContent = indexCounts.SP500 || 0;
  byId("index-count-hsi").textContent = indexCounts.HSI || 0;
  byId("index-count-curated").textContent = indexCounts.CURATED || 0;

  byId("market-count-all").textContent = marketCounts.ALL || 0;
  byId("market-count-us").textContent = marketCounts.US || 0;
  byId("market-count-hk").textContent = marketCounts.HKEX || 0;

  byId("track-count-all").textContent = trackCounts.ALL || 0;
  byId("track-count-general").textContent = trackCounts.GENERAL || 0;
  byId("track-count-financial").textContent = trackCounts.FINANCIAL || 0;
  byId("track-count-reit").textContent = trackCounts.REIT || 0;
  byId("track-count-utility").textContent = trackCounts.UTILITY || 0;

  document.querySelectorAll("[data-sector-count]").forEach((node) => {
    node.textContent = sectorCounts[node.dataset.sectorCount] || 0;
  });

  const candidates = filterRows(rows, currentFilters({ compounderOnly: false })).filter((row) => Number(row.is_buffett_compounder) === 1);
  byId("candidate-count").textContent = candidates.length;

  document.querySelectorAll("[data-index-pool]").forEach((button) => {
    const active = button.dataset.indexPool === state.indexPool;
    button.classList.toggle("is-active", active);
    button.setAttribute("aria-pressed", String(active));
  });
  document.querySelectorAll("[data-market]").forEach((button) => {
    const active = button.dataset.market === state.market;
    button.classList.toggle("is-active", active);
    button.setAttribute("aria-pressed", String(active));
  });
  document.querySelectorAll("[data-track]").forEach((button) => {
    const active = button.dataset.track === state.track;
    button.classList.toggle("is-active", active);
    button.setAttribute("aria-pressed", String(active));
  });
  document.querySelectorAll("[data-sector]").forEach((button) => {
    const active = button.dataset.sector === state.sector;
    button.classList.toggle("is-active", active);
    button.setAttribute("aria-pressed", String(active));
  });
  document.querySelectorAll("[data-currency]").forEach((button) => {
    const active = button.dataset.currency === state.currency;
    button.classList.toggle("is-active", active);
    button.setAttribute("aria-pressed", String(active));
  });
}

function renderExplorer({ focusPage = false } = {}) {
  if (!state.dataset || state.route === "sandbox") return;
  const route = state.route;
  const filtered = filterRows(state.companies, currentFilters());
  const sorted = sortRows(filtered, state.sort[route].key, state.sort[route].direction);
  const page = paginateRows(sorted, { page: state.pages[route], pageSize: state.pageSize });
  state.pages[route] = page.page;
  renderFilterCounts();
  const isProfit = route === "profit";
  byId(`${route}-thead`).innerHTML = headerMarkup(route, isProfit ? PROFIT_COLUMNS : CAPITAL_COLUMNS);
  byId(`${route}-tbody`).innerHTML = page.items.length
    ? page.items.map((row, index) => isProfit ? profitRow(row, index, page.start) : capitalRow(row, index, page.start)).join("")
    : emptyRow(isProfit ? PROFIT_COLUMNS.length : CAPITAL_COLUMNS.length);
  renderPagination(page);
  if (focusPage) byId("page-buttons").querySelector(`[data-page="${page.page}"]`)?.focus();
}

function renderMetadata() {
  const data = state.dataset;
  if (!data) return;
  const count = Number(data.companyCount) || state.companies.length;
  const marketCounts = countRowsBy(state.companies, "market");
  const audited = state.companies.filter((row) => row.trust_tier === "TIER1").length;
  const annualRecords = Number(data.qualitySummary?.annualRecordCount)
    || state.companies.reduce((sum, row) => sum + (Number(row.years_count) || 0), 0);

  byId("hero-company-count").textContent = number(count, 0);
  byId("hero-us-count").textContent = number(marketCounts.US || data.marketBreakdown?.US, 0);
  byId("hero-hk-count").textContent = number(marketCounts.HKEX || data.marketBreakdown?.HKEX, 0);
  byId("hero-tier1-count").textContent = number(audited, 0);
  byId("schema-version").textContent = `SCHEMA ${data.schemaVersion || "2.0"}`;
  const span = Array.isArray(data.fiscalYearSpan) ? data.fiscalYearSpan : [];
  byId("hero-fy-span").textContent = span.length >= 2 ? `FY${span[0]}–${String(span.at(-1)).slice(-2)}` : "—";
  let generated = data.generatedAtUtc || "—";
  const parsedDate = new Date(generated);
  if (!Number.isNaN(parsedDate.getTime())) {
    generated = parsedDate.toLocaleString(currentLanguage() === "en" ? "en-HK" : "zh-HK", { timeZone: "UTC", hour12: false });
  }
  byId("generated-at").textContent = text("generatedAt", { date: generated });
  byId("quality-companies").textContent = number(count, 0);
  byId("quality-audited").textContent = number(audited, 0);
  byId("quality-years").textContent = number(annualRecords, 0);
  byId("dataset-status").textContent = text("loadedStatus", {
    companies: number(count, 0),
    years: number(annualRecords, 0),
    audited: number(audited, 0),
  });
}

/* ---------------- Layer 2 On-Demand Dossier Drawer ---------------- */

function getCachedDetail(ticker) {
  if (!state.detailCache.has(ticker)) return null;
  const value = state.detailCache.get(ticker);
  state.detailCache.delete(ticker);
  state.detailCache.set(ticker, value);
  return value;
}

function setCachedDetail(ticker, value) {
  if (state.detailCache.has(ticker)) state.detailCache.delete(ticker);
  state.detailCache.set(ticker, value);
  if (state.detailCache.size > DETAIL_CACHE_LIMIT) {
    const oldest = state.detailCache.keys().next().value;
    if (oldest) state.detailCache.delete(oldest);
  }
}

function buildSparklineMarkup(annuals) {
  const pointsData = (Array.isArray(annuals) ? annuals : [])
    .filter((item) => item.healthScore !== null && item.healthScore !== undefined && Number.isFinite(Number(item.healthScore)))
    .sort((a, b) => Number(a.fiscalYear) - Number(b.fiscalYear));
  if (!pointsData.length) return `<p class="text-muted">${escapeHtml(t("noData"))}</p>`;
  const width = 220;
  const height = 68;
  const topPad = 16;
  const bottomPad = 14;
  const plotH = height - topPad - bottomPad;
  const points = pointsData.map((point, index) => {
    const x = pointsData.length === 1 ? width / 2 : 14 + index * ((width - 28) / (pointsData.length - 1));
    const score = Math.min(100, Math.max(0, Number(point.healthScore)));
    const y = topPad + ((100 - score) / 100) * plotH;
    return { ...point, x, y };
  });
  const poly = points.map((p) => `${p.x.toFixed(1)},${p.y.toFixed(1)}`).join(" ");
  const circles = points.map((p) => `<circle cx="${p.x.toFixed(1)}" cy="${p.y.toFixed(1)}" r="3.4"/>`).join("");
  const guides = `<line class="spark-guide" x1="8" x2="${width - 8}" y1="${topPad}" y2="${topPad}"/><line class="spark-guide" x1="8" x2="${width - 8}" y1="${topPad + plotH / 2}" y2="${topPad + plotH / 2}"/><line class="spark-guide" x1="8" x2="${width - 8}" y1="${topPad + plotH}" y2="${topPad + plotH}"/>`;
  const labels = pointsData.map((p) => `FY${String(p.fiscalYear).slice(-2)}: <strong>${number(p.healthScore, 1)}</strong>`).join(" → ");
  return `<div class="drawer-spark-card"><div><span class="health-scores">${labels}</span></div><svg class="health-spark" style="width:${width}px;height:${height}px;flex:0 0 ${width}px" viewBox="0 0 ${width} ${height}" aria-hidden="true">${guides}<polyline points="${poly}"/>${circles}</svg></div>`;
}

function renderDrawerDetail(row, detail) {
  const meta = detail.meta || {};
  const annuals = Array.isArray(detail.annuals) ? [...detail.annuals].sort((a, b) => Number(b.fiscalYear) - Number(a.fiscalYear)) : [];
  const snap = detail.snapshot || (row.share_price !== null && row.share_price !== undefined ? {
    snapshotDate: row.snapshot_date || state.dataset?.snapshotDate || "—",
    sharePrice: row.share_price,
    tradingCurrency: row.trading_currency,
    marketCapUsdMn: row.market_cap_usd_mn,
    peTtm: row.reference_multiple_pe,
    pbLatest: row.pb_latest,
    pfcfLatest: row.pfcf_latest,
    dividendYieldPct: row.dividend_yield_pct,
  } : null);
  const isTier1 = row.trust_tier === "TIER1";
  const trustText = localize(meta.trustBoundary) || (isTier1 ? t("drawerTrustTier1") : t("drawerTrustTier2"));
  const useNative = state.currency === "native";
  const ccy = useNative ? (meta.reportingCurrency || row.reporting_currency || "USD") : "USD";
  const pickVal = (item, usdKey, nativeKey) => (useNative && item[nativeKey] !== null && item[nativeKey] !== undefined ? item[nativeKey] : item[usdKey]);

  const snapHtml = snap ? `
    <h3 class="drawer-section-title">${escapeHtml(t("drawerSnapshotTitle"))} (${escapeHtml(snap.snapshotDate || "—")})</h3>
    <dl class="drawer-snap-grid">
      <div><dt>${escapeHtml(t("drawerSnapPrice"))}</dt><dd>${escapeHtml(snap.tradingCurrency || row.trading_currency)} ${number(snap.sharePrice, 2)}</dd></div>
      <div><dt>${escapeHtml(t("drawerSnapMcap"))}</dt><dd>${number(snap.marketCapUsdMn, 1)}</dd></div>
      <div><dt>${escapeHtml(t("drawerSnapPe"))}</dt><dd>${multiple(snap.peTtm, 1)}</dd></div>
      <div><dt>${escapeHtml(t("drawerSnapPb"))}</dt><dd>${multiple(snap.pbLatest, 2)}</dd></div>
      <div><dt>${escapeHtml(t("drawerSnapPfcf"))}</dt><dd>${multiple(snap.pfcfLatest, 1)}</dd></div>
      <div><dt>${escapeHtml(t("drawerSnapYield"))}</dt><dd>${percent(snap.dividendYieldPct, 2)}</dd></div>
    </dl>
  ` : "";

  const ledgerRows = annuals.map((item) => {
    const rev = pickVal(item, "revenueUsdMn", "revenueNativeMn");
    const op = pickVal(item, "operatingIncomeUsdMn", "operatingIncomeNativeMn");
    const ni = pickVal(item, "netIncomeUsdMn", "netIncomeNativeMn");
    const ocf = pickVal(item, "ocfUsdMn", "ocfNativeMn");
    const fcf = pickVal(item, "fcfUsdMn", "fcfNativeMn");
    const cash = pickVal(item, "cashAndStUsdMn", "cashAndStNativeMn");
    const debt = pickVal(item, "totalDebtUsdMn", "totalDebtNativeMn");
    const equity = pickVal(item, "totalEquityUsdMn", "totalEquityNativeMn");
    const divVal = Number(pickVal(item, "dividendsPaidUsdMn", "dividendsPaidNativeMn") || 0);
    const buyVal = Number(pickVal(item, "buybacksUsdMn", "buybacksNativeMn") || 0);
    const payout = divVal + buyVal;
    const retStr = `${percent(item.roePct, 1)} / ${percent(item.roicPct, 1)}`;
    return `<tr>
      <td><strong>FY${escapeHtml(item.fiscalYear)}</strong><br><small class="text-muted">${escapeHtml(item.periodEndDate || "—")}</small></td>
      <td>${number(rev, 1)}</td>
      <td>${number(op, 1)}</td>
      <td>${number(ni, 1)}</td>
      <td>${number(ocf, 1)}</td>
      <td>${number(fcf, 1)}</td>
      <td>${number(cash, 1)} / ${number(debt, 1)}</td>
      <td>${number(equity, 1)}</td>
      <td>${escapeHtml(retStr)}</td>
      <td>${number(payout, 1)}</td>
      <td><strong>${number(item.healthScore, 1)}</strong></td>
    </tr>`;
  }).join("");

  const localizeDataSource = (raw) => {
    const key = String(raw || "").trim().toUpperCase();
    const en = currentLanguage() === "en";
    const map = {
      AUDITED_WORKBENCH: en ? "Audited Workbench (Primary Filing)" : "深度精审工作台（一手年报）",
      SEC_EDGAR_XBRL: en ? "SEC EDGAR Official XBRL (10-K / 20-F)" : "SEC EDGAR 官方 XBRL 年报",
      SEC_EDGAR_HYBRID: en ? "SEC EDGAR + Field Supplementation" : "SEC EDGAR 年报（含字段补全）",
      YFINANCE: en ? "Public Filing Feed (Standardized)" : "公开财报数据源（标准清洗）",
      YFINANCE_FALLBACK: en ? "Public Filing Feed (Single-Source)" : "公开财报数据源（单源兜底）",
    };
    const out = map[key] || raw || "—";
    return currentLanguage() === "tc" ? toTraditionalHK(out) : out;
  };

  const localizeQualityGrade = (raw) => {
    const key = String(raw || "").trim().toUpperCase();
    const en = currentLanguage() === "en";
    const map = {
      GOLD_AUDITED: en ? "Gold Audited (Tier 1)" : "黄金精审（一级核验）",
      PASS_CLEAN: en ? "Clean Pass (Verified)" : "洁净通过（自动质检）",
      PASS_PARTIAL: en ? "Partial Pass (With Notes)" : "部分通过（附口径备注）",
    };
    const out = map[key] || raw || "—";
    return currentLanguage() === "tc" ? toTraditionalHK(out) : out;
  };

  const localizeAuditNote = (rawNote) => {
    if (!rawNote) return "";
    const en = currentLanguage() === "en";
    const parts = String(rawNote).split(/\s*[;；]\s*/).map((s) => s.trim()).filter(Boolean);
    const cleaned = [];
    for (const part of parts) {
      if (/^ModuleNotFoundError:/i.test(part)) continue;
      if (en) {
        let out = part
          .replace(/^DataQualityError:\s*/i, "")
          .replace(/^Quantime\s+/i, "Snapshot ");
        if (!cleaned.includes(out)) cleaned.push(out);
        continue;
      }
      const zhRules = [
        [/^DataQualityError:\s*[A-Z0-9._-]+:\s*fewer than three unique annual records$/i, () => "SEC 完整年度周期不足 3 期，已切换连续单源财报口径"],
        [/^DataQualityError:\s*No complete annual SEC periods after form, duration, unit and instant-date filters$/i, () => "SEC 年度周期未通过完整性筛查，已切换单一公开财报口径"],
        [/^FY(\d{4}) and earlier shares split-adjusted by ([\d.]+)x$/i, (_, y, m) => `FY${y} 及更早年度股本已按 ${m} 倍拆股口径回溯调整`],
        [/^FY(\d{4}): REIT (\d+)-year net-loss NAV erosion adjustment \((-?[\d.]+) pts\)$/i, (_, y, n, pts) => `FY${y}：REIT 连续 ${n} 年净亏损触发净资产侵蚀扣分（${pts} 分）`],
        [/^FY(\d{4}): REIT persistent net-loss NAV erosion adjustment \((-?[\d.]+) pts\)$/i, (_, y, pts) => `FY${y}：REIT 持续净亏损触发净资产侵蚀扣分（${pts} 分）`],
        [/^FY(\d{4}): ROIC uses documented tax-rate assumption ([\d.]+)%$/i, (_, y, r) => `FY${y}：ROIC 采用披露税率假设（${r}%）`],
        [/^FY(\d{4}): capex\/FCF unavailable$/i, (_, y) => `FY${y}：资本开支 / 自由现金流未单独披露`],
        [/^FY(\d{4}): comparable diluted shares unavailable$/i, (_, y) => `FY${y}：可比摊薄股本暂缺`],
        [/^FY(\d{4}): gross profit inconsistent with operating income suppressed$/i, (_, y) => `FY${y}：毛利与营业利润口径冲突，已留空处理`],
        [/^FY(\d{4}): historical tax unavailable$/i, (_, y) => `FY${y}：历史所得税数据暂缺`],
        [/^FY(\d{4}): implausible gross margin \((-?[\d.]+)%\) suppressed$/i, (_, y, g) => `FY${y}：异常毛利率（${g}%）已留空防失真`],
        [/^FY(\d{4}): negative-equity ROE not applicable$/i, (_, y) => `FY${y}：股东权益为负，ROE 不适用`],
        [/^FY(\d{4}): thin-equity ROE \((-?[\d.]+)%\) suppressed$/i, (_, y, r) => `FY${y}：极薄权益导致失真 ROE（${r}%）已留空处理`],
        [/^Annual periods restricted to 10-K\/20-F filings$/i, () => "年度周期严格限定为 10-K / 20-F 正式年报"],
        [/^CapEx uses capexPaidCash$/i, () => "资本开支采用现金流量表实际支付口径"],
        [/^FCF is uniform OCF-CapEx, not issuer-defined FCF$/i, () => "自由现金流统一按「经营现金流 − 资本开支」口径计算，非管理层自定义口径"],
        [/^Incomplete Yahoo annual periods excluded:\s*(.+)$/i, (_, yrs) => `已剔除不完整财年记录：${yrs}`],
        [/^Market cap uses compatibility snapshot shares$/i, () => "市值采用快照兼容股本口径计算"],
        [/^Period-end dates use the issuer fiscal calendar$/i, () => "报告期末日期遵循公司自有财年日历"],
        [/^Quantime share count normalized to trading-class equivalent \(marketCap \/ sharePrice\)$/i, () => "股本按交易类别口径标准化（市值 ÷ 股价）"],
        [/^ROIC uses transparent ([\d.]+)% fallback$/i, (_, r) => `ROIC 计算采用透明 ${r}% 默认有效税率`],
        [/^Reporting currency updated from universe default ([A-Z]+) to source value ([A-Z]+)$/i, (_, fromC, toC) => `财报记账币种已依原表从默认 ${fromC} 校准为 ${toC}`],
        [/^SEC annual records require field-level supplementation$/i, () => "SEC 年报记录已由公开市场数据做字段级补全"],
        [/^SEC gateway revenue double-counted \(~([\d.]+)x verified filings\)$/i, (_, x) => `SEC 通道营收存在约 ${x} 倍重复汇总，已改采核验单源`],
        [/^SEC gateway transport used when direct companyfacts access was unavailable$/i, () => "直连通道不可用时已通过 SEC 备用通道拉取年报"],
        [/^SEC\/Yahoo revenue diverged >([\d.]+)% on overlapping years$/i, (_, p) => `跨源重叠年份营收差异超过 ${p}%，已改用单一来源防拼接失真`],
        [/^SMIC yfinance financialCurrency RMB overridden to USD per its HKEX (FY\d{4}) annual report$/i, (_, fy) => `中芯国际财报记账币种已依港交所 ${fy} 年报由 RMB 校准为 USD`],
        [/^audited financial values remain unchanged$/i, () => "经深度精审的核心财务原数保持不变"],
        [/^check period-end versus weighted-average basis$/i, () => "股本请关注期末口径与加权平均口径差异"],
        [/^latest filed values prevail$/i, () => "同一财年存在修订时以最新披露年报为准"],
        [/^switching to single-source Yahoo$/i, () => "已切换至单一公开财报源以维持跨年口径一致"],
        [/^universe reportingCurrency used$/i, () => "记账币种沿用数据库预设币种"],
        [/^used single-source Yahoo to prevent field-splicing distortion$/i, () => "采用单一公开财报源以防止跨源字段拼接失真"],
        [/^yfinance financialCurrency absent$/i, () => "上游未标注记账币种"],
      ];
      let translated = part;
      for (const [re, fn] of zhRules) {
        const match = part.match(re);
        if (match) {
          translated = fn(...match);
          break;
        }
      }
      if (currentLanguage() === "tc") translated = toTraditionalHK(translated);
      if (!cleaned.includes(translated)) cleaned.push(translated);
    }
    if (!cleaned.length) {
      const fallback = en ? "Standardized via public filing data pipeline." : "已通过标准公开财报数据管线完成清洗与口径校验。";
      return currentLanguage() === "tc" ? toTraditionalHK(fallback) : fallback;
    }
    return cleaned.join(en ? "; " : "；");
  };

  const localizedAuditNote = localizeAuditNote(meta.auditNote);
  const auditNote = localizedAuditNote
    ? `<h3 class="drawer-section-title">${escapeHtml(t("drawerAuditNoteTitle"))}</h3><p class="drawer-audit-note">${escapeHtml(localizedAuditNote)}</p>`
    : "";

  byId("drawer-body").innerHTML = `
    <div class="drawer-trust-banner ${isTier1 ? "drawer-trust-banner--tier1" : "drawer-trust-banner--tier2"}">
      <strong>${escapeHtml(t(isTier1 ? "drawerTrustTier1" : "drawerTrustTier2"))}</strong>
      <p>${escapeHtml(trustText)}</p>
    </div>
    <dl class="drawer-meta-grid">
      <div><dt>${escapeHtml(t("drawerSourceLabel"))}</dt><dd>${escapeHtml(localizeDataSource(meta.dataSource || row.data_source))}</dd></div>
      <div><dt>${escapeHtml(t("drawerGradeLabel"))}</dt><dd>${escapeHtml(localizeQualityGrade(meta.qualityGrade || row.quality_grade))}</dd></div>
      <div><dt>${escapeHtml(t("drawerStdLabel"))}</dt><dd>${escapeHtml(meta.accountingStd || row.accounting_std || "—")}</dd></div>
      <div><dt>${escapeHtml(t("drawerCurrencyLabel"))}</dt><dd>${escapeHtml(`${meta.reportingCurrency || row.reporting_currency} / ${meta.tradingCurrency || row.trading_currency}`)}</dd></div>
    </dl>
    ${snapHtml}
    <h3 class="drawer-section-title">${escapeHtml(t("drawerSparkTitle"))}</h3>
    ${buildSparklineMarkup(annuals)}
    <h3 class="drawer-section-title">${escapeHtml(t("drawerLedgerTitle"))} · ${escapeHtml(ccy)} mn</h3>
    <div class="drawer-ledger-wrap">
      <table class="drawer-ledger-table">
        <thead>
          <tr>
            <th>${escapeHtml(t("drawerColFy"))}</th>
            <th>${escapeHtml(t("drawerColRev"))}</th>
            <th>${escapeHtml(t("drawerColOp"))}</th>
            <th>${escapeHtml(t("drawerColNi"))}</th>
            <th>${escapeHtml(t("drawerColOcf"))}</th>
            <th>${escapeHtml(t("drawerColFcf"))}</th>
            <th>${escapeHtml(t("drawerColCashDebt"))}</th>
            <th>${escapeHtml(t("drawerColEquity"))}</th>
            <th>${escapeHtml(t("drawerColRet"))}</th>
            <th>${escapeHtml(t("drawerColPayout"))}</th>
            <th>${escapeHtml(t("drawerColHealth"))}</th>
          </tr>
        </thead>
        <tbody>${ledgerRows}</tbody>
      </table>
    </div>
    ${auditNote}
  `;
}

async function openCompanyDrawer(ticker, triggerEl = null) {
  const row = state.companiesByTicker.get(ticker);
  if (!row) return;
  state.drawer.ticker = ticker;
  state.drawer.returnFocusEl = triggerEl || document.activeElement;

  const drawer = byId("company-drawer");
  byId("drawer-company-name").textContent = companyName(row);
  const indices = Array.isArray(row.indices) && row.indices.length ? ` · ${row.indices.join(" / ")}` : "";
  byId("drawer-company-sub").textContent = `${row.ticker} · ${row.market} · ${regimeLabel(row)} · ${sectorName(row.sector_code)}${indices}`;

  const wbLink = byId("drawer-workbench-link");
  if (Number(row.has_deep_dive) === 1) {
    const candidate = typeof row.deep_dive_url === "string" ? row.deep_dive_url.trim() : "";
    wbLink.href = isSafeWorkbenchHref(candidate)
      ? candidate
      : `../workbench/?ticker=${encodeURIComponent(row.ticker)}`;
    wbLink.hidden = false;
  } else {
    wbLink.hidden = true;
  }

  drawer.hidden = false;
  document.body.style.overflow = "hidden";
  byId("drawer-close-btn").focus();

  const cached = getCachedDetail(ticker);
  if (cached) {
    renderDrawerDetail(row, cached);
    return;
  }

  byId("drawer-body").innerHTML = `<div class="vault-state vault-state--loading" style="margin:12px 0"><span class="vault-loader" aria-hidden="true"></span><div><p>${escapeHtml(t("drawerLoading"))}</p></div></div>`;
  try {
    const detailPath = row.detail_path || `details/${row.market === "US" ? "us" : "hk"}/${row.ticker}.json`;
    const response = await fetch(`./data/${detailPath}`, { cache: "no-cache" });
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    const detail = await response.json();
    setCachedDetail(ticker, detail);
    if (state.drawer.ticker === ticker) renderDrawerDetail(row, detail);
  } catch (error) {
    if (state.drawer.ticker === ticker) {
      byId("drawer-body").innerHTML = `<div class="vault-state vault-state--error" style="margin:12px 0"><div><p>${escapeHtml(t("drawerError"))} (${escapeHtml(error instanceof Error ? error.message : String(error))})</p></div></div>`;
    }
  }
}

function closeCompanyDrawer() {
  const drawer = byId("company-drawer");
  if (drawer.hidden) return;
  drawer.hidden = true;
  document.body.style.overflow = "";
  state.drawer.ticker = null;
  if (state.drawer.returnFocusEl && typeof state.drawer.returnFocusEl.focus === "function") {
    state.drawer.returnFocusEl.focus();
  }
}

/* ---------------- Sandbox ---------------- */

function selectedCompany() {
  return state.companiesByTicker.get(state.selectedTicker) || null;
}

function clamp(value, minimum, maximum, fallback) {
  const parsed = Number(value);
  return Number.isFinite(parsed) ? Math.min(maximum, Math.max(minimum, parsed)) : fallback;
}

function closeCompanyOptions(restore = false) {
  byId("company-options").hidden = true;
  byId("sandbox-company").setAttribute("aria-expanded", "false");
  byId("sandbox-company").removeAttribute("aria-activedescendant");
  if (restore && selectedCompany()) {
    const company = selectedCompany();
    byId("sandbox-company").value = `${company.ticker} · ${companyName(company)}`;
  }
}

function renderCompanyOptions() {
  const matches = filterRows(state.companies, { query: state.companyQuery }).slice(0, 80);
  state.companyOptionTickers = matches.map((row) => row.ticker);
  if (state.companyActiveIndex >= matches.length) state.companyActiveIndex = Math.max(0, matches.length - 1);
  const activeTicker = matches[state.companyActiveIndex]?.ticker;
  byId("company-options").innerHTML = matches.length
    ? matches.map((row, index) => `<button id="company-option-${index}" type="button" role="option" tabindex="-1" data-company-ticker="${escapeHtml(row.ticker)}" aria-selected="${row.ticker === state.selectedTicker}" class="company-option ${row.ticker === activeTicker ? "is-active" : ""}"><strong>${escapeHtml(companyName(row))}</strong><small>${escapeHtml(row.ticker)} · ${escapeHtml(row.market)} · ${escapeHtml(regimeLabel(row))} · ${escapeHtml(sectorName(row.sector_code))}</small></button>`).join("")
    : `<p class="company-options-empty">${escapeHtml(t("noCompanyMatches"))}</p>`;
  if (activeTicker) byId("sandbox-company").setAttribute("aria-activedescendant", `company-option-${state.companyActiveIndex}`);
  else byId("sandbox-company").removeAttribute("aria-activedescendant");
}

function openCompanyOptions() {
  byId("company-options").hidden = false;
  byId("sandbox-company").setAttribute("aria-expanded", "true");
  renderCompanyOptions();
}

function updateCompanyActiveOption() {
  const buttons = byId("company-options").querySelectorAll("[data-company-ticker]");
  buttons.forEach((button, index) => button.classList.toggle("is-active", index === state.companyActiveIndex));
  const active = buttons[state.companyActiveIndex];
  if (active) {
    byId("sandbox-company").setAttribute("aria-activedescendant", active.id);
    active.scrollIntoView({ block: "nearest" });
  }
}

function loadCompanyBaseline() {
  const company = selectedCompany();
  if (!company) return;
  const rawEntryPe = Number(company.reference_multiple_pe);
  const lossMaking = company.net_income_usd_mn !== null && company.net_income_usd_mn !== undefined && Number(company.net_income_usd_mn) <= 0;
  state.entryPeAssumed = lossMaking
    || company.reference_multiple_pe === null || company.reference_multiple_pe === undefined
    || !Number.isFinite(rawEntryPe) || rawEntryPe <= 0 || rawEntryPe > 150;
  state.entryPe = state.entryPeAssumed ? 18 : clamp(rawEntryPe, 1, 150, 18);
  state.sandbox = {
    years: 5,
    growthPct: clamp(company.hist_revenue_cagr_pct, -5, 30, 8),
    buybackShrinkPct: clamp(company.hist_annual_buyback_shrink_pct, -3, 8, 0),
    dividendYieldPct: clamp(company.dividend_yield_pct, 0, 10, 0),
    exitPe: clamp(state.entryPe, 8, 45, 18),
  };
  const fields = {
    years: state.sandbox.years,
    growthPct: state.sandbox.growthPct,
    buybackShrinkPct: state.sandbox.buybackShrinkPct,
    dividendYieldPct: state.sandbox.dividendYieldPct,
    exitPe: state.sandbox.exitPe,
  };
  for (const [field, value] of Object.entries(fields)) {
    const input = document.querySelector(`[data-sandbox-field="${field}"]`);
    if (!input) continue;
    input.value = value;
    state.sandbox[field] = input.valueAsNumber;
  }
  renderSandbox();
}

function selectCompany(ticker) {
  if (!state.companiesByTicker.has(ticker)) return;
  state.selectedTicker = ticker;
  state.companyQuery = "";
  closeCompanyOptions(true);
  loadCompanyBaseline();
}

function renderBaseMetrics() {
  const company = selectedCompany();
  if (!company) {
    byId("sandbox-base-metrics").innerHTML = `<div><span>${escapeHtml(t("noData"))}</span></div>`;
    byId("entry-pe-assumption").hidden = true;
    return;
  }
  const metrics = [
    [t("baseFiscalYear"), company.base_fiscal_year ? `FY${company.base_fiscal_year}` : "—"],
    [t("baseProfit"), number(company.base_compounding_profit_usd_mn)],
    [t("entryPe"), state.entryPeAssumed ? "—" : multiple(state.entryPe, 1)],
    [t("historicalGrowth"), percent(company.hist_revenue_cagr_pct, 2)],
    [t("historicalShrink"), percent(company.hist_annual_buyback_shrink_pct, 2)],
    [t("historicalDividend"), percent(company.dividend_yield_pct, 2)],
  ];
  byId("sandbox-base-metrics").innerHTML = metrics.map(([label, value]) => `<div><dt>${escapeHtml(label)}</dt><dd>${escapeHtml(value)}</dd></div>`).join("");
  const assumption = byId("entry-pe-assumption");
  assumption.hidden = !state.entryPeAssumed;
  assumption.textContent = state.entryPeAssumed
    ? text("assumedEntryPe", { value: multiple(state.entryPe, 1) })
    : "";
}

function renderDrivers(contributions) {
  const drivers = [
    ["driverBusiness", contributions.businessGrowth],
    ["driverBuyback", contributions.buybackShrink],
    ["driverDividends", contributions.dividends],
    ["driverValuation", contributions.valuationChange],
  ];
  const maximum = Math.max(0.01, ...drivers.map(([, value]) => Math.abs(value)));
  byId("driver-bars").innerHTML = drivers.map(([labelKey, value]) => {
    const isNeutral = !Number.isFinite(value) || Math.abs(value) < 0.05;
    const width = isNeutral ? 0 : (Math.abs(value) / maximum) * 48;
    const left = isNeutral ? 50 : (value >= 0 ? 50 : 50 - width);
    const displayText = isNeutral ? "0.0x" : multiple(value, 2, true);
    const toneClass = isNeutral ? "text-muted" : (value >= 0 ? "text-positive" : "text-negative");
    const barClass = isNeutral ? "" : (value >= 0 ? "is-positive" : "is-negative");
    const label = `${t(labelKey)}: ${displayText}`;
    return `<div class="driver-row" role="img" aria-label="${escapeHtml(label)}"><div class="driver-meta"><span>${escapeHtml(t(labelKey))}</span><strong class="${toneClass}">${escapeHtml(displayText)}</strong></div><div class="driver-track" aria-hidden="true"><span class="driver-zero"></span><span class="driver-bar ${barClass}" style="--bar-left:${left.toFixed(2)}%;--bar-width:${width.toFixed(2)}%"></span></div></div>`;
  }).join("");
}

function renderSandbox() {
  if (!state.dataset) return;
  renderBaseMetrics();
  byId("output-years").textContent = text("yearsValue", { value: state.sandbox.years });
  byId("output-growth").textContent = percent(state.sandbox.growthPct, 1, true);
  byId("output-shrink").textContent = percent(state.sandbox.buybackShrinkPct, 1, true);
  byId("output-dividend").textContent = percent(state.sandbox.dividendYieldPct, 1);
  byId("output-exit").textContent = multiple(state.sandbox.exitPe, 1);
  const result = simulateCompounder({ ...state.sandbox, entryPe: state.entryPe });
  byId("result-total").textContent = multiple(result.totalValueMultiple, 2);
  byId("result-cagr").textContent = percent(result.totalReturnCagrPct, 1, true);
  byId("result-profit").textContent = multiple(result.profitRatio, 2);
  byId("result-eps").textContent = multiple(result.epsRatio, 2);
  byId("result-price").textContent = multiple(result.priceRatio, 2);
  renderDrivers(result.contributions);
}

/* ---------------- SQL Source & Lazy-Loaded SQLite Lab ---------------- */

const SQL_TOKEN_PATTERN = /(--[^\n]*|\/\*[\s\S]*?\*\/)|('(?:''|[^'])*')|(\b(?:CREATE|VIEW|AS|WITH|SELECT|FROM|LEFT|JOIN|ON|WHERE|GROUP|ORDER|PARTITION|BY|OVER|ROWS|BETWEEN|UNBOUNDED|PRECEDING|FOLLOWING|CURRENT|ROW|CASE|WHEN|THEN|ELSE|END|AND|OR|NOT|NULL|IS|IN|ASC|DESC|ROW_NUMBER|RANK|PERCENT_RANK|FIRST_VALUE|LAG|SUM|AVG|COALESCE|ROUND|POWER|LIMIT|WINDOW)\b)|(\b\d+(?:\.\d+)?\b)/gi;

function highlightSql(source) {
  let output = "";
  let cursor = 0;
  for (const match of source.matchAll(SQL_TOKEN_PATTERN)) {
    output += escapeHtml(source.slice(cursor, match.index));
    const className = match[1] ? "sql-comment" : match[2] ? "sql-string" : match[3] ? "sql-keyword" : "sql-number";
    output += `<span class="${className}">${escapeHtml(match[0])}</span>`;
    cursor = match.index + match[0].length;
  }
  return output + escapeHtml(source.slice(cursor));
}

function extractFormattedViews(sqlText) {
  const result = {};
  const patterns = {
    tab1: /CREATE\s+VIEW\s+vw_tab1_profit_power\b[\s\S]*?;/i,
    tab2: /CREATE\s+VIEW\s+vw_tab2_health_capital\b[\s\S]*?;/i,
    tab3: /CREATE\s+VIEW\s+vw_tab3_compounder_seed\b[\s\S]*?;/i,
  };
  for (const [key, pattern] of Object.entries(patterns)) {
    const match = sqlText.match(pattern);
    if (match) result[key] = match[0].trim();
  }
  return result;
}

function renderSql() {
  const source = state.sqlViewsFormatted?.[state.sqlView] || state.dataset?.sqlViewsSource?.[state.sqlView];
  const sql = typeof source === "string" && source.trim() ? source : t("sqlUnavailable");
  byId("sql-source-code").innerHTML = highlightSql(sql);
  document.querySelectorAll("[data-sql-view]").forEach((button) => {
    const active = button.dataset.sqlView === state.sqlView;
    button.setAttribute("aria-selected", String(active));
    button.tabIndex = active ? 0 : -1;
  });
}

function renderSqlLabStatus() {
  const node = byId("sql-lab-status");
  if (!node) return;
  const lab = state.sqlLab;
  node.classList.remove("is-ready", "is-error");
  if (lab.status === "idle") {
    node.textContent = t("sqlLabStatusIdle");
  } else if (lab.status === "loading") {
    node.textContent = t("sqlLabStatusLoading");
  } else if (lab.status === "wasm") {
    node.classList.add("is-ready");
    node.textContent = text("sqlLabStatusReadyWasm", { companies: number(lab.companyCount, 0), rows: number(lab.rowCount, 0) });
  } else if (lab.status === "fallback") {
    node.classList.add("is-ready");
    node.textContent = text("sqlLabStatusReadyFallback", { companies: number(lab.companyCount, 0), rows: number(lab.rowCount, 0) });
  } else {
    node.classList.add("is-error");
    node.textContent = text("sqlLabStatusError", { message: lab.error });
  }
}

function terminateSqlWorker(reasonMessage = null) {
  const lab = state.sqlLab;
  if (lab.worker) {
    try {
      lab.worker.terminate();
    } catch {
      // ignore termination error
    }
    lab.worker = null;
  }
  for (const [, pending] of lab.pendingQueries) {
    clearTimeout(pending.timer);
    pending.reject(new Error(reasonMessage || "SQL worker reset"));
  }
  lab.pendingQueries.clear();
  lab.promise = null;
  lab.status = "idle";
}

function initSqlWorker() {
  if (typeof Worker === "undefined") {
    return Promise.reject(new Error("Web Worker unavailable"));
  }
  return new Promise((resolve, reject) => {
    const worker = new Worker(SQL_WORKER_URL);
    let settled = false;
    const timer = setTimeout(() => {
      if (settled) return;
      settled = true;
      try {
        worker.terminate();
      } catch {
        // ignore
      }
      reject(new Error("SQLite worker init timeout"));
    }, SQL_INIT_TIMEOUT_MS);

    worker.onmessage = (event) => {
      const msg = event.data || {};
      if (!settled && msg.type === "ready") {
        settled = true;
        clearTimeout(timer);
        resolve({ worker, companyCount: msg.companyCount, rowCount: msg.rowCount, viewsText: msg.viewsText });
        return;
      }
      if (!settled && msg.type === "init-error") {
        settled = true;
        clearTimeout(timer);
        try {
          worker.terminate();
        } catch {
          // ignore
        }
        reject(new Error(msg.message || "SQLite worker failed to initialize"));
        return;
      }
      if (msg.type === "result" || msg.type === "error") {
        const pending = state.sqlLab.pendingQueries.get(msg.id);
        if (!pending) return;
        state.sqlLab.pendingQueries.delete(msg.id);
        clearTimeout(pending.timer);
        if (msg.type === "result") {
          pending.resolve(msg);
        } else {
          pending.reject(new Error(msg.message || "SQL execution failed"));
        }
      }
    };

    worker.onerror = (err) => {
      const message = err?.message || "SQLite worker error";
      if (!settled) {
        settled = true;
        clearTimeout(timer);
        try {
          worker.terminate();
        } catch {
          // ignore
        }
        reject(new Error(message));
        return;
      }
      terminateSqlWorker(message);
      renderSqlLabStatus();
    };

    worker.postMessage({ type: "init" });
  });
}

async function ensureSqlLabReady() {
  if (state.sqlLab.status === "wasm" && state.sqlLab.worker) return state.sqlLab;
  if (state.sqlLab.status === "fallback") return state.sqlLab;
  if (state.sqlLab.promise) return state.sqlLab.promise;

  state.sqlLab.status = "loading";
  renderSqlLabStatus();

  state.sqlLab.promise = (async () => {
    try {
      const ready = await initSqlWorker();
      state.sqlLab.worker = ready.worker;
      state.sqlLab.companyCount = ready.companyCount;
      state.sqlLab.rowCount = ready.rowCount;
      state.sqlLab.status = "wasm";
      if (ready.viewsText) {
        state.sqlViewsFormatted = extractFormattedViews(ready.viewsText);
        renderSql();
      }
      renderSqlLabStatus();
      return state.sqlLab;
    } catch {
      try {
        const [csvResp, viewsResp] = await Promise.all([
          fetch("./data/vault_clean_v2.csv", { cache: "no-cache" }),
          fetch("./sql/views_v2.sql", { cache: "no-cache" }),
        ]);
        if (!csvResp.ok) throw new Error(`HTTP ${csvResp.status} · vault_clean_v2.csv`);
        const [csvText, viewsText] = await Promise.all([
          csvResp.text(),
          viewsResp.ok ? viewsResp.text() : Promise.resolve(""),
        ]);
        if (viewsText) {
          state.sqlViewsFormatted = extractFormattedViews(viewsText);
          renderSql();
        }
        const parsed = parseCsv(csvText);
        const uniqueTickers = new Set(parsed.records.map((r) => r.ticker).filter(Boolean));
        state.sqlLab.csvRecords = parsed.records;
        state.sqlLab.companyCount = uniqueTickers.size;
        state.sqlLab.rowCount = parsed.records.length;
        state.sqlLab.status = "fallback";
        renderSqlLabStatus();
        return state.sqlLab;
      } catch (error) {
        state.sqlLab.status = "error";
        state.sqlLab.error = error instanceof Error ? error.message : String(error);
        state.sqlLab.promise = null;
        renderSqlLabStatus();
        return state.sqlLab;
      }
    }
  })();

  return state.sqlLab.promise;
}

function runWorkerSqlQuery(sqlText, timeoutMs = SQL_QUERY_TIMEOUT_MS) {
  const lab = state.sqlLab;
  if (!lab.worker) return Promise.reject(new Error("SQLite worker not active"));
  const id = lab.nextQueryId;
  lab.nextQueryId += 1;

  return new Promise((resolve, reject) => {
    const timer = setTimeout(() => {
      lab.pendingQueries.delete(id);
      terminateSqlWorker("SQL_QUERY_TIMEOUT");
      renderSqlLabStatus();
      const err = new Error("SQL_QUERY_TIMEOUT");
      err.code = "SQL_QUERY_TIMEOUT";
      reject(err);
    }, timeoutMs);

    lab.pendingQueries.set(id, { resolve, reject, timer });
    lab.worker.postMessage({ type: "query", id, sql: sqlText });
  });
}

function runFallbackPreset(presetKey) {
  if (presetKey === "leaders") {
    const rows = sortRows(state.companies, "net_income_usd_mn", "desc").slice(0, 20);
    return {
      columns: ["ticker", "name_zh", "track", "market", "fy", "revenue_usd_mn", "net_income_usd_mn", "core_return_pct", "cash_quality_tier"],
      values: rows.map((r) => [r.ticker, r.name_zh, r.track, r.market, r.latest_fiscal_year, r.revenue_usd_mn, r.net_income_usd_mn, r.core_return_pct, r.cash_quality_tier]),
    };
  }
  if (presetKey === "compounders") {
    const rows = sortRows(state.companies.filter((r) => r.is_buffett_compounder === 1), "health_score_latest", "desc").slice(0, 25);
    return {
      columns: ["ticker", "name_zh", "track", "health", "delta_pts", "avg_ret_pct", "shares_chg_pct", "cap_ret_usd_mn"],
      values: rows.map((r) => [r.ticker, r.name_zh, r.track, r.health_score_latest, r.health_delta_multiyear, r.avg_core_return_pct, r.share_count_change_pct, r.cum_capital_return_usd_mn]),
    };
  }
  if (presetKey === "reitUtility") {
    const rows = sortRows(state.companies.filter((r) => r.track === "REIT" || r.track === "UTILITY"), "health_score_latest", "desc").slice(0, 25);
    return {
      columns: ["ticker", "name_zh", "track", "market", "fy", "revenue_usd_mn", "net_income_usd_mn", "health", "payout_pct"],
      values: rows.map((r) => [r.ticker, r.name_zh, r.track, r.market, r.latest_fiscal_year, r.revenue_usd_mn, r.net_income_usd_mn, r.health_score_latest, r.capital_return_to_ni_pct]),
    };
  }
  const records = (state.sqlLab.csvRecords || [])
    .filter((r) => r.trust_tier === "TIER1")
    .sort((a, b) => a.ticker.localeCompare(b.ticker) || Number(b.fiscal_year) - Number(a.fiscal_year));
  return {
    columns: ["ticker", "name_zh", "track", "fy", "rev_usd_mn", "ni_usd_mn", "core_ret_pct", "health"],
    values: records.map((r) => [
      r.ticker,
      r.name_zh,
      r.track,
      Number(r.fiscal_year),
      r.revenue_usd_mn ? Number(Number(r.revenue_usd_mn).toFixed(1)) : null,
      r.net_income_usd_mn ? Number(Number(r.net_income_usd_mn).toFixed(1)) : null,
      (r.roic_pct || r.roe_pct) ? Number(Number(r.roic_pct || r.roe_pct).toFixed(1)) : null,
      r.health_score ? Number(Number(r.health_score).toFixed(1)) : null,
    ]),
  };
}

function renderSqlResult(columns, values, elapsedMs, totalRows = null) {
  const shell = byId("sql-result-shell");
  const meta = byId("sql-result-meta");
  if (!columns || !columns.length || !values.length) {
    shell.hidden = true;
    meta.textContent = t("sqlResultEmpty");
    return;
  }
  const maxRows = 120;
  const shown = values.slice(0, maxRows);
  const numericCols = columns.map((_, idx) => shown.some((row) => typeof row[idx] === "number" && Number.isFinite(row[idx])));
  const nameColIdx = columns.findIndex((c) => String(c).toLowerCase() === "name_zh");
  byId("sql-result-thead").innerHTML = `<tr>${columns.map((col, idx) => `<th scope="col" class="${numericCols[idx] ? "is-num" : ""}">${escapeHtml(col)}</th>`).join("")}</tr>`;
  byId("sql-result-tbody").innerHTML = shown.map((row) => `<tr>${row.map((cell, idx) => {
    const isNum = typeof cell === "number" && Number.isFinite(cell);
    let display;
    if (cell === null || cell === undefined || cell === "") {
      display = "—";
    } else if (isNum) {
      display = number(cell, 2);
    } else {
      let rawStr = String(cell);
      if (idx === nameColIdx) {
        rawStr = rawStr.split(/[｜|]/)[0].trim();
      }
      display = currentLanguage() === "tc" ? toTraditionalHK(rawStr) : rawStr;
    }
    return `<td class="${numericCols[idx] ? "is-num" : ""}">${escapeHtml(display)}</td>`;
  }).join("")}</tr>`).join("");
  shell.hidden = false;
  const reportedRows = Number.isFinite(Number(totalRows)) ? Number(totalRows) : values.length;
  meta.textContent = text("sqlResultSummary", { rows: number(reportedRows, 0), ms: number(elapsedMs, 1) });
}

async function executeSqlQuery(sqlText, presetKey = null) {
  const meta = byId("sql-result-meta");
  if (!isSafeReadOnlySql(sqlText)) {
    meta.textContent = t("sqlReadOnlyGuard");
    return;
  }
  const lab = await ensureSqlLabReady();
  const start = performance.now();
  if (lab.status === "wasm" && lab.worker) {
    try {
      const result = await runWorkerSqlQuery(sqlText, SQL_QUERY_TIMEOUT_MS);
      renderSqlResult(result.columns, result.values, result.elapsedMs, result.totalRows);
    } catch (error) {
      byId("sql-result-shell").hidden = true;
      meta.textContent = error?.code === "SQL_QUERY_TIMEOUT"
        ? t("sqlTimeoutError")
        : (error instanceof Error ? error.message : String(error));
    }
    return;
  }
  if (lab.status === "fallback") {
    const matchedPreset = presetKey || Object.entries(SQL_PRESETS).find(([, q]) => q.trim() === sqlText.trim())?.[0] || null;
    if (!matchedPreset) {
      byId("sql-result-shell").hidden = true;
      meta.textContent = t("sqlFallbackCustomBlocked");
      return;
    }
    const result = runFallbackPreset(matchedPreset);
    renderSqlResult(result.columns, result.values, performance.now() - start);
  }
}

function selectSqlPreset(presetKey, autoRun = true) {
  if (!SQL_PRESETS[presetKey]) return;
  state.sqlPreset = presetKey;
  byId("sql-query-input").value = SQL_PRESETS[presetKey];
  document.querySelectorAll("[data-sql-preset]").forEach((button) => {
    button.classList.toggle("is-active", button.dataset.sqlPreset === presetKey);
  });
  if (autoRun) executeSqlQuery(SQL_PRESETS[presetKey], presetKey);
}

/* ---------------- Routing & Bootstrap ---------------- */

function routeFromHash() {
  const route = globalThis.location.hash.replace(/^#/, "");
  return ROUTES.includes(route) ? route : "profit";
}

function applyRoute({ focusTab = false } = {}) {
  state.route = routeFromHash();
  document.querySelectorAll("[data-route]").forEach((tab) => {
    const active = tab.dataset.route === state.route;
    tab.setAttribute("aria-selected", String(active));
    tab.tabIndex = active ? 0 : -1;
    if (active && focusTab) tab.focus();
  });
  document.querySelectorAll("[data-panel]").forEach((panel) => { panel.hidden = panel.dataset.panel !== state.route; });
  byId("explorer-controls").hidden = state.route === "sandbox";
  byId("table-pagination").hidden = state.route === "sandbox";
  if (state.route === "sandbox") {
    renderSandbox();
    if (!byId("sql-query-input").value.trim()) {
      selectSqlPreset(state.sqlPreset, false);
    }
    if (state.sqlLab.status === "idle") {
      executeSqlQuery(byId("sql-query-input").value, state.sqlPreset);
    }
  } else {
    renderExplorer();
  }
}

function resetFilters() {
  state.query = "";
  state.indexPool = "ALL";
  state.market = "ALL";
  state.track = "ALL";
  state.sector = "ALL";
  state.compounderOnly = false;
  state.pages.profit = 1;
  state.pages.capital = 1;
  byId("company-filter").value = "";
  byId("compounder-only").checked = false;
  renderExplorer();
}

function refreshDynamicLanguage() {
  applyLanguage();
  document.title = t("documentTitle");
  byId("company-filter").placeholder = t("searchPlaceholder");
  byId("sandbox-company").placeholder = t("companyPickerPlaceholder");
  byId("drawer-close-btn").setAttribute("aria-label", t("drawerClose"));
  if (!state.dataset) return;
  buildSectorFilters();
  if (selectedCompany()) closeCompanyOptions(true);
  renderMetadata();
  renderExplorer();
  renderSandbox();
  renderSql();
  renderSqlLabStatus();
  if (state.drawer.ticker) {
    const row = state.companiesByTicker.get(state.drawer.ticker);
    const cached = getCachedDetail(state.drawer.ticker);
    if (row && cached) {
      byId("drawer-company-name").textContent = companyName(row);
      renderDrawerDetail(row, cached);
    }
  }
}

function showLoadError(error) {
  byId("boot-state").hidden = true;
  byId("vault-workbench").hidden = true;
  byId("error-state").hidden = false;
  byId("error-detail").textContent = text("errorDetail", { message: error instanceof Error ? error.message : String(error) });
}

async function bootstrap() {
  initI18n();
  byId("boot-state").hidden = false;
  byId("error-state").hidden = true;
  byId("vault-workbench").hidden = true;
  try {
    await loadLocaleBundle("./locales.json");
    refreshDynamicLanguage();
    const response = await fetch("./data/index.json", { cache: "no-cache" });
    if (!response.ok) throw new Error(`HTTP ${response.status} · index.json`);
    const dataset = await response.json();
    const companies = decodeIndexCompanies(dataset);
    if (!companies.length) throw new Error("Index dataset contains no company rows");

    state.dataset = dataset;
    state.companies = companies;
    state.companiesByTicker = new Map(companies.map((row) => [row.ticker, row]));

    byId("filter-fieldset").disabled = false;
    byId("vault-workbench").hidden = false;
    byId("boot-state").hidden = true;
    byId("page-size").value = String(state.pageSize);
    buildSectorFilters();
    renderMetadata();

    const urlTicker = new URLSearchParams(globalThis.location.search).get("ticker")?.trim().toUpperCase();
    const preferred = (urlTicker && state.companiesByTicker.get(urlTicker))
      || state.companiesByTicker.get("AAPL.US")
      || state.companiesByTicker.get("0700.HK")
      || state.companies[0];
    if (preferred) selectCompany(preferred.ticker);
    else {
      byId("sandbox-company").disabled = true;
      renderSandbox();
    }
    byId("sql-query-input").value = SQL_PRESETS[state.sqlPreset];
    renderSql();
    renderSqlLabStatus();
    applyRoute();
  } catch (error) {
    showLoadError(error);
  }
}

function bindEvents() {
  byId("retry-load").addEventListener("click", bootstrap);
  byId("company-filter").addEventListener("input", (event) => {
    state.query = event.target.value;
    state.pages[state.route] = 1;
    renderExplorer();
  });
  byId("company-filter").addEventListener("keydown", (event) => {
    if (event.key === "Escape" && event.target.value) {
      event.target.value = "";
      state.query = "";
      renderExplorer();
    }
  });
  byId("index-filters").addEventListener("click", (event) => {
    const button = event.target.closest("[data-index-pool]");
    if (!button) return;
    state.indexPool = button.dataset.indexPool;
    state.pages[state.route] = 1;
    renderExplorer();
  });
  byId("market-filters").addEventListener("click", (event) => {
    const button = event.target.closest("[data-market]");
    if (!button) return;
    state.market = button.dataset.market;
    state.pages[state.route] = 1;
    renderExplorer();
  });
  byId("track-filters").addEventListener("click", (event) => {
    const button = event.target.closest("[data-track]");
    if (!button) return;
    state.track = button.dataset.track;
    state.pages[state.route] = 1;
    renderExplorer();
  });
  byId("sector-filters").addEventListener("click", (event) => {
    const button = event.target.closest("[data-sector]");
    if (!button) return;
    state.sector = button.dataset.sector;
    state.pages[state.route] = 1;
    renderExplorer();
  });
  byId("compounder-only").addEventListener("change", (event) => {
    state.compounderOnly = event.target.checked;
    state.pages[state.route] = 1;
    renderExplorer();
  });
  document.querySelector(".vault-currency-switch").addEventListener("click", (event) => {
    const button = event.target.closest("[data-currency]");
    if (!button) return;
    state.currency = button.dataset.currency;
    renderExplorer();
    if (state.drawer.ticker) {
      const row = state.companiesByTicker.get(state.drawer.ticker);
      const cached = getCachedDetail(state.drawer.ticker);
      if (row && cached) renderDrawerDetail(row, cached);
    }
  });
  byId("vault-workbench").addEventListener("click", (event) => {
    const dossierTrigger = event.target.closest("[data-open-dossier]");
    if (dossierTrigger) {
      openCompanyDrawer(dossierTrigger.dataset.openDossier, dossierTrigger);
      return;
    }
    const sandboxTrigger = event.target.closest("[data-open-sandbox]");
    if (sandboxTrigger) {
      const ticker = sandboxTrigger.dataset.openSandbox;
      selectCompany(ticker);
      if (globalThis.location.hash !== "#sandbox") {
        globalThis.location.hash = "sandbox";
      } else {
        applyRoute();
      }
      requestAnimationFrame(() => {
        byId("panel-sandbox")?.scrollIntoView({ behavior: "smooth", block: "start" });
      });
      return;
    }
    const sortButton = event.target.closest("[data-sort-key]");
    if (sortButton) {
      const route = sortButton.dataset.sortRoute;
      const key = sortButton.dataset.sortKey;
      const active = state.sort[route];
      state.sort[route] = { key, direction: active.key === key && active.direction === "desc" ? "asc" : "desc" };
      state.pages[route] = 1;
      renderExplorer();
      return;
    }
    const pageButton = event.target.closest("[data-page]");
    if (pageButton && !pageButton.disabled) {
      state.pages[state.route] = Number(pageButton.dataset.page);
      renderExplorer({ focusPage: true });
      return;
    }
    if (event.target.closest("[data-reset-filters]")) resetFilters();
  });

  byId("company-drawer").addEventListener("click", (event) => {
    if (event.target.closest("[data-drawer-close]")) closeCompanyDrawer();
  });
  byId("drawer-sandbox-btn").addEventListener("click", () => {
    const ticker = state.drawer.ticker;
    closeCompanyDrawer();
    if (!ticker) return;
    selectCompany(ticker);
    if (globalThis.location.hash !== "#sandbox") globalThis.location.hash = "sandbox";
    else applyRoute();
    requestAnimationFrame(() => {
      byId("panel-sandbox")?.scrollIntoView({ behavior: "smooth", block: "start" });
    });
  });

  byId("page-size").addEventListener("change", (event) => {
    state.pageSize = event.target.value === "all" ? "all" : Number(event.target.value);
    state.pages[state.route] = 1;
    renderExplorer();
  });
  globalThis.addEventListener("hashchange", () => applyRoute());
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && !byId("company-drawer").hidden) {
      event.preventDefault();
      closeCompanyDrawer();
      return;
    }
    if ((event.ctrlKey || event.metaKey) && event.key.toLocaleLowerCase() === "k") {
      event.preventDefault();
      if (state.route === "sandbox") globalThis.location.hash = "profit";
      requestAnimationFrame(() => {
        byId("company-filter").focus();
        byId("company-filter").select();
      });
    }
  });
  document.querySelector(".vault-tabs").addEventListener("keydown", (event) => {
    if (!["ArrowLeft", "ArrowRight"].includes(event.key)) return;
    event.preventDefault();
    const current = ROUTES.indexOf(state.route);
    const next = (current + (event.key === "ArrowRight" ? 1 : -1) + ROUTES.length) % ROUTES.length;
    globalThis.location.hash = ROUTES[next];
    applyRoute({ focusTab: true });
  });
  document.querySelector(".language-control").addEventListener("click", () => {
    setTimeout(refreshDynamicLanguage, 0);
  });

  const companyInput = byId("sandbox-company");
  const comboboxArrow = document.querySelector(".company-combobox-control > span");
  if (comboboxArrow) {
    comboboxArrow.style.cursor = "pointer";
    comboboxArrow.addEventListener("mousedown", (event) => {
      event.preventDefault();
      if (byId("company-options").hidden) {
        state.companyQuery = "";
        state.companyActiveIndex = 0;
        companyInput.focus();
        openCompanyOptions();
      } else {
        closeCompanyOptions(true);
      }
    });
  }
  companyInput.addEventListener("click", () => {
    if (byId("company-options").hidden) {
      state.companyQuery = "";
      state.companyActiveIndex = 0;
      openCompanyOptions();
    }
  });
  companyInput.addEventListener("focus", () => {
    state.companyQuery = "";
    state.companyActiveIndex = 0;
    companyInput.select();
    openCompanyOptions();
  });
  companyInput.addEventListener("input", () => {
    state.companyQuery = companyInput.value;
    state.companyActiveIndex = 0;
    openCompanyOptions();
  });
  companyInput.addEventListener("keydown", (event) => {
    if (event.key === "ArrowDown" || event.key === "ArrowUp") {
      event.preventDefault();
      if (byId("company-options").hidden) openCompanyOptions();
      const count = state.companyOptionTickers.length;
      if (!count) return;
      state.companyActiveIndex = (state.companyActiveIndex + (event.key === "ArrowDown" ? 1 : -1) + count) % count;
      updateCompanyActiveOption();
    } else if (event.key === "Enter") {
      if (!byId("company-options").hidden && state.companyOptionTickers.length) {
        event.preventDefault();
        selectCompany(state.companyOptionTickers[state.companyActiveIndex]);
      }
    } else if (event.key === "Escape") {
      event.preventDefault();
      closeCompanyOptions(true);
    }
  });
  byId("company-combobox").addEventListener("focusout", (event) => {
    if (!event.currentTarget.contains(event.relatedTarget)) closeCompanyOptions(false);
  });
  byId("company-options").addEventListener("click", (event) => {
    const option = event.target.closest("[data-company-ticker]");
    if (option) selectCompany(option.dataset.companyTicker);
  });
  byId("reset-sandbox").addEventListener("click", loadCompanyBaseline);
  byId("sandbox-form").addEventListener("input", (event) => {
    const field = event.target.dataset.sandboxField;
    if (!field) return;
    state.sandbox[field] = Number(event.target.value);
    renderSandbox();
  });
  document.querySelector(".sql-tabs").addEventListener("click", (event) => {
    const button = event.target.closest("[data-sql-view]");
    if (!button) return;
    state.sqlView = button.dataset.sqlView;
    renderSql();
  });
  document.querySelector(".sql-tabs").addEventListener("keydown", (event) => {
    if (!["ArrowLeft", "ArrowRight"].includes(event.key)) return;
    event.preventDefault();
    const views = ["tab1", "tab2", "tab3"];
    const next = (views.indexOf(state.sqlView) + (event.key === "ArrowRight" ? 1 : -1) + views.length) % views.length;
    state.sqlView = views[next];
    renderSql();
    document.querySelector(`[data-sql-view="${state.sqlView}"]`).focus();
  });
  document.querySelector(".sql-preset-row").addEventListener("click", (event) => {
    const button = event.target.closest("[data-sql-preset]");
    if (!button) return;
    selectSqlPreset(button.dataset.sqlPreset, true);
  });
  byId("sql-run-btn").addEventListener("click", () => {
    executeSqlQuery(byId("sql-query-input").value, null);
  });
  byId("sql-query-input").addEventListener("keydown", (event) => {
    if ((event.ctrlKey || event.metaKey) && event.key === "Enter") {
      event.preventDefault();
      executeSqlQuery(event.target.value, null);
    }
  });
}

bindEvents();
bootstrap();
