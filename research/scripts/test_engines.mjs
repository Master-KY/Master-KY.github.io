import assert from "node:assert/strict";
import { runDCF, buildSensitivityMatrix } from "../../assets/js/engines/dcf.js";
import { evaluateForensics } from "../../assets/js/engines/forensics.js";
import { calculateCredibility } from "../../assets/js/engines/credibility.js";

const EPSILON = 1e-9;
let assertions = 0;

function closeTo(actual, expected, message, epsilon = EPSILON) {
  assertions += 1;
  assert.ok(
    Math.abs(actual - expected) <= epsilon,
    `${message}: expected ${expected}, received ${actual}`,
  );
}

function equal(actual, expected, message) {
  assertions += 1;
  assert.equal(actual, expected, message);
}

function deepEqual(actual, expected, message) {
  assertions += 1;
  assert.deepEqual(actual, expected, message);
}

function throwsWithCode(fn, code, message) {
  assertions += 1;
  assert.throws(fn, (error) => {
    assert.equal(error.code, code, message);
    return true;
  });
}

const baseInput = {
  baseRevenue: 1000,
  baseEbitMarginPct: 10,
  assumptions: {
    projectionYears: 3,
    revenueCagr5YrBasePct: 10,
    grossMarginTargetPct: 60,
    ebitMarginTargetPct: 20,
    effectiveTaxRatePct: 25,
    capexPctOfRevenue: 5,
    daPctOfRevenue: 3,
    nwcChangePctOfRevenueDelta: 2,
    waccBasePct: 10,
    terminalGrowthPct: 3,
  },
  netCashRmbMillion: 100,
  dilutedSharesMillion: 100,
  fxRateRmbToHkd: 1.1,
};

// 1. 正常 DCF 与逐年手算：第 1 年收入 1100、margin 13 1/3%、FCFF 86。
const dcf = runDCF(baseInput);
equal(dcf.discountConvention, "year_end", "必须明确采用年末折现");
equal(dcf.yearlyProjection.length, 3, "显性期年数");
closeTo(dcf.yearlyProjection[0].revenue, 1100, "第 1 年收入");
closeTo(dcf.yearlyProjection[0].ebitMarginPct, 10 + (20 - 10) / 3, "margin 线性过渡");
closeTo(dcf.yearlyProjection[0].ebit, 1100 * (40 / 3) / 100, "第 1 年 EBIT");
closeTo(dcf.yearlyProjection[0].nopat, 110, "第 1 年 NOPAT");
closeTo(dcf.yearlyProjection[0].da, 33, "第 1 年 D&A");
closeTo(dcf.yearlyProjection[0].capex, 55, "第 1 年 CapEx");
closeTo(dcf.yearlyProjection[0].nwcChange, (1100 - 1000) * 0.02, "第 1 年 ΔNWC");
closeTo(dcf.yearlyProjection[0].fcff, 110 + 33 - 55 - 2, "手算第 1 年 FCFF");
closeTo(dcf.yearlyProjection[0].discountFactor, 1 / 1.1, "第 1 年折现因子");
closeTo(dcf.yearlyProjection[0].pvFcff, 86 / 1.1, "第 1 年 FCFF 现值");
closeTo(dcf.yearlyProjection[1].fcff, 151.25 + 36.3 - 60.5 - 2.2, "手算第 2 年 FCFF");
closeTo(dcf.yearlyProjection[2].ebitMarginPct, 20, "最后一年达到目标 margin");
closeTo(dcf.yearlyProjection[2].fcff, 199.65 + 39.93 - 66.55 - 2.42, "手算第 3 年 FCFF");

const expectedTerminalValue = (dcf.yearlyProjection[2].fcff * 1.03) / (0.1 - 0.03);
const expectedPvTerminalValue = expectedTerminalValue / 1.1 ** 3;
const expectedExplicitPv = dcf.yearlyProjection.reduce((sum, year) => sum + year.pvFcff, 0);
const expectedEnterpriseValue = expectedExplicitPv + expectedPvTerminalValue;
closeTo(dcf.terminalValue, expectedTerminalValue, "Gordon Growth 终值");
closeTo(dcf.pvTerminalValue, expectedPvTerminalValue, "终值在第 N 年末折现");
closeTo(dcf.enterpriseValue, expectedEnterpriseValue, "企业价值");
closeTo(dcf.equityValue, expectedEnterpriseValue + 100, "股权价值加净现金");
closeTo(dcf.perShareHkd, ((expectedEnterpriseValue + 100) / 100) * 1.1, "港元每股价值");
closeTo(dcf.terminalValuePct, (expectedPvTerminalValue / expectedEnterpriseValue) * 100, "终值现值占比");

