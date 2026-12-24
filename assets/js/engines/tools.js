/**
 * 口袋算账工具箱纯计算引擎；不读取 DOM，也不修改输入对象。
 * Pure calculation engine for the Pocket Finance Toolkit; no DOM access or input mutation.
 */

export const UNIT_MULTIPLIERS = Object.freeze({
  raw: 1,
  thousand: 1e3,
  million: 1e6,
  yi: 1e8,
  billion: 1e9,
});

const CURRENCIES = Object.freeze(["RMB", "HKD", "USD", "JPY"]);

const COMMON_UNITS = Object.freeze({
  RMB: Object.freeze([
    { unit: "million", multiplier: UNIT_MULTIPLIERS.million, label: { zh: "百万元人民币", en: "RMB million" } },
    { unit: "yi", multiplier: UNIT_MULTIPLIERS.yi, label: { zh: "亿元人民币", en: "RMB 100 million" } },
  ]),
  HKD: Object.freeze([
    { unit: "million", multiplier: UNIT_MULTIPLIERS.million, label: { zh: "百万港元", en: "HKD million" } },
    { unit: "yi", multiplier: UNIT_MULTIPLIERS.yi, label: { zh: "亿港元", en: "HKD 100 million" } },
  ]),
  USD: Object.freeze([
    { unit: "million", multiplier: UNIT_MULTIPLIERS.million, label: { zh: "百万美元", en: "USD million" } },
    { unit: "billion", multiplier: UNIT_MULTIPLIERS.billion, label: { zh: "十亿美元", en: "USD billion" } },
  ]),
  JPY: Object.freeze([
    { unit: "million", multiplier: UNIT_MULTIPLIERS.million, label: { zh: "百万日元", en: "JPY million" } },
    { unit: "yi", multiplier: UNIT_MULTIPLIERS.yi, label: { zh: "亿日元", en: "JPY 100 million" } },
  ]),
});

function assertInputObject(input, toolName) {
  if (!input || typeof input !== "object" || Array.isArray(input)) {
    throw new Error(`${toolName} 输入必须是对象。/ ${toolName} input must be an object.`);
  }
}

function assertFiniteNumber(value, name) {
  if (typeof value !== "number" || !Number.isFinite(value)) {
    throw new Error(`${name} 必须是有限数字。/ ${name} must be a finite number.`);
  }
}

function assertRange(value, name, minimum, maximum, minimumExclusive = false) {
  assertFiniteNumber(value, name);
  const belowMinimum = minimumExclusive ? value <= minimum : value < minimum;
  if (belowMinimum || (maximum !== undefined && value > maximum)) {
    const minimumText = minimumExclusive ? `>${minimum}` : `>=${minimum}`;
    const maximumText = maximum === undefined ? "" : ` 且 <=${maximum}`;
    throw new Error(
      `${name} 必须 ${minimumText}${maximumText}。/ ${name} must be ${minimumText}${maximumText}.`,
    );
  }
}

function assertFiniteResult(value, name) {
  if (!Number.isFinite(value)) {
    throw new Error(`${name} 的计算结果不是有限数字，请检查输入规模。/ ${name} produced a non-finite result; check input magnitudes.`);
  }
}

/**
 * 将财报金额先折成美元原值，再折成四种货币的原始金额及常用财报单位。
 * Convert a filing amount through raw USD into four currencies and filing-friendly units.
 */
export function convertFilingAmount(input) {
  assertInputObject(input, "convertFilingAmount / 财报货币换算");
  const { amount, fromCurrency, fromUnit, fxRatesToUsd } = input;

  assertFiniteNumber(amount, "amount / 财报金额");
  if (!CURRENCIES.includes(fromCurrency)) {
    throw new Error("fromCurrency 仅支持 RMB、HKD、USD、JPY。/ fromCurrency must be one of RMB, HKD, USD, JPY.");
  }
  if (!Object.prototype.hasOwnProperty.call(UNIT_MULTIPLIERS, fromUnit)) {
    throw new Error("fromUnit 仅支持 raw、thousand、million、yi、billion。/ fromUnit must be one of raw, thousand, million, yi, billion.");
  }
  assertInputObject(fxRatesToUsd, "fxRatesToUsd / 美元兑各币种汇率");
  for (const currency of CURRENCIES) {
    assertRange(fxRatesToUsd[currency], `fxRatesToUsd.${currency} / ${currency} 汇率`, 0, undefined, true);
  }

  const rawUsd = (amount * UNIT_MULTIPLIERS[fromUnit]) / fxRatesToUsd[fromCurrency];
  assertFiniteResult(rawUsd, "rawUsd / 美元原值");

  const targets = CURRENCIES.map((currency) => {
    const rawValue = rawUsd * fxRatesToUsd[currency];
    assertFiniteResult(rawValue, `${currency} rawValue / ${currency} 原值`);
    return {
      currency,
      rawValue,
      commonUnits: COMMON_UNITS[currency].map(({ unit, multiplier, label }) => ({
        unit,
        value: rawValue / multiplier,
        label: { zh: label.zh, en: label.en },
      })),
    };
  });

  return { rawUsd, targets };
}

