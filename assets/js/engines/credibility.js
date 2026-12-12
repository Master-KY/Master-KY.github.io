/**
 * 管理层承诺兑现度评分。ratio 为“实际值 / 目标值”的小数（例如 0.8 = 80%）。
 * Promise credibility scoring. ratio is actual/target as a decimal (0.8 = 80%).
 */

const SCORE_METHOD =
  "有 ratio 时：score=clamp(ratio×100,0,100)，但 missed 固定为 0；缺失 ratio 时：partial=50，met/exceeded=100，其他状态=0。overallScorePct 为逐条分数的算术平均。/ " +
  "When ratio is present: score=clamp(ratio×100,0,100), except missed is always 0. When ratio is missing: partial=50, met/exceeded=100, and other statuses=0. overallScorePct is the arithmetic mean.";

function clampScore(value) {
  return Math.min(100, Math.max(0, value));
}

export function calculateCredibility(promises) {
  if (!Array.isArray(promises)) {
    throw new Error("promises 必须是数组。/ promises must be an array.");
  }

  const statusCounts = { missed: 0, partial: 0, met: 0, exceeded: 0 };

  const scoredPromises = promises.map((promise, index) => {
    if (!promise || typeof promise !== "object" || Array.isArray(promise)) {
      throw new Error(`第 ${index + 1} 条 promise 必须是对象。/ Promise ${index + 1} must be an object.`);
    }

    const status = typeof promise.status === "string" ? promise.status.toLowerCase() : "unknown";
    statusCounts[status] = (statusCounts[status] || 0) + 1;

    const hasRatio = typeof promise.ratio === "number" && Number.isFinite(promise.ratio);
    let score;
    let scoreMethod;

    if (status === "missed") {
      score = 0;
      scoreMethod = "status_missed_fixed_zero";
    } else if (hasRatio) {
      score = clampScore(promise.ratio * 100);
      scoreMethod = "ratio_capped_0_100";
    } else if (status === "partial") {
      score = 50;
      scoreMethod = "status_default_partial_50";
    } else if (status === "met" || status === "exceeded") {
      score = 100;
      scoreMethod = `status_default_${status}_100`;
    } else {
      score = 0;
      scoreMethod = "status_default_unknown_zero";
    }

    return { ...promise, status, score, scorePct: score, scoreMethod };
  });

  const total = scoredPromises.reduce((sum, promise) => sum + promise.score, 0);
  const overallScorePct = scoredPromises.length === 0 ? 0 : total / scoredPromises.length;

  return {
    overallScorePct,
    count: scoredPromises.length,
    statusCounts,
    scoredPromises,
    method: SCORE_METHOD,
  };
}
