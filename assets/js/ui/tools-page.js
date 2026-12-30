import { initI18n, currentLanguage, localize, t, tr } from "./i18n.js";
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

function friendlyToolError(error) {
  const msg = String(error?.message || "");
  if (msg.includes("grossMarginPct")) {
    return tr("毛利率须在 0%（不含）至 100% 之间，请重新输入。", "Gross margin must be greater than 0% and at most 100%.");
  }
  if (msg.includes("avgOrderValue")) {
    return tr("平均客单价必须大于 0。", "Average order value must be greater than 0.");
  }
  if (msg.includes("operatingDaysPerMonth")) {
    return tr("每月营业天数须在 1 至 31 天之间。", "Operating days per month must be between 1 and 31.");
  }
  if (msg.includes("fixedTotal")) {
    return tr("每月租金、人工与其他固定开支之和必须大于 0。", "Total monthly fixed costs (rent, labor, and other) must be greater than 0.");
  }
  if (msg.includes("monthlyRent") || msg.includes("monthlyLabor") || msg.includes("monthlyOtherFixed") || msg.includes("initialCapex") || msg.includes("simulatedDailyOrders")) {
    return tr("门店各项费用、投入与日单量不能为负数，请输入有效数字。", "Costs, initial outlay, and daily orders must be valid non-negative numbers.");
  }
  if (msg.includes("fxRatesToUsd")) {
    return tr("所有参考汇率必须大于 0，请检查微调汇率输入框。", "All exchange rates must be positive numbers greater than 0.");
  }
  if (msg.includes("amount")) {
    return tr("请输入有效的财报金额数字。", "Please enter a valid numeric filing amount.");
  }
  if (msg.includes("discountRatePct") && msg.includes("terminalGrowthPct")) {
    return tr("折现率必须严格高于永续增长率，才能计算合理终值。", "Discount rate must be strictly higher than terminal growth rate.");
  }
  if (msg.includes("currentMultiple") && msg.includes("[-90%, 500%]")) {
    return tr("当前输入的估值倍数超出合理反推区间，请调低倍数或检查折现率设置。", "The valuation multiple falls outside the solvable growth range; adjust the multiple or discount rate.");
  }
  if (msg.includes("currentMultiple")) {
    return tr("当前盈利倍数（P/E）必须大于 0。", "Current valuation multiple (P/E) must be greater than 0.");
  }
  if (msg.includes("highGrowthYears")) {
    return tr("前段增长年数须为 1 至 15 之间的整数。", "High-growth horizon must be a whole number between 1 and 15 years.");
  }
  if (msg.includes("fcfConversionRatio")) {
    return tr("自由现金流转化率必须大于 0。", "Free cash flow conversion ratio must be greater than 0.");
  }
  if (msg.includes("startValue") || msg.includes("endValue")) {
    return tr("起点值与终点值必须大于 0，才能计算复合增速。", "Starting and ending values must both be greater than 0.");
  }
  if (msg.includes("cagrPct")) {
    return tr("投影年复合增速须高于 -100%。", "Projected CAGR must be greater than -100%.");
  }
  if (msg.includes("years")) {
    return tr("年数须为 1 至 100 之间的整数。", "Number of years must be a whole number between 1 and 100.");
  }
  return tr("输入数值超出有效范围，请检查后重试。", "Please enter valid numbers within the supported range.");
}

function showError(id, error) {
  const node = $(id);
  node.hidden = !error;
  node.textContent = error ? friendlyToolError(error) : "";
}

const READOUT_INPUT_IDS = [
  "convert-amount",
  "store-rent",
  "store-labor",
  "store-other",
  "store-capex",
  "cagr-start",
  "cagr-end",
];

function updateLargeInputReadouts() {
  for (const id of READOUT_INPUT_IDS) {
    const input = document.getElementById(id);
    if (!input) continue;
    const label = input.closest("label");
    if (!label) continue;
    let hint = label.querySelector(".input-readout-hint");
    if (!hint) {
      const titleSpan = label.querySelector("span");
      if (titleSpan) {
        const row = document.createElement("div");
        row.className = "input-label-row";
        titleSpan.replaceWith(row);
        row.appendChild(titleSpan);
        hint = document.createElement("em");
        hint.className = "input-readout-hint";
        row.appendChild(hint);
      }
    }
    if (!hint) continue;
    const val = input.valueAsNumber;
    if (Number.isFinite(val) && Math.abs(val) >= 1000) {
      hint.textContent = `= ${val.toLocaleString(locale(), { maximumFractionDigits: 2 })}`;
      hint.hidden = false;
    } else {
      hint.textContent = "";
      hint.hidden = true;
    }
  }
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
  updateLargeInputReadouts();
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
  updateLargeInputReadouts();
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
  updateLargeInputReadouts();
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
        input.value = Number(value).toFixed(4);
      }
    }
    renderConverter();
  }
}).catch(() => {});
