/**
 * 零依赖 FCFF DCF 引擎。金额单位为人民币百万元，股数单位为百万股。
 * Zero-dependency FCFF DCF engine. Money is RMB million; shares are million.
 *
 * 折现约定：显性期 FCFF 与终值均采用年末折现（year-end discounting）。
 * Both explicit-period FCFF and terminal value use year-end discounting.
 */

const ASSUMPTION_FIELDS = [
  "projectionYears",
  "revenueCagr5YrBasePct",
  "grossMarginTargetPct",
  "ebitMarginTargetPct",
  "effectiveTaxRatePct",
  "capexPctOfRevenue",
  "daPctOfRevenue",
  "nwcChangePctOfRevenueDelta",
  "waccBasePct",
  "terminalGrowthPct",
];

function assertFiniteNumber(value, name) {
  if (typeof value !== "number" || !Number.isFinite(value)) {
    throw new Error(`${name} 必须是有限数字。/ ${name} must be a finite number.`);
  }
}

function assertRange(value, name, min, max, minExclusive = false) {
  assertFiniteNumber(value, name);
  const belowMin = minExclusive ? value <= min : value < min;
  if (belowMin || (max !== undefined && value > max)) {
    const minText = minExclusive ? `>${min}` : `>=${min}`;
    const maxText = max === undefined ? "" : ` 且 <=${max}`;
    throw new Error(
      `${name} 必须 ${minText}${maxText}。/ ${name} must be ${minText}${maxText}.`,
    );
  }
}

function terminalSpreadError(wacc, growth) {
  const error = new Error(
    `WACC (${wacc}%) 必须大于永续增长率 g (${growth}%)，否则终值无意义。/ ` +
      `WACC (${wacc}%) must be greater than terminal growth g (${growth}%); otherwise terminal value is undefined.`,
  );
  error.code = "INVALID_TERMINAL_SPREAD";
  return error;
}

/**
 * @param {object} input
 * @returns {object} DCF 结果；terminalValuePct 为终值现值占企业价值的百分比。
 */