// 2. WACC<=g 返回可识别错误，其他非法输入也不得静默通过。
for (const [wacc, growth] of [[3, 3], [2, 3]]) {
  throwsWithCode(
    () => runDCF({
      ...baseInput,
      assumptions: { ...baseInput.assumptions, waccBasePct: wacc, terminalGrowthPct: growth },
    }),
    "INVALID_TERMINAL_SPREAD",
    "WACC<=g 必须有可识别错误码",
  );
}
assertions += 1;
assert.throws(() => runDCF({ ...baseInput, dilutedSharesMillion: 0 }), /摊薄股数|dilutedSharesMillion/);

// 3. 敏感性矩阵：行=WACC、列=g，非法组合为 error cell，不出现 Infinity。
const matrix = buildSensitivityMatrix(baseInput, [5, 10], [3, 5]);
equal(matrix.length, 2, "矩阵 WACC 行数");
equal(matrix[0].length, 2, "矩阵 g 列数");
equal(matrix[0][0].status, "ok", "5%>3% 为有效组合");
equal(matrix[0][1].status, "error", "5%=5% 为无效组合");
equal(matrix[0][1].code, "INVALID_TERMINAL_SPREAD", "矩阵保留可识别错误码");
equal(matrix[0][1].perShareHkd, null, "错误单元格不返回 Infinity");
equal(matrix[1][1].status, "ok", "10%>5% 为有效组合");
assertions += 1;
assert.ok(Number.isFinite(matrix[1][1].perShareHkd), "有效矩阵单元格每股价值为有限数");
const overridden = runDCF({
  ...baseInput,
  assumptions: { ...baseInput.assumptions, waccBasePct: 10, terminalGrowthPct: 5 },
});
closeTo(matrix[1][1].perShareHkd, overridden.perShareHkd, "矩阵单元格与单独 DCF 一致");

// 4. 六类排雷指标的绿/黄/红边界。
const boundaryCases = [
  ["ifrs16_cash_quality", 1, 0.999, 0.7, 0.699],
  ["inventory_divergence_and_provision", 10, 10.001, 25, 25.001],
  ["ip_concentration_risk", 20, 20.001, 35, 35.001],
  ["non_ifrs_sbc_gap", 10, 10.001, 25, 25.001],
  ["ar_channel_stuffing_check", 30, 30.001, 45, 45.001],
  ["lease_leverage_rigidity", 1, 1.001, 2, 2.001],
];

for (const [type, greenEdge, yellowStart, yellowEdge, redStart] of boundaryCases) {
  const result = evaluateForensics([
    { type, latestValue: greenEdge },
    { type, latestValue: yellowStart },
    { type, latestValue: yellowEdge },
    { type, latestValue: redStart },
  ]);
  equal(result[0].status, "green", `${type} green 边界`);
  equal(result[1].status, "yellow", `${type} yellow 下界`);
  equal(result[2].status, "yellow", `${type} yellow 上界`);
  equal(result[3].status, "red", `${type} red 边界`);
}

const originalChecks = [
  { id: "ar_channel_stuffing_check", latestValue: 46, status: "green", note: "保留原字段" },
  { id: "ifrs16_cash_quality" },
  { id: "ip_concentration_risk", latestValue: 15, thresholds: { greenMax: 10, yellowMax: 20 } },
];
const originalSnapshot = JSON.parse(JSON.stringify(originalChecks));
const evaluated = evaluateForensics(originalChecks);
equal(evaluated[0].status, "red", "重新计算而非相信旧 status");
equal(evaluated[0].note, "保留原字段", "保留业务字段");
equal(evaluated[1].status, "unknown", "缺失 latestValue 必须为 unknown");
equal(evaluated[2].status, "yellow", "支持 check.thresholds 自定义阈值");
deepEqual(originalChecks, originalSnapshot, "不得修改原 checks");
assertions += 1;
assert.notEqual(evaluated, originalChecks, "必须返回新数组");

