import {
  applyLanguage,
  currentLanguage,
  initI18n,
  loadLocaleBundle,
  localize,
  t,
} from "../../assets/js/ui/i18n.js";
import {
  countRowsBy,
  filterRows,
  paginateRows,
  simulateCompounder,
  sortRows,
} from "./vault-engine.js";

const byId = (id) => document.getElementById(id);
const ROUTES = ["profit", "capital", "sandbox"];
const state = {
  dataset: null,
  profitRows: [],
  capitalRows: [],
  seedRows: [],
  route: "profit",
  query: "",
  market: "ALL",
  sector: "ALL",
  compounderOnly: false,
  currency: "usd",
  pageSize: 25,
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

function percent(value, digits = 1, signed = false) {
  const parsed = Number(value);
  if (value === null || value === undefined || value === "" || !Number.isFinite(parsed)) return "—";
  const sign = signed && parsed > 0 ? "+" : "";
  return `${sign}${number(parsed, digits)}%`;
}

function multiple(value, digits = 2, signed = false) {
  const parsed = Number(value);
  if (!Number.isFinite(parsed)) return "—";
  const sign = signed && parsed > 0 ? "+" : "";
  return `${sign}${number(parsed, digits)}x`;
}

function companyName(row) {
  return localize({ zh: row.name_zh, en: row.name_en }) || row.ticker || "—";
}

function sectorName(code) {
  const sector = state.dataset?.sectors?.find((item) => item.code === code);
  return sector ? localize(sector.name) : code || "—";
}

function isFinancial(row) {
  return row.accounting_regime === "BANK" || row.accounting_regime === "INSURER";
}

function regimeLabel(row) {
  if (row.accounting_regime === "BANK") return t("regimeBank");
  if (row.accounting_regime === "INSURER") return t("regimeInsurer");
  return t("regimeNonFin");
}

function deepDiveLink(row) {
  if (Number(row.has_deep_dive) !== 1) return "";
  const href = typeof row.deep_dive_url === "string" && row.deep_dive_url
    ? row.deep_dive_url
    : `../workbench/?ticker=${encodeURIComponent(row.ticker)}`;
  return `<a class="company-tag company-tag--link" href="${escapeHtml(href)}" aria-label="${escapeHtml(`${companyName(row)} · ${t("deepDive")}`)}">${escapeHtml(t("deepDive"))}</a>`;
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
  const aria = text("openSandboxAria", { company: name });
  const candidate = Number(row.is_buffett_compounder) === 1
    ? `<span class="company-tag company-tag--candidate">${escapeHtml(t("compounderOnly"))}</span>`
    : "";
  const sandboxBtn = `<button type="button" class="company-tag company-tag--sandbox" data-open-sandbox="${escapeHtml(row.ticker)}" aria-label="${escapeHtml(aria)}">${escapeHtml(t("openSandbox"))}</button>`;
  return `<td><div class="company-cell"><span class="company-rank-mark">#${rank}</span><div class="company-cell-text"><button type="button" class="company-name company-name-btn" data-open-sandbox="${escapeHtml(row.ticker)}" aria-label="${escapeHtml(aria)}">${escapeHtml(name)}</button><span class="company-meta">${escapeHtml(row.ticker)} · ${escapeHtml(row.market)} · ${escapeHtml(regimeLabel(row))}</span><span class="company-tags">${deepDiveLink(row)}${sandboxBtn}${candidate}</span></div></div></td>`;
}

function rankCell(row, rankKey, sectorRankKey) {
  const sectorRank = text("sectorRank", { sector: sectorName(row.sector_code), rank: row[sectorRankKey] ?? "—" });
  return `<td data-numeric><span class="metric-main">${number(row[rankKey], 0)}</span><small class="metric-sub">${escapeHtml(sectorRank)}</small></td>`;
}

function cashQuality(row) {
  if (isFinancial(row) || row.cash_quality_tier === "FIG_REGIME") {
    return `<span class="metric-main text-muted">—</span><span class="quality-tag">${escapeHtml(t("financialBasis"))}</span>`;
  }
  if (row.cash_quality_tier === "LOSS_MAKING" || Number(row.net_income_usd_mn) <= 0) {
    return `<span class="metric-main text-muted">—</span><span class="quality-tag quality-tag--watch">${escapeHtml(t("lossMaking"))}</span>`;
  }
  const ratio = Number(row.ocf_to_ni_ratio);
  if (!Number.isFinite(ratio)) return `<span class="metric-main">—</span><small class="metric-sub">${escapeHtml(t("noData"))}</small>`;
  const good = ratio >= 1.1;
  const solid = ratio >= 0.85 && ratio < 1.1;
  const label = good ? t("cashCow") : solid ? t("cashSolid") : t("cashWatch");
  return `<span class="metric-main">${number(ratio, 2)}x</span><span class="quality-tag ${good || solid ? "quality-tag--good" : "quality-tag--watch"}">${escapeHtml(label)}</span>`;
}

function profitRow(row, index, start) {
  const netProfit = amountView(row, "net_income_usd_mn", "net_income_native_mn");
  const revenue = amountView(row, "revenue_usd_mn", "revenue_native_mn");
  const revenueNote = `<small class="metric-sub">${escapeHtml(t("revenueLabel"))} · ${escapeHtml(revenue.currency)} ${number(revenue.value)} mn</small>`;
  const grossMargin = isFinancial(row)
    ? `<span class="metric-main text-muted">—</span><small class="metric-sub">${escapeHtml(t("financialBasis"))}</small>`
    : `<span class="metric-main">${percent(row.gross_margin_pct)}</span>`;
  const returnLabel = isFinancial(row) ? t("returnRoe") : t("returnRoic");
  return `<tr>${companyCell(row, start + index)}${rankCell(row, "global_profit_rank", "sector_profit_rank")}<td data-numeric>${amountMarkup(netProfit, row.latest_fiscal_year, revenueNote)}</td><td data-numeric>${grossMargin}</td><td data-numeric><span class="metric-main">${percent(row.net_margin_pct)}</span></td><td data-numeric><span class="metric-main">${percent(row.core_return_pct)}</span><small class="metric-sub">${escapeHtml(returnLabel)}</small></td><td data-numeric>${cashQuality(row)}</td></tr>`;
}

function normalizedHealthSeries(row) {
  if (Array.isArray(row.series)) {
    const series = row.series.filter((point) => point.healthScore !== null && point.healthScore !== undefined && point.healthScore !== "").map((point) => ({
      fy: point.fy,
      score: Number(point.healthScore),
    })).filter((point) => Number.isFinite(point.score)).sort((a, b) => Number(a.fy) - Number(b.fy));
    if (series.length) return series;
  }
  const latestYear = Number(row.latest_fiscal_year);
  return [row.health_y_minus_2, row.health_y_minus_1, row.health_score_latest]
    .map((score, index) => ({ fy: latestYear - (2 - index), score: score === null || score === undefined || score === "" ? null : Number(score) }))
    .filter((point) => Number.isFinite(point.score));
}

function healthCell(row) {
  const series = normalizedHealthSeries(row);
  if (!series.length) return `<span class="metric-main">—</span><small class="metric-sub">${escapeHtml(t("noData"))}</small>`;
  const width = 96;
  const height = 34;
  const points = series.map((point, index) => {
    const x = series.length === 1 ? width / 2 : 3 + index * ((width - 6) / (series.length - 1));
    const y = 30 - Math.min(100, Math.max(0, point.score)) * 0.25;
    return { ...point, x, y };
  });
  const coordinates = points.map((point) => `${point.x.toFixed(1)},${point.y.toFixed(1)}`).join(" ");
  const circles = points.map((point) => `<circle cx="${point.x.toFixed(1)}" cy="${point.y.toFixed(1)}" r="2.3"/>`).join("");
  const deltaValue = Number(row.health_delta_multiyear ?? (series.at(-1).score - series[0].score));
  const delta = Number.isFinite(deltaValue) ? deltaValue : 0;
  const trend = row.health_trend_flag === "IMPROVING" || delta >= 3
    ? { arrow: "▲", label: t("healthImproving"), className: "text-positive" }
    : row.health_trend_flag === "ERODING" || delta <= -3
      ? { arrow: "▼", label: t("healthEroding"), className: "text-negative" }
      : { arrow: "→", label: t("healthStable"), className: "text-muted" };
  const scoreText = series.map((point) => number(point.score)).join(" → ");
  const years = series.map((point) => `FY${String(point.fy).slice(-2)}`).join(" / ");
  return `<div class="health-trajectory"><div><span class="health-scores">${escapeHtml(scoreText)}</span><small class="metric-sub">${escapeHtml(years)}</small></div><svg class="health-spark" viewBox="0 0 ${width} ${height}" aria-hidden="true"><polyline points="${coordinates}"/>${circles}</svg></div><span class="health-delta ${trend.className}">${trend.arrow} ${escapeHtml(percent(delta, 1, true))} · ${escapeHtml(trend.label)}</span>`;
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
  const returnLabel = isFinancial(row) ? t("returnRoe") : t("returnRoic");
  return `<tr>${companyCell(row, start + index)}${rankCell(row, "global_health_rank", "sector_health_rank")}<td class="health-cell" data-numeric>${healthCell(row)}</td><td data-numeric>${cashMarkup}</td><td data-numeric><span class="metric-main">${percent(row.avg_core_return_pct)}</span><small class="metric-sub">${escapeHtml(returnLabel)} · ${number(row.years_count, 0)} FY</small></td><td data-numeric>${shareChangeCell(row)}</td><td data-numeric>${amountMarkup(returned, null)}${returnRatio}</td></tr>`;
}

const PROFIT_COLUMNS = [
  { label: "colCompany" },
  { label: "colRank", key: "global_profit_rank" },
  { label: "colNetProfit", key: "net_income_usd_mn" },
  { label: "colGrossMargin", key: "gross_margin_pct" },
  { label: "colNetMargin", key: "net_margin_pct" },
  { label: "colCoreReturn", key: "core_return_pct" },
  { label: "colCashQuality", key: "ocf_to_ni_ratio" },
];
const CAPITAL_COLUMNS = [
  { label: "colCompany" },
  { label: "colRank", key: "global_health_rank" },
  { label: "colHealth", key: "health_score_latest" },
  { label: "colNetCash", key: "net_cash_usd_mn" },
  { label: "colAvgReturn", key: "avg_core_return_pct" },
  { label: "colShareChange", key: "share_count_change_pct" },
  { label: "colCapitalReturn", key: "cum_capital_return_usd_mn" },
];

function currentSourceRows() {
  return state.route === "capital" ? state.capitalRows : state.profitRows;
}

function currentFilters(overrides = {}) {
  return {
    query: state.query,
    market: state.market,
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
    ...sectors.map((sector) => `<button type="button" data-sector="${escapeHtml(sector.code)}"><span>${escapeHtml(localize(sector.name))}</span> <b data-sector-count="${escapeHtml(sector.code)}">0</b></button>`),
  ].join("");
}

function renderFilterCounts() {
  const rows = currentSourceRows();
  const marketRows = filterRows(rows, currentFilters({ market: "ALL" }));
  const sectorRows = filterRows(rows, currentFilters({ sector: "ALL" }));
  const marketCounts = countRowsBy(marketRows, "market");
  const sectorCounts = countRowsBy(sectorRows, "sector_code");
  byId("market-count-all").textContent = marketCounts.ALL;
  byId("market-count-us").textContent = marketCounts.US || 0;
  byId("market-count-hk").textContent = marketCounts.HKEX || 0;
  document.querySelectorAll("[data-sector-count]").forEach((node) => {
    node.textContent = sectorCounts[node.dataset.sectorCount] || 0;
  });
  const candidates = filterRows(rows, currentFilters({ compounderOnly: false })).filter((row) => Number(row.is_buffett_compounder) === 1);
  byId("candidate-count").textContent = candidates.length;
  document.querySelectorAll("[data-market]").forEach((button) => {
    const active = button.dataset.market === state.market;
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
  const filtered = filterRows(currentSourceRows(), currentFilters());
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
  const count = Number(data.companyCount) || state.profitRows.length;
  const marketCounts = countRowsBy(state.profitRows, "market");
  byId("hero-company-count").textContent = number(count, 0);
  byId("hero-us-count").textContent = number(marketCounts.US || data.marketBreakdown?.US, 0);
  byId("hero-hk-count").textContent = number(marketCounts.HKEX || data.marketBreakdown?.HKEX, 0);
  byId("schema-version").textContent = `SCHEMA ${data.schemaVersion || "—"}`;
  const span = Array.isArray(data.fiscalYearSpan) ? data.fiscalYearSpan : [];
  byId("hero-fy-span").textContent = span.length >= 2 ? `FY${span[0]}–${String(span.at(-1)).slice(-2)}` : "—";
  let generated = data.generatedAtUtc || "—";
  const parsedDate = new Date(generated);
  if (!Number.isNaN(parsedDate.getTime())) generated = parsedDate.toLocaleString(currentLanguage() === "en" ? "en-HK" : "zh-HK", { timeZone: "UTC", hour12: false });
  byId("generated-at").textContent = text("generatedAt", { date: generated });
  const annualRecords = state.capitalRows.reduce((sum, row) => {
    const seriesCount = Array.isArray(row.series) ? row.series.length : 0;
    return sum + (Number(row.years_count) || seriesCount);
  }, 0);
  const audited = state.profitRows.filter((row) => Number(row.has_deep_dive) === 1).length;
  byId("quality-companies").textContent = number(count, 0);
  byId("quality-audited").textContent = number(audited, 0);
  byId("quality-years").textContent = number(annualRecords, 0);
  byId("dataset-status").textContent = text("loadedStatus", { companies: number(count, 0), years: number(annualRecords, 0) });
}

function selectedCompany() {
  return state.seedRows.find((row) => row.ticker === state.selectedTicker) || null;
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
  const matches = filterRows(state.seedRows, { query: state.companyQuery });
  state.companyOptionTickers = matches.map((row) => row.ticker);
  if (state.companyActiveIndex >= matches.length) state.companyActiveIndex = Math.max(0, matches.length - 1);
  const activeTicker = matches[state.companyActiveIndex]?.ticker;
  byId("company-options").innerHTML = matches.length
    ? matches.map((row, index) => `<button id="company-option-${index}" type="button" role="option" tabindex="-1" data-company-ticker="${escapeHtml(row.ticker)}" aria-selected="${row.ticker === state.selectedTicker}" class="company-option ${row.ticker === activeTicker ? "is-active" : ""}"><strong>${escapeHtml(companyName(row))}</strong><small>${escapeHtml(row.ticker)} · ${escapeHtml(row.market)} · ${escapeHtml(sectorName(row.sector_code))}</small></button>`).join("")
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
  state.entryPeAssumed = company.reference_multiple_pe === null || company.reference_multiple_pe === undefined
    || !Number.isFinite(rawEntryPe) || rawEntryPe <= 0;
  state.entryPe = state.entryPeAssumed ? 18 : clamp(rawEntryPe, 0.1, 1000, 18);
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
    // Range controls quantize to their declared step. Use the browser's actual
    // value so the visible slider, output label and formula always agree.
    state.sandbox[field] = input.valueAsNumber;
  }
  renderSandbox();
}

function selectCompany(ticker) {
  if (!state.seedRows.some((row) => row.ticker === ticker)) return;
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
    const width = Math.abs(value) / maximum * 48;
    const left = value >= 0 ? 50 : 50 - width;
    const label = `${t(labelKey)}: ${multiple(value, 2, true)}`;
    return `<div class="driver-row" role="img" aria-label="${escapeHtml(label)}"><div class="driver-meta"><span>${escapeHtml(t(labelKey))}</span><strong class="${value >= 0 ? "text-positive" : "text-negative"}">${escapeHtml(multiple(value, 2, true))}</strong></div><div class="driver-track" aria-hidden="true"><span class="driver-zero"></span><span class="driver-bar ${value >= 0 ? "is-positive" : "is-negative"}" style="--bar-left:${left.toFixed(2)}%;--bar-width:${width.toFixed(2)}%"></span></div></div>`;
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

const SQL_TOKEN_PATTERN = /(--[^\n]*|\/\*[\s\S]*?\*\/)|('(?:''|[^'])*')|(\b(?:CREATE|VIEW|AS|WITH|SELECT|FROM|LEFT|JOIN|ON|WHERE|GROUP|ORDER|PARTITION|BY|OVER|ROWS|BETWEEN|UNBOUNDED|PRECEDING|FOLLOWING|CURRENT|ROW|CASE|WHEN|THEN|ELSE|END|AND|OR|NOT|NULL|IS|IN|ASC|DESC|ROW_NUMBER|RANK|PERCENT_RANK|FIRST_VALUE|LAG|SUM|AVG|COALESCE|ROUND|POWER)\b)|(\b\d+(?:\.\d+)?\b)/gi;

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

function renderSql() {
  const source = state.dataset?.sqlViewsSource?.[state.sqlView];
  const sql = typeof source === "string" && source.trim() ? source : t("sqlUnavailable");
  byId("sql-source-code").innerHTML = highlightSql(sql);
  document.querySelectorAll("[data-sql-view]").forEach((button) => {
    const active = button.dataset.sqlView === state.sqlView;
    button.setAttribute("aria-selected", String(active));
    button.tabIndex = active ? 0 : -1;
  });
}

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
  if (state.route === "sandbox") renderSandbox();
  else renderExplorer();
}

function resetFilters() {
  state.query = "";
  state.market = "ALL";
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
  if (!state.dataset) return;
  buildSectorFilters();
  if (selectedCompany()) closeCompanyOptions(true);
  renderMetadata();
  renderExplorer();
  renderSandbox();
  renderSql();
}

function showLoadError(error) {
  byId("boot-state").hidden = true;
  byId("vault-workbench").hidden = true;
  byId("error-state").hidden = false;
  byId("error-detail").textContent = text("errorDetail", { message: error instanceof Error ? error.message : String(error) });
}

async function bootstrap() {
  byId("boot-state").hidden = false;
  byId("error-state").hidden = true;
  byId("vault-workbench").hidden = true;
  try {
    await loadLocaleBundle("./locales.json");
    initI18n();
    refreshDynamicLanguage();
    const response = await fetch("./data/vault_dataset.json", { cache: "no-cache" });
    if (!response.ok) throw new Error(`HTTP ${response.status} · vault_dataset.json`);
    const dataset = await response.json();
    if (!Array.isArray(dataset.tab1ProfitPower) || !Array.isArray(dataset.tab2HealthCapital) || !Array.isArray(dataset.tab3CompounderSeeds)) {
      throw new Error("Dataset requires tab1ProfitPower, tab2HealthCapital and tab3CompounderSeeds arrays");
    }
    const capitalByTicker = new Map(dataset.tab2HealthCapital.map((row) => [row.ticker, row]));
    state.dataset = dataset;
    state.profitRows = dataset.tab1ProfitPower.map((row) => ({
      ...row,
      is_buffett_compounder: capitalByTicker.get(row.ticker)?.is_buffett_compounder || 0,
    }));
    state.capitalRows = dataset.tab2HealthCapital;
    state.seedRows = [...dataset.tab3CompounderSeeds].sort((a, b) => a.ticker.localeCompare(b.ticker));
    byId("filter-fieldset").disabled = false;
    byId("vault-workbench").hidden = false;
    byId("boot-state").hidden = true;
    buildSectorFilters();
    renderMetadata();
    const urlTicker = new URLSearchParams(globalThis.location.search).get("ticker")?.trim().toUpperCase();
    const preferred = (urlTicker && state.seedRows.find((row) => row.ticker.toUpperCase() === urlTicker))
      || state.seedRows.find((row) => row.ticker === "AAPL.US")
      || state.seedRows.find((row) => row.ticker === "0700.HK")
      || state.seedRows[0];
    if (preferred) selectCompany(preferred.ticker);
    else {
      byId("sandbox-company").disabled = true;
      renderSandbox();
    }
    renderSql();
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
  byId("market-filters").addEventListener("click", (event) => {
    const button = event.target.closest("[data-market]");
    if (!button) return;
    state.market = button.dataset.market;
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
  });
  byId("vault-workbench").addEventListener("click", (event) => {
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
  byId("page-size").addEventListener("change", (event) => {
    state.pageSize = event.target.value === "all" ? "all" : Number(event.target.value);
    state.pages[state.route] = 1;
    renderExplorer();
  });
  globalThis.addEventListener("hashchange", () => applyRoute());
  document.addEventListener("keydown", (event) => {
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
    if (!["ArrowLeft", "ArrowRight", "Home", "End"].includes(event.key)) return;
    event.preventDefault();
    const current = ROUTES.indexOf(state.route);
    const next = event.key === "Home" ? 0 : event.key === "End" ? ROUTES.length - 1
      : (current + (event.key === "ArrowRight" ? 1 : -1) + ROUTES.length) % ROUTES.length;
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
}

bindEvents();
bootstrap();
