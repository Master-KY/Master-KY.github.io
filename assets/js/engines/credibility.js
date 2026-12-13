/**
 * 管理层承诺兑现度评分。ratio 为“实际值 / 目标值”的小数（例如 0.8 = 80%）。
 * Promise credibility scoring. ratio is actual/target as a decimal (0.8 = 80%).
 *
 * 未到期/长期进行中项目（ongoing / pending）不计入分母，避免将多年期战略目标误判为违约 0 分。
 * Ongoing / pending commitments are excluded from the overallScorePct denominator.
 */

const SCORE_METHOD =
  "有 ratio 时：score=clamp(ratio×100,0,100)，但 missed/delayed 固定为 0；缺失 ratio 时：partial=50，met/exceeded=100，ongoing/pending 不纳入分母，其他状态=0。overallScorePct 为已到期可评分项目的算术平均。/ " +
  "When ratio is present: score=clamp(ratio×100,0,100), except missed/delayed is always 0. When ratio is missing: partial=50, met/exceeded=100, ongoing/pending are excluded from the denominator, and other statuses=0. overallScorePct is the arithmetic mean of due commitments.";

const EXCLUDED_STATUSES = new Set(["ongoing", "pending"]);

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

    if (EXCLUDED_STATUSES.has(status)) {
      return {
        ...promise,
        status,
        score: null,
        scorePct: null,
        scoreMethod: `status_${status}_excluded_not_due`,
      };
    }

    const hasRatio = typeof promise.ratio === "number" && Number.isFinite(promise.ratio);
    let score;
    let scoreMethod;

    if (status === "missed") {
      score = 0;
      scoreMethod = "status_missed_fixed_zero";
    } else if (status === "delayed") {
      score = 0;
      scoreMethod = "status_delayed_fixed_zero";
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

  const duePromises = scoredPromises.filter(
    (promise) => typeof promise.score === "number" && Number.isFinite(promise.score),
  );
  const total = duePromises.reduce((sum, promise) => sum + promise.score, 0);
  const overallScorePct = duePromises.length === 0 ? 0 : total / duePromises.length;

  return {
    overallScorePct,
    count: scoredPromises.length,
    statusCounts,
    scoredPromises,
    method: SCORE_METHOD,
  };
}