// 5. 兑现度：ratio 封顶/封底、missed 固定 0、缺失 ratio 按状态回退。
const promises = [
  { id: "m1", status: "missed", ratio: 1.4 },
  { id: "p1", status: "partial", ratio: 0.25 },
  { id: "m2", status: "met", ratio: 1.4 },
  { id: "e1", status: "exceeded", ratio: -0.2 },
  { id: "p2", status: "partial" },
  { id: "m3", status: "met" },
  { id: "e2", status: "exceeded" },
];
const promisesSnapshot = JSON.parse(JSON.stringify(promises));
const credibility = calculateCredibility(promises);
const expectedScores = [0, 25, 100, 0, 50, 100, 100];
deepEqual(credibility.scoredPromises.map((promise) => promise.score), expectedScores, "逐条兑现度得分");
closeTo(credibility.overallScorePct, 375 / 7, "总分是逐条算术平均");
equal(credibility.count, 7, "承诺总数");
deepEqual(credibility.statusCounts, { missed: 1, partial: 2, met: 2, exceeded: 2 }, "状态计数");
equal(credibility.scoredPromises[0].scoreMethod, "status_missed_fixed_zero", "missed 方法说明");
equal(credibility.scoredPromises[4].scoreMethod, "status_default_partial_50", "partial 缺失比率方法");
equal(credibility.scoredPromises[5].scoreMethod, "status_default_met_100", "met 缺失比率方法");
equal(credibility.scoredPromises[6].scoreMethod, "status_default_exceeded_100", "exceeded 缺失比率方法");
assertions += 1;
assert.match(credibility.method, /clamp|缺失 ratio/, "返回整体 method 说明");
deepEqual(promises, promisesSnapshot, "不得修改原 promises");
deepEqual(calculateCredibility([]), {
  overallScorePct: 0,
  count: 0,
  statusCounts: { missed: 0, partial: 0, met: 0, exceeded: 0 },
  scoredPromises: [],
  method: credibility.method,
}, "空数组应可计算且总分为 0");

const _unused = {

  Equal: equal,
};
void Equal;

// 6. 跨行业自定义 JSON 排雷指标（如 Apple US GAAP / 银行业 NIM & 拨备覆盖率）。
const customSectorChecks = evaluateForensics([
  { id: "fcf_cash_quality", direction: "higher", latestValue: 0.88, thresholds: { green: 0.95, yellow: 0.8 } },
  { id: "bank_npl_ratio", direction: "lower", latestValue: 1.25, thresholds: { green: 1.5, yellow: 2.2 } },
  { id: "bank_provision_coverage", direction: "higher", latestValue: 145, thresholds: { green: 200, yellow: 150 } },
]);
equal(customSectorChecks[0].status, "yellow", "自定义 higher 指标黄灯判定");
equal(customSectorChecks[1].status, "green", "银行业不良率 lower 指标绿灯判定");
equal(customSectorChecks[2].status, "red", "银行业拨备覆盖率 higher 指标红灯判定");

// 7. 管理层承诺：ongoing / pending 不计入分母，delayed 计 0 分。
const appleStylePromises = calculateCredibility([
  { id: "q1", status: "met" },
  { id: "q2", status: "exceeded" },
  { id: "siri", status: "delayed" },
  { id: "carbon2030", status: "ongoing" },
]);
closeTo(appleStylePromises.overallScorePct, 200 / 3, "ongoing 不纳入评分分母，delayed 计 0 分");
equal(appleStylePromises.scoredPromises[3].score, null, "ongoing 单项 score 为 null");

// 8. 银行业 Residual Income（超额收益）模型：稳态下严格收敛至 Gordon P/B = (ROE - g) / (Ke - g)。
const bankSteadyInput = {
  baseBookValue: 1000,
  baseRoePct: 15,
  assumptions: {
    valuationModel: "residual_income",
    projectionYears: 5,
    baseBookValue: 1000,
    baseRoePct: 15,
    roeTargetPct: 15,
    costOfEquityPct: 10,
    payoutRatioPct: 80, // g = ROE * (1 - 0.8) = 3%
    terminalGrowthPct: 3,
  },
  dilutedSharesMillion: 100,
  fxRateRmbToHkd: 1.0,
};
const bankRi = runDCF(bankSteadyInput);
equal(bankRi.modelType, "residual_income", "runDCF 自动路由至银行 Residual Income 引擎");
closeTo(bankRi.impliedPb, (15 - 3) / (10 - 3), "5 年显性期 + 终值严格等于 Gordon P/B = (15-3)/(10-3)", 1e-6);
closeTo(bankRi.equityValue, 1000 * ((15 - 3) / (10 - 3)), "银行股权内在价值收敛核验", 1e-3);

console.log(`✅ Engine tests passed: ${assertions} assertions (DCF, Residual Income, forensics, credibility).`);