/**
 * 单店 CVP 保本与模拟回本计算。
 * Store-level CVP breakeven and simulated payback calculation.
 */
export function calculateStoreBreakeven(input) {
  assertInputObject(input, "calculateStoreBreakeven / 单店保本");
  const {
    monthlyRent,
    monthlyLabor,
    monthlyOtherFixed = 0,
    avgOrderValue,
    grossMarginPct,
    operatingDaysPerMonth = 30,
    initialCapex = 0,
    simulatedDailyOrders = null,
  } = input;

  assertRange(monthlyRent, "monthlyRent / 月租", 0);
  assertRange(monthlyLabor, "monthlyLabor / 每月人工", 0);
  assertRange(monthlyOtherFixed, "monthlyOtherFixed / 其他每月固定成本", 0);
  assertRange(avgOrderValue, "avgOrderValue / 客单价", 0, undefined, true);
  assertRange(grossMarginPct, "grossMarginPct / 毛利率", 0, 100, true);
  assertRange(operatingDaysPerMonth, "operatingDaysPerMonth / 每月营业天数", 1, 31);
  assertRange(initialCapex, "initialCapex / 初始投入", 0);
  if (simulatedDailyOrders !== null) {
    assertRange(simulatedDailyOrders, "simulatedDailyOrders / 模拟日单量", 0);
  }

  const fixedTotal = monthlyRent + monthlyLabor + monthlyOtherFixed;
  assertRange(fixedTotal, "fixedTotal / 每月总固定成本", 0, undefined, true);
  const unitContribution = avgOrderValue * (grossMarginPct / 100);
  const monthlyBreakevenOrders = fixedTotal / unitContribution;
  const dailyBreakevenOrdersExact = monthlyBreakevenOrders / operatingDaysPerMonth;
  const dailyBreakevenOrdersCeil = Math.ceil(dailyBreakevenOrdersExact);
  const dailyLandlordOrders = Math.ceil((monthlyRent / operatingDaysPerMonth) / unitContribution);
  [
    unitContribution,
    monthlyBreakevenOrders,
    dailyBreakevenOrdersExact,
    dailyBreakevenOrdersCeil,
    dailyLandlordOrders,
  ].forEach((value, index) => assertFiniteResult(value, `breakeven[${index}] / 保本结果 ${index}`));

  const result = {
    fixedTotal,
    unitContribution,
    monthlyBreakevenOrders,
    dailyBreakevenOrdersExact,
    dailyBreakevenOrdersCeil,
    dailyLandlordOrders,
    monthlyNetProfit: null,
    paybackMonths: null,
    canPayback: false,
  };

  if (simulatedDailyOrders !== null) {
    result.monthlyNetProfit =
      simulatedDailyOrders * operatingDaysPerMonth * unitContribution - fixedTotal;
    assertFiniteResult(result.monthlyNetProfit, "monthlyNetProfit / 每月净利润");
    result.canPayback = initialCapex > 0 && result.monthlyNetProfit > 0;
    if (result.canPayback) {
      result.paybackMonths = initialCapex / result.monthlyNetProfit;
      assertFiniteResult(result.paybackMonths, "paybackMonths / 回本月数");
    }
  }

  return result;
}

function reverseDcfMultiple(growth, discountRate, terminalGrowth, years, conversionRatio) {
  let multiple = 0;
  for (let year = 1; year <= years; year += 1) {
    multiple +=
      (conversionRatio * (1 + growth) ** year) / (1 + discountRate) ** year;
  }
  multiple +=
    (conversionRatio * (1 + growth) ** years * (1 + terminalGrowth)) /
    ((discountRate - terminalGrowth) * (1 + discountRate) ** years);
  assertFiniteResult(multiple, "M(g) / Reverse DCF 估值倍数");
  return multiple;
}

/**
 * 在 [-0.90, 5.00] 内固定执行 70 次二分，反推当前倍数隐含的利润 CAGR。
 * Run exactly 70 bisections over [-0.90, 5.00] to infer the implied profit CAGR.
 */