export function runDCF(input) {
  if (!input || typeof input !== "object" || Array.isArray(input)) {
    throw new Error("DCF 输入必须是对象。/ DCF input must be an object.");
  }

  const {
    baseRevenue,
    baseEbitMarginPct,
    assumptions,
    netCashRmbMillion,
    dilutedSharesMillion,
    fxRateRmbToHkd,
  } = input;

  assertRange(baseRevenue, "baseRevenue / 基期收入", 0, undefined, true);
  assertRange(baseEbitMarginPct, "baseEbitMarginPct / 基期 EBIT 利润率", -100, 100);
  assertFiniteNumber(netCashRmbMillion, "netCashRmbMillion / 净现金");
  assertRange(dilutedSharesMillion, "dilutedSharesMillion / 摊薄股数", 0, undefined, true);
  assertRange(fxRateRmbToHkd, "fxRateRmbToHkd / 人民币兑港元汇率", 0, undefined, true);

  if (!assumptions || typeof assumptions !== "object" || Array.isArray(assumptions)) {
    throw new Error("assumptions 必须是对象。/ assumptions must be an object.");
  }
  for (const field of ASSUMPTION_FIELDS) {
    assertFiniteNumber(assumptions[field], `assumptions.${field}`);
  }

  const years = assumptions.projectionYears;
  if (!Number.isInteger(years) || years < 1) {
    throw new Error(
      "projectionYears 必须是至少为 1 的整数。/ projectionYears must be an integer of at least 1.",
    );
  }

  assertRange(
    assumptions.revenueCagr5YrBasePct,
    "revenueCagr5YrBasePct / 收入复合增长率",
    -100,
    undefined,
    true,
  );
  assertRange(assumptions.grossMarginTargetPct, "grossMarginTargetPct / 目标毛利率", 0, 100);
  assertRange(assumptions.ebitMarginTargetPct, "ebitMarginTargetPct / 目标 EBIT 利润率", -100, 100);
  assertRange(assumptions.effectiveTaxRatePct, "effectiveTaxRatePct / 实际税率", 0, 100);
  assertRange(assumptions.capexPctOfRevenue, "capexPctOfRevenue / 资本开支占收入比", 0);
  assertRange(assumptions.daPctOfRevenue, "daPctOfRevenue / 折旧摊销占收入比", 0);
  assertFiniteNumber(
    assumptions.nwcChangePctOfRevenueDelta,
    "nwcChangePctOfRevenueDelta / 营运资金变动占收入增量比",
  );
  assertRange(assumptions.waccBasePct, "waccBasePct / WACC", 0, undefined, true);
  assertRange(assumptions.terminalGrowthPct, "terminalGrowthPct / 永续增长率", -100, undefined, true);

  const revenueGrowth = assumptions.revenueCagr5YrBasePct / 100;
  const taxRate = assumptions.effectiveTaxRatePct / 100;
  const capexRate = assumptions.capexPctOfRevenue / 100;
  const daRate = assumptions.daPctOfRevenue / 100;
  const nwcRate = assumptions.nwcChangePctOfRevenueDelta / 100;
  const wacc = assumptions.waccBasePct / 100;
  const terminalGrowth = assumptions.terminalGrowthPct / 100;

  if (wacc <= terminalGrowth) {
    throw terminalSpreadError(assumptions.waccBasePct, assumptions.terminalGrowthPct);
  }

  const yearlyProjection = [];
  let previousRevenue = baseRevenue;
  let explicitPeriodPv = 0;

  for (let year = 1; year <= years; year += 1) {
    const revenue = baseRevenue * (1 + revenueGrowth) ** year;
    const revenueDelta = revenue - previousRevenue;
    // 从基期利润率出发，在第 N 年恰好达到目标值（线性过渡）。
    const ebitMarginPct =
      baseEbitMarginPct + (assumptions.ebitMarginTargetPct - baseEbitMarginPct) * (year / years);
    const ebit = revenue * (ebitMarginPct / 100);
    const tax = ebit * taxRate;
    const nopat = ebit - tax;
    const da = revenue * daRate;
    const capex = revenue * capexRate;
    const nwcChange = revenueDelta * nwcRate;
    const fcff = nopat + da - capex - nwcChange;
    const discountFactor = 1 / (1 + wacc) ** year;
    const pvFcff = fcff * discountFactor;

    const calculatedValues = [revenue, ebit, tax, nopat, da, capex, nwcChange, fcff, discountFactor, pvFcff];
    if (!calculatedValues.every(Number.isFinite)) {
      throw new Error(
        `第 ${year} 年出现非有限计算结果，请检查输入规模。/ Year ${year} produced a non-finite result; check input magnitudes.`,
      );
    }

    yearlyProjection.push({
      year,
      revenue,
      revenueGrowthPct: assumptions.revenueCagr5YrBasePct,
      revenueDelta,
      ebitMarginPct,
      ebit,
      tax,
      nopat,
      da,
      capex,
      nwcChange,
      fcff,
      discountFactor,
      pvFcff,
    });
    explicitPeriodPv += pvFcff;
    previousRevenue = revenue;
  }

  const lastYear = yearlyProjection[yearlyProjection.length - 1];
  const terminalValue = (lastYear.fcff * (1 + terminalGrowth)) / (wacc - terminalGrowth);
  // 终值位于第 N 年末，因此使用与第 N 年 FCFF 相同的折现因子。
  const pvTerminalValue = terminalValue * lastYear.discountFactor;
  const enterpriseValue = explicitPeriodPv + pvTerminalValue;
  const equityValue = enterpriseValue + netCashRmbMillion;
  const perShareHkd = (equityValue / dilutedSharesMillion) * fxRateRmbToHkd;
  const terminalValuePct = enterpriseValue === 0 ? null : (pvTerminalValue / enterpriseValue) * 100;

  if (![terminalValue, pvTerminalValue, enterpriseValue, equityValue, perShareHkd].every(Number.isFinite)) {
    throw new Error(
      "DCF 出现非有限估值结果，请检查输入。/ DCF produced a non-finite valuation result; check the inputs.",
    );
  }

  return {
    discountConvention: "year_end",
    yearlyProjection,
    explicitPeriodPv,
    terminalValue,
    pvTerminalValue,
    enterpriseValue,
    equityValue,
    perShareHkd,
    terminalValuePct,
  };
}

/**
 * 构建 WACC × 永续增长率的二维矩阵（行=WACC，列=g）。
 * 每个有效单元格包含完整 DCF 结果；WACC<=g 的单元格返回可识别错误，不产生 Infinity。
 */
export function buildSensitivityMatrix(baseInput, waccValues, terminalGrowthValues) {
  if (!Array.isArray(waccValues) || waccValues.length === 0) {
    throw new Error("waccValues 必须是非空数组。/ waccValues must be a non-empty array.");
  }
  if (!Array.isArray(terminalGrowthValues) || terminalGrowthValues.length === 0) {
    throw new Error(
      "terminalGrowthValues 必须是非空数组。/ terminalGrowthValues must be a non-empty array.",
    );
  }
  if (!baseInput || typeof baseInput !== "object" || !baseInput.assumptions) {
    throw new Error("baseInput 必须包含 assumptions。/ baseInput must contain assumptions.");
  }

  waccValues.forEach((value) => assertFiniteNumber(value, "waccValues 元素 / entry"));
  terminalGrowthValues.forEach((value) => assertFiniteNumber(value, "terminalGrowthValues 元素 / entry"));

  return waccValues.map((waccPct) =>
    terminalGrowthValues.map((terminalGrowthPct) => {
      const cellBase = { waccPct, terminalGrowthPct };
      try {
        const result = runDCF({
          ...baseInput,
          assumptions: {
            ...baseInput.assumptions,
            waccBasePct: waccPct,
            terminalGrowthPct,
          },
        });
        return { status: "ok", ...cellBase, ...result, error: null, code: null };
      } catch (error) {
        return {
          status: "error",
          ...cellBase,
          yearlyProjection: [],
          explicitPeriodPv: null,
          terminalValue: null,
          pvTerminalValue: null,
          enterpriseValue: null,
          equityValue: null,
          perShareHkd: null,
          terminalValuePct: null,
          code: error.code || "DCF_ERROR",
          error: error.message,
        };
      }
    }),
  );
}
