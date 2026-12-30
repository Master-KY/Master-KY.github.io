import { initI18n, currentLanguage, localize, t } from "./i18n.js";
import { runDCF } from "../engines/dcf.js";

const rail = document.querySelector("#market-pulse-rail");
const state = { pulse: null, index: null, valuations: [] };
const esc = (value) => String(value ?? "").replace(/[&<>"']/g, (char) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[char]));
const finite = (value) => typeof value === "number" && Number.isFinite(value);
const locale = () => currentLanguage() === "zh" ? "zh-CN" : "en-US";
const number = (value, digits = 2) => finite(value) ? value.toLocaleString(locale(), { minimumFractionDigits: digits, maximumFractionDigits: digits }) : "—";
const signed = (value, digits = 1) => `${value > 0 ? "+" : value < 0 ? "−" : ""}${number(Math.abs(value), digits)}%`;

async function fetchJson(path) {
  const response = await fetch(path);
  if (!response.ok) throw new Error(`${response.status} ${response.statusText}`);
  return response.json();
}

function companyDataPath(dataPath) {
  return new URL(String(dataPath).replace(/^\.\.\//, "./"), document.baseURI).href;
}

function dcfInput(data) {
  const index = data.meta.fiscalYears.length - 1;
  const income = data.historicalFinancials.incomeStatement;
  const balance = data.historicalFinancials.balanceSheet;
  const netCashRmbMillion = balance.cashAndEquivalents[index]
    + balance.termDepositsAndShortTermInvestments[index]
    - balance.bankBorrowingsTotal[index]
    - balance.leaseLiabilitiesTotal_IFRS16[index];
  return {
    baseRevenue: income.revenueTotal[index],
    baseEbitMarginPct: income.operatingMarginPct[index],
    assumptions: data.dcfAssumptionsBase,
    netCashRmbMillion,
    dilutedSharesMillion: data.meta.latestMarketSnapshot.dilutedSharesMillion,
    fxRateRmbToHkd: data.meta.fxRateRmbToHkd,
  };
}

async function buildValuation(company) {
  const data = await fetchJson(companyDataPath(company.dataPath));
  const baseValue = runDCF(dcfInput(data)).perShareHkd;
  const quote = state.pulse.equities?.[company.ticker];
  const fallback = data.meta.latestMarketSnapshot?.referenceSharePriceHkd;
  const price = finite(quote?.price) && quote.price > 0 ? quote.price : fallback;
  if (!finite(price) || price <= 0 || !finite(baseValue) || baseValue <= 0) throw new Error("Invalid market or DCF value");
  return { company, data, quote, price, baseValue, premiumPct: (price / baseValue - 1) * 100 };
}

function directionMark(direction) {
  return direction === "up" ? "▲" : direction === "down" ? "▼" : "—";
}

function renderMacro(anchor) {
  if (anchor.id === "fx_cross" && finite(anchor.value) && finite(anchor.secondaryValue)) {
    return `<div class="pulse-anchor-row pulse-anchor-row--fx">
      <div class="pulse-anchor-copy">
        <strong>${esc(localize(anchor.name))}</strong>
        <span>${esc(localize(anchor.roleNote))}</span>
      </div>
      <div class="pulse-anchor-value pulse-anchor-value--fx">
        <div class="fx-pair-item">
          <small class="fx-pair-tag">USD/HKD</small>
          <strong>${number(anchor.value, 2)}</strong>
          <span class="market-change ${esc(anchor.direction)}">${directionMark(anchor.direction)} ${esc(anchor.changeDisplay)}</span>
        </div>
        <div class="fx-pair-item">
          <small class="fx-pair-tag">RMB/HKD</small>
          <strong>${number(anchor.secondaryValue, 3)}</strong>
        </div>
      </div>
    </div>`;
  }
  return `<div class="pulse-anchor-row">
    <div class="pulse-anchor-copy">
      <strong>${esc(localize(anchor.name))}</strong>
      <span>${esc(localize(anchor.roleNote))}</span>
    </div>
    <div class="pulse-anchor-value">
      <strong>${esc(anchor.displayValue)}</strong>
      <span class="market-change ${esc(anchor.direction)}">${directionMark(anchor.direction)} ${esc(anchor.changeDisplay)}</span>
    </div>
  </div>`;
}

function renderValuation(item) {
  if (item.error) {
    return `<div class="coverage-card coverage-card--error"><strong>${esc(item.company.ticker)} · ${esc(localize(item.company.name))}</strong><span>${esc(t("valuationUnavailable"))}</span></div>`;
  }
  const premium = item.premiumPct > 0;
  const change = finite(item.quote?.changePct) ? `<span class="market-change ${item.quote.changePct > 0 ? "up" : item.quote.changePct < 0 ? "down" : "flat"}">${directionMark(item.quote.changePct > 0 ? "up" : item.quote.changePct < 0 ? "down" : "flat")} ${signed(item.quote.changePct)}</span>` : "";
  const currency = item.quote?.currency || item.data.meta.tradingCurrency || "HKD";
  return `<a class="coverage-card" href="./workbench/?ticker=${encodeURIComponent(item.company.ticker)}#valuation">
    <div class="coverage-card-head"><strong>${esc(item.company.ticker)} · ${esc(localize(item.company.name))}</strong>${change}</div>
    <div class="coverage-prices">
      <div><span>${esc(t("marketPrice"))}</span><strong>${esc(currency)} ${number(item.price)}</strong></div>
      <div><span>${esc(t("baseDcfValue"))}</span><strong>${esc(currency)} ${number(item.baseValue)}</strong></div>
    </div>
    <div class="valuation-gap-line"><span class="valuation-gap-badge ${premium ? "premium" : "discount"}">${esc(t(premium ? "marketPremium" : "marketDiscount"))} ${premium ? "+" : item.premiumPct < 0 ? "−" : ""}${number(Math.abs(item.premiumPct), 1)}%</span><span>${esc(t("testDcfSandbox"))} ↗</span></div>
  </a>`;
}

function render() {
  if (!state.pulse || !state.index) return;
  const pulse = state.pulse;
  const planned = state.index.companies.filter((company) => company.status === "planned" && pulse.equities?.[company.ticker]);
  rail.innerHTML = `
    <header class="pulse-header">
      <div><span class="pulse-kicker">MARKET PULSE</span><h2>${esc(t("marketPulse"))}</h2></div>
      <span class="market-status ${esc(pulse.marketStatus.code)}">${esc(localize(pulse.marketStatus.label))}</span>
      <p>${esc(pulse.updatedAtHkt)}</p>
    </header>
    <section class="pulse-module" aria-labelledby="pulse-macro-title">
      <div class="pulse-section-heading"><span>01 / MACRO &amp; RATES</span><h3 id="pulse-macro-title">${esc(t("macroAnchors"))}</h3></div>
      <div class="pulse-anchor-list">${pulse.macroAnchors.map(renderMacro).join("")}</div>
      <p class="pulse-source-note">${esc(localize(pulse.sourceNote))}</p>
    </section>
    <section class="pulse-module" aria-labelledby="pulse-coverage-title">
      <div class="pulse-section-heading"><span>02 / COVERAGE RADAR</span><h3 id="pulse-coverage-title">${esc(t("coverageGap"))}</h3></div>
      <p class="pulse-module-intro">${esc(t("coverageGapNote"))}</p>
      <div class="coverage-list">${state.valuations.map(renderValuation).join("")}</div>
      ${planned.length ? `<div class="planned-quotes"><span>${esc(t("plannedQuotes"))}</span>${planned.map((company) => {
        const quote = pulse.equities[company.ticker];
        return `<div><strong>${esc(company.ticker)}</strong><span>${esc(quote.currency)} ${number(quote.price)}</span><small class="market-change ${quote.changePct > 0 ? "up" : quote.changePct < 0 ? "down" : "flat"}">${signed(quote.changePct)}</small></div>`;
      }).join("")}</div>` : ""}
    </section>
    <section class="pulse-module pulse-toolkit" aria-labelledby="pulse-toolkit-title">
      <div class="pulse-section-heading"><span>03 / DESK TOOLS</span><h3 id="pulse-toolkit-title">${esc(t("pocketToolkit"))}</h3></div>
      <p class="pulse-module-intro">${esc(t("toolkitDirectoryNote"))}</p>
      <nav class="toolkit-directory" aria-label="${esc(t("pocketToolkit"))}">
        <a href="./tools/#converter"><span>01</span><strong>${esc(t("toolConverterShort"))}</strong><b>↗</b></a>
        <a href="./tools/#breakeven"><span>02</span><strong>${esc(t("toolBreakevenShort"))}</strong><b>↗</b></a>
        <a href="./tools/#reverse-dcf"><span>03</span><strong>${esc(t("toolReverseDcfShort"))}</strong><b>↗</b></a>
      </nav>
    </section>`;
}

async function init() {
  initI18n();
  if (!rail) return;
  rail.innerHTML = `<div class="pulse-loading" role="status">${esc(t("loadingMarketPulse"))}</div>`;
  try {
    [state.pulse, state.index] = await Promise.all([fetchJson("./data/market-pulse.json"), fetchJson("./data/companies.json")]);
    const live = state.index.companies.filter((company) => company.status === "live" && company.dataPath);
    state.valuations = await Promise.all(live.map(async (company) => {
      try { return await buildValuation(company); } catch (error) { return { company, error }; }
    }));
    render();
  } catch (error) {
    rail.innerHTML = `<div class="pulse-loading" role="alert">${esc(t("marketPulseUnavailable"))}</div>`;
  }
}

document.addEventListener("cool01:language", render);
init();