export function solveImpliedGrowth(input) {
  assertInputObject(input, "solveImpliedGrowth / 隐含增速反推");
  const {
    currentMultiple,
    discountRatePct,
    terminalGrowthPct = 3.0,
    highGrowthYears = 5,
    fcfConversionRatio = 1.0,
  } = input;

  assertRange(currentMultiple, "currentMultiple / 当前估值倍数", 0, undefined, true);
  assertFiniteNumber(discountRatePct, "discountRatePct / 折现率");
  assertFiniteNumber(terminalGrowthPct, "terminalGrowthPct / 永续增长率");
  if (discountRatePct <= terminalGrowthPct) {
    throw new Error(
      "discountRatePct 必须大于 terminalGrowthPct，否则终值无意义。/ discountRatePct must be greater than terminalGrowthPct; otherwise terminal value is undefined.",
    );
  }
  if (!Number.isInteger(highGrowthYears) || highGrowthYears < 1 || highGrowthYears > 15) {
    throw new Error("highGrowthYears 必须是 1 至 15 的整数。/ highGrowthYears must be an integer from 1 to 15.");
  }
  assertRange(fcfConversionRatio, "fcfConversionRatio / 自由现金流转化率", 0, undefined, true);
  if (discountRatePct === -100) {
    throw new Error("discountRatePct 不能为 -100%，否则折现分母为零。/ discountRatePct cannot be -100% because the discount denominator would be zero.");
  }

  const discountRate = discountRatePct / 100;
  const terminalGrowth = terminalGrowthPct / 100;
  const valueAt = (growth) =>
    reverseDcfMultiple(growth, discountRate, terminalGrowth, highGrowthYears, fcfConversionRatio);

  let low = -0.9;
  let high = 5.0;
  const lowMultiple = valueAt(low);
  const highMultiple = valueAt(high);
  if (
    lowMultiple > highMultiple ||
    currentMultiple < lowMultiple ||
    currentMultiple > highMultiple
  ) {
    throw new Error(
      "currentMultiple 超出 [-90%, 500%] 增速搜索区间可支持的估值范围。/ currentMultiple is outside the valuation range supported by the [-90%, 500%] growth search interval.",
    );
  }

  for (let iteration = 0; iteration < 70; iteration += 1) {
    const midpoint = (low + high) / 2;
    if (valueAt(midpoint) < currentMultiple) low = midpoint;
    else high = midpoint;
  }

  const impliedGrowth = (low + high) / 2;
  let impliedCagrPct = impliedGrowth * 100;
  // 二分终点仍受 IEEE-754 舍入影响；仅把 10/25 边界噪声归一到精确边界。
  // Normalize only tiny IEEE-754 noise at 10/25 so the inclusive tier rule stays literal.
  const boundaryTolerancePct = 1e-10;
  if (Math.abs(impliedCagrPct - 10) <= boundaryTolerancePct) impliedCagrPct = 10;
  else if (Math.abs(impliedCagrPct - 25) <= boundaryTolerancePct) impliedCagrPct = 25;
  const profitMultiplierYearN = (1 + impliedGrowth) ** highGrowthYears;
  assertFiniteResult(profitMultiplierYearN, "profitMultiplierYearN / 第 N 年利润倍数");
  const expectationTier =
    impliedCagrPct < 10 ? "conservative" : impliedCagrPct <= 25 ? "moderate" : "aggressive";

  return { impliedCagrPct, profitMultiplierYearN, expectationTier };
}

/** 给定起止值与年数，计算总倍数及年复合增速。 */
export function calculateCagr(input) {
  assertInputObject(input, "calculateCagr / CAGR 反算");
  const { startValue, endValue, years } = input;
  assertRange(startValue, "startValue / 起点值", 0, undefined, true);
  assertRange(endValue, "endValue / 终点值", 0, undefined, true);
  assertRange(years, "years / 年数", 0, undefined, true);

  const totalMultiple = endValue / startValue;
  const cagrPct = (totalMultiple ** (1 / years) - 1) * 100;
  assertFiniteResult(totalMultiple, "totalMultiple / 总倍数");
  assertFiniteResult(cagrPct, "cagrPct / 年复合增速");
  return { cagrPct, totalMultiple };
}

/**
 * 返回第 0 年至第 N 年的逐年值，供 UI 直接绘制阶梯柱状条。
 * Return year 0 through year N as {year, value} rows for the UI chart.
 */
export function projectCagr(input) {
  assertInputObject(input, "projectCagr / CAGR 正算");
  const { startValue, cagrPct, years } = input;
  assertRange(startValue, "startValue / 起点值", 0, undefined, true);
  assertRange(cagrPct, "cagrPct / 年复合增速", -100, undefined, true);
  if (!Number.isInteger(years) || years < 1 || years > 100) {
    throw new Error("years 必须是 1 至 100 的整数。/ years must be an integer from 1 to 100.");
  }

  return Array.from({ length: years + 1 }, (_, year) => {
    const value = startValue * (1 + cagrPct / 100) ** year;
    assertFiniteResult(value, `year ${year} value / 第 ${year} 年数值`);
    return { year, value };
  });
}
