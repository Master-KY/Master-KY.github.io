import { initI18n, currentLanguage, localize, t } from "./i18n.js";
import { convertFilingAmount, calculateStoreBreakeven, solveImpliedGrowth, calculateCagr, projectCagr } from "../engines/tools.js";

const $ = (selector) => document.querySelector(selector);
const $$ = (selector) => [...document.querySelectorAll(selector)];
const esc = (value) => String(value ?? "").replace(/[&<>"']/g, (char) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[char]));
const locale = () => currentLanguage() === "en" ? "en-US" : "zh-HK";
const number = (value, digits = 2) => Number.isFinite(value) ? value.toLocaleString(locale(), { minimumFractionDigits: digits, maximumFractionDigits: digits }) : "—";
const flexibleNumber = (value) => {
  if (!Number.isFinite(value)) return "—";
  const digits = Math.abs(value) >= 100 ? 1 : Math.abs(value) >= 1 ? 2 : 4;
  return value.toLocaleString(locale(), { maximumFractionDigits: digits });
};
const money = (value) => `HKD ${Number.isFinite(value) ? value.toLocaleString(locale(), { maximumFractionDigits: 0 }) : "—"}`;
const inputNumber = (selector) => $(selector).valueAsNumber;
let fxTouched = false;
let fxSnapshotHkt = "";

function showError(id, error) {
  const node = $(id);
  node.hidden = !error;
  node.textContent = error ? error.message : "";
}

function currentFx() {
  return Object.fromEntries(["USD", "HKD", "RMB", "JPY"].map((currency) => [currency, inputNumber(`#fx-${currency}`)]));
}

function renderHeroFx() {
  const strip = $("#hero-fx-strip");
  if (!strip) return;
  const fx = currentFx();
  const hkdPerRmb = Number.isFinite(fx.HKD) && Number.isFinite(fx.RMB) && fx.RMB > 0 ? fx.HKD / fx.RMB : NaN;
  const pairs = [
    ["USD / HKD", number(fx.HKD, 4)],
    ["USD / RMB", number(fx.RMB, 4)],
    ["RMB / HKD", number(hkdPerRmb, 4)],
    ["USD / JPY", number(fx.JPY, 2)],
  ];
  strip.innerHTML = pairs.map(([pair, val]) => `<div class="tools-fx-cell"><span>${esc(pair)}</span><strong>${esc(val)}</strong></div>`).join("");
}

function renderConverter() {
  renderHeroFx();
  try {
    const sourceCurrency = $("#convert-currency").value;
    const result = convertFilingAmount({ amount: inputNumber("#convert-amount"), fromCurrency: sourceCurrency, fromUnit: $("#convert-unit").value, fxRatesToUsd: currentFx() });
    $("#converter-results").innerHTML = result.targets.map((target) => `<article class="conversion-currency${target.currency === sourceCurrency ? " is-source" : ""}">
      <div class="conversion-currency-head"><h3>${esc(target.currency)}</h3>${target.currency === sourceCurrency ? `<span class="conversion-source-tag">${esc(t("sourceCurrencyTag"))}</span>` : ""}</div>
      <span class="conversion-raw">${esc(t("rawTargetAmount"))} ${flexibleNumber(target.rawValue)}</span>
      ${target.commonUnits.map((item) => `<div class="conversion-unit"><span>${esc(localize(item.label))}</span><strong>${flexibleNumber(item.value)}</strong></div>`).join("")}
    </article>`).join("");
    showError("#converter-error", null);
  } catch (error) {
    $("#converter-results").innerHTML = "";
    showError("#converter-error", error);
  }
}

function renderBreakeven() {
  try {
    const simulatedDailyOrders = inputNumber("#store-orders");
    $("#store-orders-output").textContent = number(simulatedDailyOrders, 0);
    const result = calculateStoreBreakeven({
      monthlyRent: inputNumber("#store-rent"), monthlyLabor: inputNumber("#store-labor"), monthlyOtherFixed: inputNumber("#store-other"),
      avgOrderValue: inputNumber("#store-aov"), grossMarginPct: inputNumber("#store-margin"), operatingDaysPerMonth: inputNumber("#store-days"),
      initialCapex: inputNumber("#store-capex"), simulatedDailyOrders,
    });
    const progress = result.dailyBreakevenOrdersExact > 0 ? Math.min(1, simulatedDailyOrders / result.dailyBreakevenOrdersExact) : 0;
    const slider = $("#store-orders");
    const dynamicMax = Math.max(200, Math.ceil(result.dailyBreakevenOrdersCeil * 1.8));
    if (Number(slider.max) !== dynamicMax) slider.max = String(dynamicMax);
    const firstProfitOrder = Math.floor(result.dailyBreakevenOrdersExact) + 1;
    const isSurplus = result.monthlyNetProfit > 0;
    const payback = inputNumber("#store-capex") === 0 ? t("noInitialCapex") : result.paybackMonths === null ? t("paybackNever") : t("paybackInMonths").replace("{months}", number(result.paybackMonths, 1));
    $("#breakeven-results").innerHTML = `
      <div class="store-story"><span>${esc(t("dailySurvivalLine"))}</span><strong>${number(result.dailyBreakevenOrdersCeil, 0)} <small>${esc(t("ordersPerDay"))}</small></strong><p>${esc(t("landlordStory").replace("{rent}", number(result.dailyLandlordOrders, 0)).replace("{profit}", number(firstProfitOrder, 0)))}</p></div>
      <div class="metric-strip metric-strip--three">
        <div><span>${esc(t("fixedCosts"))}</span><strong>${money(result.fixedTotal)}</strong></div>
        <div><span>${esc(t("unitContribution"))}</span><strong>${money(result.unitContribution)}</strong></div>
        <div><span>${esc(t("monthlyBreakeven"))}</span><strong>${number(result.monthlyBreakevenOrders, 0)} ${esc(t("ordersUnit"))}</strong></div>
      </div>
      <div class="tool-progress-block"><div><span>${esc(t("dailyOrdersProgress"))}</span><strong>${number(simulatedDailyOrders, 0)} / ${number(result.dailyBreakevenOrdersExact, 1)}</strong></div><div class="tool-progress-track"><span style="transform:scaleX(${progress})"></span></div></div>
      <div class="store-profit-line ${isSurplus ? "is-positive" : "is-negative"}"><span>${esc(t(isSurplus ? "monthlyProfit" : "monthlyLoss"))}</span><strong>${money(Math.abs(result.monthlyNetProfit))}</strong></div>
      <p class="payback-note">${esc(payback)}</p>`;
    showError("#breakeven-error", null);
  } catch (error) {
    $("#breakeven-results").innerHTML = "";
    showError("#breakeven-error", error);
  }
}

function renderReverse() {
  try {
    const result = solveImpliedGrowth({ currentMultiple: inputNumber("#reverse-multiple"), discountRatePct: inputNumber("#reverse-discount"), terminalGrowthPct: inputNumber("#reverse-terminal"), highGrowthYears: inputNumber("#reverse-years"), fcfConversionRatio: inputNumber("#reverse-conversion") });
    const meter = Math.max(0, Math.min(1, result.impliedCagrPct / 50));
    $("#reverse-results").innerHTML = `
      <div class="reverse-answer"><span>${esc(t("impliedGrowthAnswer"))}</span><strong>${number(result.impliedCagrPct, 1)}<small>%</small></strong><p>${esc(t("expectationTier"))}: <b>${esc(t(`tier${result.expectationTier[0].toUpperCase()}${result.expectationTier.slice(1)}`))}</b></p></div>
      <div class="tool-progress-block"><div><span>${esc(t("expectationScale"))}</span><strong>0–50%</strong></div><div class="tool-progress-track"><span style="transform:scaleX(${meter})"></span></div></div>
      <div class="profit-multiple-line"><span>${esc(t("profitMultiplierYearN").replace("{years}", $("#reverse-years").value))}</span><strong>${number(result.profitMultiplierYearN, 2)}x</strong></div>
      <p class="payback-note">${esc(t("reverseInterpretation"))}</p>`;
    showError("#reverse-error", null);
  } catch (error) {
    $("#reverse-results").innerHTML = "";
    showError("#reverse-error", error);
  }
}

function renderCagr() {
  try {
    const startValue = inputNumber("#cagr-start");
    const years = inputNumber("#cagr-years");
    const backward = calculateCagr({ startValue, endValue: inputNumber("#cagr-end"), years });
    const projection = projectCagr({ startValue, cagrPct: inputNumber("#cagr-rate"), years });
    const maxValue = Math.max(...projection.map((item) => Math.abs(item.value)), 1);
    $("#cagr-results").innerHTML = `<div class="cagr-output-grid">
      <div class="cagr-backward"><span>${esc(t("backwardCagr"))}</span><strong>${number(backward.cagrPct, 2)}%</strong><p>${esc(t("totalMultiple"))}: ${number(backward.totalMultiple, 2)}x</p></div>
      <div class="cagr-projection"><div class="cagr-projection-head"><span>${esc(t("forwardProjection"))}</span><strong>${flexibleNumber(projection.at(-1).value)}</strong></div><div class="cagr-bars">${projection.map((item) => `<div class="cagr-bar"><div class="cagr-bar-value">${flexibleNumber(item.value)}</div><div class="cagr-bar-track"><span style="transform:scaleY(${Math.max(0, Math.abs(item.value) / maxValue)})"></span></div><small>${esc(t("yearLabel").replace("{year}", item.year))}</small></div>`).join("")}</div></div>
    </div>`;
    showError("#cagr-error", null);
  } catch (error) {
    $("#cagr-results").innerHTML = "";
    showError("#cagr-error", error);
  }
}

function renderAll() {
  $("#fx-updated-at").textContent = fxSnapshotHkt ? `${t("fxSnapshot")} · ${fxSnapshotHkt}` : "";
  renderConverter();
  renderBreakeven();
  renderReverse();
  renderCagr();
}

function markActiveTool(id) {
  $$("[data-tool-nav]").forEach((link) => {
    const active = link.dataset.toolNav === id;
    link.classList.toggle("is-active", active);
    if (active) link.setAttribute("aria-current", "location"); else link.removeAttribute("aria-current");
  });
}

const presets = {
  popmart: { amount: 13037.7, currency: "RMB", unit: "million" },
  rent: { amount: 505104, currency: "RMB", unit: "thousand" },
  japan: { amount: 1450, currency: "JPY", unit: "yi" },
};

document.addEventListener("click", (event) => {
  const button = event.target.closest("[data-convert-preset]");
  if (!button) return;
  const preset = presets[button.dataset.convertPreset];
  $("#convert-amount").value = preset.amount;
  $("#convert-currency").value = preset.currency;
  $("#convert-unit").value = preset.unit;
  renderConverter();
});

$$("form").forEach((form) => form.addEventListener("submit", (event) => event.preventDefault()));
$("#converter-form").addEventListener("input", (event) => { if (event.target.id.startsWith("fx-")) fxTouched = true; renderConverter(); });
$("#breakeven-form").addEventListener("input", renderBreakeven);
$("#reverse-form").addEventListener("input", renderReverse);
$("#cagr-form").addEventListener("input", renderCagr);
document.addEventListener("cool01:language", renderAll);
window.addEventListener("hashchange", () => markActiveTool(location.hash.slice(1) || "converter"));

const observer = new IntersectionObserver((entries) => {
  const visible = entries.filter((entry) => entry.isIntersecting).sort((a, b) => b.intersectionRatio - a.intersectionRatio)[0];
  if (visible) markActiveTool(visible.target.id);
}, { rootMargin: "-18% 0px -58%", threshold: [0, .15, .4] });
$$(".tool-section").forEach((section) => observer.observe(section));

initI18n();
markActiveTool(location.hash.slice(1) || "converter");
renderAll();
fetch("../data/market-pulse.json").then((response) => response.ok ? response.json() : null).then((pulse) => {
  if (!pulse) return;
  fxSnapshotHkt = pulse.updatedAtHkt;
  $("#fx-updated-at").textContent = `${t("fxSnapshot")} · ${fxSnapshotHkt}`;
  if (!fxTouched) {
    for (const currency of ["HKD", "RMB", "JPY"]) {
      const value = pulse?.fxRatesToUsd?.[currency];
      const input = document.getElementById(`fx-${currency}`);
      if (input && Number.isFinite(Number(value)) && Number(value) > 0) {
        input.value = value;
      }
    }
    renderConverter();
  }
}).catch(() => {});
