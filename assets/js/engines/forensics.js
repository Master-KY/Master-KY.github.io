/**
 * 会计排雷灯色引擎。仅根据 latestValue 与阈值计算，不修改输入对象。
 * Forensic traffic-light engine. Inputs are never mutated.
 */

const RULES = {
  // 越高越好：>=1 green，0.7（含）至 1（不含）yellow，<0.7 red。
  ifrs16_cash_quality: { direction: "higher", green: 1, yellow: 0.7 },
  // latestValue 应为“存货增速－营收增速”，单位为百分点（pp）。拨备异常由 UI 另列，不改灯色。
  inventory_divergence_and_provision: { direction: "lower", green: 10, yellow: 25 },
  // 单一爆款 IP 收入占比：<=20% green，>20% 至 35% yellow（关注头部热度周期），>35% red。
  ip_concentration_risk: { direction: "lower", green: 20, yellow: 35 },
  non_ifrs_sbc_gap: { direction: "lower", green: 10, yellow: 25 },
  ar_channel_stuffing_check: { direction: "lower", green: 30, yellow: 45 },
  lease_leverage_rigidity: { direction: "lower", green: 1, yellow: 2 },
};

function numericThreshold(candidate, fallback) {
  return typeof candidate === "number" && Number.isFinite(candidate) ? candidate : fallback;
}

function resolveThresholds(check, rule) {
  const supplied = check.thresholds && typeof check.thresholds === "object" ? check.thresholds : {};
  if (rule.direction === "higher") {
    return {
      greenMin: numericThreshold(supplied.greenMin ?? supplied.green, rule.green),
      yellowMin: numericThreshold(supplied.yellowMin ?? supplied.yellow, rule.yellow),
    };
  }
  return {
    greenMax: numericThreshold(supplied.greenMax ?? supplied.green, rule.green),
    yellowMax: numericThreshold(supplied.yellowMax ?? supplied.yellow, rule.yellow),
  };
}

function calculateStatus(value, direction, thresholds) {
  if (direction === "higher") {
    if (value >= thresholds.greenMin) return "green";
    if (value >= thresholds.yellowMin) return "yellow";
    return "red";
  }
  if (value <= thresholds.greenMax) return "green";
  if (value <= thresholds.yellowMax) return "yellow";
  return "red";
}

/**
 * @param {Array<object>} checks 每项至少包含 type/id 与 latestValue。
 * @returns {Array<object>} 带计算后 status 的新数组；缺失值或不支持类型为 unknown。
 */
export function evaluateForensics(checks) {
  if (!Array.isArray(checks)) {
    throw new Error("checks 必须是数组。/ checks must be an array.");
  }

  return checks.map((check, index) => {
    if (!check || typeof check !== "object" || Array.isArray(check)) {
      throw new Error(`第 ${index + 1} 项 check 必须是对象。/ Check ${index + 1} must be an object.`);
    }

    const type = check.type ?? check.id;
    const rule = RULES[type];
    if (!rule) {
      return {
        ...check,
        status: "unknown",
        statusReason: "Unsupported check type / 不支持的检查类型",
      };
    }

    if (typeof check.latestValue !== "number" || !Number.isFinite(check.latestValue)) {
      return {
        ...check,
        status: "unknown",
        statusReason: "Missing or invalid latestValue / 缺失或无效的 latestValue",
      };
    }

    const thresholds = resolveThresholds(check, rule);
    return {
      ...check,
      status: calculateStatus(check.latestValue, rule.direction, thresholds),
      statusReason: "Calculated from latestValue and thresholds / 根据 latestValue 与阈值计算",
      appliedThresholds: thresholds,
    };
  });
}
