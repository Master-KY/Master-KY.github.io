/**
 * 零依赖跨行业三模估值引擎：
 * 1) 实体企业默认模式（FCFF DCF）：自由现金流折现 + 净现金桥（消费、零售、科技、制造等）。
 * 2) 商业银行专有模式（Residual Income / Excess Return）：剩余收益（超额收益）折现模型，
 *    满足 V0 = BV0 + Σ PV((ROE_t - Ke) × BV_{t-1}) + PV(TV_N)，稳态下严格收敛至 Gordon P/B = (ROE - g)/(Ke - g)。
 * 3) 人寿保险专有模式（Appraisal Value / EV + NBV）：精算评估价值模型，
 *    满足 Equity Value = EV_0 × evMultiplier + Σ_{t=1..H} VONB_t / (1 + Ke)^t（有限护城河期限年末折现，无永续项泡沫）。
 *
 * 折现约定：显性期与终值均采用年末折现（year-end discounting）。
 * Both explicit-period flows and terminal value use year-end discounting.
 */

const FCFF_ASSUMPTION_FIELDS = [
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

const RESIDUAL_INCOME_FIELDS = [
  "projectionYears",
  "roeTargetPct",
  "costOfEquityPct",
  "payoutRatioPct",
  "terminalGrowthPct",
];

const APPRAISAL_VALUE_FIELDS = [
  "projectionYears",
  "nbvHorizonYears",
  "baseEmbeddedValue",
  "baseVonb",
  "evMultiplierPct",
  "vonbGrowth5YrPct",
  "riskDiscountRatePct",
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

function terminalSpreadError(discountRate, growth, label = "WACC") {
  const error = new Error(
    `${label} (${discountRate}%) 必须大于永续增长率 g (${growth}%)，否则终值无意义。/ ` +
      `${label} (${discountRate}%) must be greater than terminal growth g (${growth}%); otherwise terminal value is undefined.`,
  );
  error.code = "INVALID_TERMINAL_SPREAD";
  return error;
}

/**
 * 银行业 / 金融机构剩余收益（Excess Return / Residual Income）估值模型。
 * 公式：Equity Value = BV0 + Σ [ (ROE_t - Ke) × BV_{t-1} / (1 + Ke)^t ] + [ ((ROE_N - Ke) × BV_N) / (Ke - g) ] / (1 + Ke)^N
 */
export function runResidualIncome(input) {
  if (!input || typeof input !== "object" || Array.isArray(input)) {
    throw new Error("Residual Income 输入必须是对象。/ Residual Income input must be an object.");
  }

  const {
    assumptions,
    dilutedSharesMillion,
    fxRateRmbToHkd,
  } = input;

  if (!assumptions || typeof assumptions !== "object" || Array.isArray(assumptions)) {
    throw new Error("assumptions 必须是对象。/ assumptions must be an object.");
  }

  for (const field of RESIDUAL_INCOME_FIELDS) {
    assertFiniteNumber(assumptions[field], `assumptions.${field}`);
  }

  const baseBookValue = Number.isFinite(input.baseBookValue)
    ? input.baseBookValue
    : assumptions.baseBookValue;
  assertRange(baseBookValue, "baseBookValue / 期初归母普通股净资产", 0, undefined, true);
  assertRange(dilutedSharesMillion, "dilutedSharesMillion / 摊薄股数", 0, undefined, true);
  assertRange(fxRateRmbToHkd, "fxRateRmbToHkd / 报表币种兑交易币种汇率", 0, undefined, true);

  const years = assumptions.projectionYears;
  if (!Number.isInteger(years) || years < 1) {
    throw new Error(
      "projectionYears 必须是至少为 1 的整数。/ projectionYears must be an integer of at least 1.",
    );
  }

  const baseRoePct = Number.isFinite(input.baseRoePct)
    ? input.baseRoePct
    : Number.isFinite(assumptions.baseRoePct)
      ? assumptions.baseRoePct
      : assumptions.roeTargetPct;

  assertRange(baseRoePct, "baseRoePct / 基期 ROE", -50, 100);
  assertRange(assumptions.roeTargetPct, "roeTargetPct / 目标可持续 ROE", -50, 100);
  assertRange(assumptions.costOfEquityPct, "costOfEquityPct / 股权成本 Ke", 0, undefined, true);
  assertRange(assumptions.payoutRatioPct, "payoutRatioPct / 分红派息率", 0, 100);
  assertRange(assumptions.terminalGrowthPct, "terminalGrowthPct / 永续增长率", -50, undefined, true);

  const ke = assumptions.costOfEquityPct / 100;
  const payout = assumptions.payoutRatioPct / 100;
  const terminalGrowth = assumptions.terminalGrowthPct / 100;

  if (ke <= terminalGrowth) {
    throw terminalSpreadError(assumptions.costOfEquityPct, assumptions.terminalGrowthPct, "Ke");
  }

  const yearlyProjection = [];
  let openingBv = baseBookValue;
  let explicitPeriodPv = 0;

  for (let year = 1; year <= years; year += 1) {
    const roePct = baseRoePct + (assumptions.roeTargetPct - baseRoePct) * (year / years);
    const roe = roePct / 100;
    const netIncome = openingBv * roe;
    const dividends = Math.max(0, netIncome * payout);
    const retainedEarnings = netIncome - dividends;
    const closingBv = openingBv + retainedEarnings;
    const capitalCharge = openingBv * ke;
    const residualIncome = netIncome - capitalCharge;
    const discountFactor = 1 / (1 + ke) ** year;
    const pvResidualIncome = residualIncome * discountFactor;

    const calculated = [
      openingBv, roePct, netIncome, dividends, closingBv, capitalCharge, residualIncome, discountFactor, pvResidualIncome,
    ];
    if (!calculated.every(Number.isFinite)) {
      throw new Error(
        `第 ${year} 年出现非有限剩余收益计算结果。/ Year ${year} produced a non-finite residual income result.`,
      );
    }

    yearlyProjection.push({
      year,
      openingBookValue: openingBv,
      roePct,
      netIncome,
      dividends,
      closingBookValue: closingBv,
      capitalCharge,
      residualIncome,
      fcff: residualIncome,
      discountFactor,
      pvResidualIncome,
      pvFcff: pvResidualIncome,
    });

    explicitPeriodPv += pvResidualIncome;
    openingBv = closingBv;
  }

  const lastYear = yearlyProjection[yearlyProjection.length - 1];
  const terminalRoe = assumptions.roeTargetPct / 100;
  // 第 N+1 年超额收益基于第 N 年末净资产 BV_N 产生：(ROE_target - Ke) × BV_N。
  const nextResidualIncome = (terminalRoe - ke) * lastYear.closingBookValue;
  const terminalValue = nextResidualIncome / (ke - terminalGrowth);
  const pvTerminalValue = terminalValue * lastYear.discountFactor;
  const totalExcessPv = explicitPeriodPv + pvTerminalValue;
  const rawEquityValue = baseBookValue + totalExcessPv;
  const equityValue = Math.max(0, rawEquityValue);
  const perShareHkd = (equityValue / dilutedSharesMillion) * fxRateRmbToHkd;
  const impliedPb = baseBookValue > 0 ? equityValue / baseBookValue : null;
  const terminalValuePct = equityValue === 0 ? null : (pvTerminalValue / equityValue) * 100;

  if (![terminalValue, pvTerminalValue, rawEquityValue, equityValue, perShareHkd].every(Number.isFinite)) {
    throw new Error(
      "Residual Income 出现非有限估值结果，请检查输入。/ Residual Income produced a non-finite valuation result.",
    );
  }

  return {
    modelType: "residual_income",
    discountConvention: "year_end",
    baseBookValue,
    yearlyProjection,
    explicitPeriodPv,
    terminalValue,
    pvTerminalValue,
    totalExcessPv,
    enterpriseValue: equityValue,
    equityValue,
    perShareHkd,
    impliedPb,
    terminalValuePct,
  };
}

/**
 * 寿险精算评估价值模型（Appraisal Value = Adjusted EV + PV of Finite-Horizon New Business Value）。
 * 公式：Equity Value = EV_0 × (evMultiplierPct / 100) + Σ_{t=1..H} [ VONB_t / (1 + Ke)^t ]
 * 前 projectionYears 年按 vonbGrowth5YrPct 增长，之后至 nbvHorizonYears 年按 terminalGrowthPct 衰减，全部年末折现。
 */
export function runAppraisalValue(input) {
  if (!input || typeof input !== "object" || Array.isArray(input)) {
    throw new Error("Appraisal Value 输入必须是对象。/ Appraisal Value input must be an object.");
  }

  const {
    assumptions,
    dilutedSharesMillion,
    fxRateRmbToHkd,
  } = input;

  if (!assumptions || typeof assumptions !== "object" || Array.isArray(assumptions)) {
    throw new Error("assumptions 必须是对象。/ assumptions must be an object.");
  }

  for (const field of APPRAISAL_VALUE_FIELDS) {
    assertFiniteNumber(assumptions[field], `assumptions.${field}`);
  }

  const baseEmbeddedValue = Number.isFinite(input.baseEmbeddedValue)
    ? input.baseEmbeddedValue
    : assumptions.baseEmbeddedValue;
  const baseVonb = Number.isFinite(input.baseVonb)
    ? input.baseVonb
    : assumptions.baseVonb;

  assertRange(baseEmbeddedValue, "baseEmbeddedValue / 期末内含价值 EV", 0, undefined, true);
  assertRange(baseVonb, "baseVonb / 基期新业务价值 VONB", 0, undefined, true);
  assertRange(dilutedSharesMillion, "dilutedSharesMillion / 期末净流通股数", 0, undefined, true);
  assertRange(fxRateRmbToHkd, "fxRateRmbToHkd / 报表币种兑交易币种汇率", 0, undefined, true);

  const projectionYears = assumptions.projectionYears;
  const nbvHorizonYears = assumptions.nbvHorizonYears;
  if (!Number.isInteger(projectionYears) || projectionYears < 1) {
    throw new Error(
      "projectionYears 必须是至少为 1 的整数。/ projectionYears must be an integer of at least 1.",
    );
  }
  if (!Number.isInteger(nbvHorizonYears) || nbvHorizonYears < projectionYears) {
    throw new Error(
      "nbvHorizonYears 必须是不小于 projectionYears 的整数。/ nbvHorizonYears must be an integer >= projectionYears.",
    );
  }

  assertRange(assumptions.evMultiplierPct, "evMultiplierPct / EV 调整倍数", 0, 250);
  assertRange(assumptions.vonbGrowth5YrPct, "vonbGrowth5YrPct / 5 年 VONB 增速", -50, 100);
  assertRange(assumptions.riskDiscountRatePct, "riskDiscountRatePct / 风险折现率 Ke", 0, undefined, true);
  assertRange(assumptions.terminalGrowthPct, "terminalGrowthPct / 衰减期 VONB 增速", -50, 50);

  const ke = assumptions.riskDiscountRatePct / 100;
  const yearlyProjection = [];
  let currentVonb = baseVonb;
  let pvNewBusiness = 0;

  for (let year = 1; year <= nbvHorizonYears; year += 1) {
    const growthPct = year <= projectionYears
      ? assumptions.vonbGrowth5YrPct
      : assumptions.terminalGrowthPct;
    currentVonb *= 1 + growthPct / 100;
    const discountFactor = 1 / (1 + ke) ** year;
    const pvVonb = currentVonb * discountFactor;

    if (![currentVonb, discountFactor, pvVonb].every(Number.isFinite)) {
      throw new Error(
        `第 ${year} 年出现非有限评估价值计算结果。/ Year ${year} produced a non-finite appraisal value result.`,
      );
    }

    yearlyProjection.push({
      year,
      growthPct,
      vonb: currentVonb,
      fcff: currentVonb,
      discountFactor,
      pvVonb,
      pvFcff: pvVonb,
    });
    pvNewBusiness += pvVonb;
  }

  const adjustedEmbeddedValue = baseEmbeddedValue * (assumptions.evMultiplierPct / 100);
  const rawEquityValue = adjustedEmbeddedValue + pvNewBusiness;
  const equityValue = Math.max(0, rawEquityValue);
  const perShareHkd = (equityValue / dilutedSharesMillion) * fxRateRmbToHkd;
  const impliedPev = equityValue / baseEmbeddedValue;
  const impliedNbvMultiple = pvNewBusiness / baseVonb;
  const newBusinessSharePct = equityValue === 0 ? null : (pvNewBusiness / equityValue) * 100;

  if (![adjustedEmbeddedValue, pvNewBusiness, equityValue, perShareHkd, impliedPev, impliedNbvMultiple].every(Number.isFinite)) {
    throw new Error(
      "Appraisal Value 出现非有限估值结果，请检查输入。/ Appraisal Value produced a non-finite valuation result.",
    );
  }

  return {
    modelType: "appraisal_value",
    discountConvention: "year_end",
    baseEmbeddedValue,
    baseAdjustedNetWorth: Number.isFinite(assumptions.baseAdjustedNetWorth) ? assumptions.baseAdjustedNetWorth : null,
    baseValueOfInForce: Number.isFinite(assumptions.baseValueOfInForce) ? assumptions.baseValueOfInForce : null,
    baseVonb,
    adjustedEmbeddedValue,
    pvNewBusiness,
    yearlyProjection,
    explicitPeriodPv: pvNewBusiness,
    terminalValue: 0,
    pvTerminalValue: 0,
    enterpriseValue: equityValue,
    equityValue,
    perShareHkd,
    impliedPev,
    impliedNbvMultiple,
    newBusinessSharePct,
    terminalValuePct: newBusinessSharePct,
  };
}

/**
 * @param {object} input
 * @returns {object} DCF、Residual Income 或 Appraisal Value 结果；与首页 market-pulse.js 零改动兼容。
 */
export function runDCF(input) {
  if (!input || typeof input !== "object" || Array.isArray(input)) {
    throw new Error("DCF 输入必须是对象。/ DCF input must be an object.");
  }

  if (input.assumptions && input.assumptions.valuationModel === "residual_income") {
    return runResidualIncome(input);
  }
  if (input.assumptions && input.assumptions.valuationModel === "appraisal_value") {
    return runAppraisalValue(input);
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
  for (const field of FCFF_ASSUMPTION_FIELDS) {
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
    throw terminalSpreadError(assumptions.waccBasePct, assumptions.terminalGrowthPct, "WACC");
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
 * 构建折现率（WACC 或 Ke）× 永续增长率 g 的二维矩阵（行=折现率，列=g）。
 * 每个有效单元格包含完整估值结果；折现率<=g 的单元格返回可识别错误，不产生 Infinity。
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

  const model = baseInput.assumptions.valuationModel;
  const isResidualIncome = model === "residual_income";
  const isAppraisalValue = model === "appraisal_value";

  return waccValues.map((waccPct) =>
    terminalGrowthValues.map((terminalGrowthPct) => {
      const cellBase = { waccPct, terminalGrowthPct };
      try {
        const nextAssumptions = isAppraisalValue
          ? {
              ...baseInput.assumptions,
              riskDiscountRatePct: waccPct,
              vonbGrowth5YrPct: terminalGrowthPct,
            }
          : isResidualIncome
            ? {
                ...baseInput.assumptions,
                costOfEquityPct: waccPct,
                terminalGrowthPct,
              }
            : {
                ...baseInput.assumptions,
                waccBasePct: waccPct,
                terminalGrowthPct,
              };
        const result = runDCF({
          ...baseInput,
          assumptions: nextAssumptions,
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
