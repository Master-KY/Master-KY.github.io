/**
 * 跨行业通用会计排雷灯色引擎。仅根据 latestValue、direction 与阈值计算，不修改输入对象。
 * Cross-industry forensic traffic-light engine. Supports both legacy built-in check IDs
 * and 100% JSON-driven checks (direction + thresholds) for any sector (Retail, Tech, Banking, SaaS).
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

function resolveDirection(check, fallbackRule) {
  if (check.direction === "higher" || check.direction === "lower") {
    return check.direction;
  }
  return fallbackRule ? fallbackRule.direction : null;
}

function resolveThresholds(check, direction, fallbackRule) {
  const supplied = check.thresholds && typeof check.thresholds === "object" ? check.thresholds : {};
  const defaultGreen = fallbackRule ? fallbackRule.green : undefined;
  const defaultYellow = fallbackRule ? fallbackRule.yellow : undefined;

  if (direction === "higher") {
    const greenMin = numericThreshold(supplied.greenMin ?? supplied.green, defaultGreen);
    const yellowMin = numericThreshold(supplied.yellowMin ?? supplied.yellow, defaultYellow);
    if (!Number.isFinite(greenMin) || !Number.isFinite(yellowMin)) return null;
    return { greenMin, yellowMin };
  }

  const greenMax = numericThreshold(supplied.greenMax ?? supplied.green, defaultGreen);
  const yellowMax = numericThreshold(supplied.yellowMax ?? supplied.yellow, defaultYellow);
  if (!Number.isFinite(greenMax) || !Number.isFinite(yellowMax)) return null;
  return { greenMax, yellowMax };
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
 * @param {Array<object>} checks 每项包含 type/id、latestValue，以及可选 direction + thresholds。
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
    const fallbackRule = RULES[type];
    const direction = resolveDirection(check, fallbackRule);

    if (!direction) {
      return {
        ...check,
        status: "unknown",
        statusReason: "Unsupported check type / 不支持的检查类型（未提供 direction 与阈值）",
      };
    }

    if (typeof check.latestValue !== "number" || !Number.isFinite(check.latestValue)) {
      return {
        ...check,
        status: "unknown",
        statusReason: "Missing or invalid latestValue / 缺失或无效的 latestValue",
      };
    }

    const thresholds = resolveThresholds(check, direction, fallbackRule);
    if (!thresholds) {
      return {
        ...check,
        status: "unknown",
        statusReason: "Missing or invalid thresholds / 缺失或无效的阈值配置",
      };
    }

    return {
      ...check,
      direction,
      status: calculateStatus(check.latestValue, direction, thresholds),
      statusReason: "Calculated from latestValue and thresholds / 根据 latestValue 与阈值计算",
      appliedThresholds: thresholds,
    };
  });
}
