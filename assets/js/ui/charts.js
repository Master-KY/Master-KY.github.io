const escape = (value) => String(value).replace(/[&<>"']/g, (char) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[char]));

function niceStep(rawStep) {
  if (!Number.isFinite(rawStep) || rawStep <= 0) return 1;
  const exp = Math.floor(Math.log10(rawStep));
  const pow = 10 ** exp;
  const frac = rawStep / pow;
  let niceFrac;
  if (frac <= 1) niceFrac = 1;
  else if (frac <= 2) niceFrac = 2;
  else if (frac <= 2.5) niceFrac = 2.5;
  else if (frac <= 5) niceFrac = 5;
  else niceFrac = 10;
  return niceFrac * pow;
}

function buildAxisScale(validValues) {
  const dataMin = Math.min(...validValues);
  const dataMax = Math.max(...validValues);
  const allNonNegative = dataMin >= 0;

  let rangeMin = allNonNegative ? 0 : dataMin;
  let rangeMax = Math.max(allNonNegative ? 0 : dataMax, dataMax);
  if (rangeMin === rangeMax) {
    if (rangeMax === 0) {
      rangeMax = 10;
    } else if (rangeMax > 0) {
      rangeMin = 0;
      rangeMax *= 1.2;
    } else {
      rangeMin *= 1.2;
      rangeMax = 0;
    }
  }

  // Headroom so top data-value labels stay inside the chart frame
  const span = rangeMax - rangeMin;
  const paddedMax = rangeMax + span * 0.14;
  const paddedMin = allNonNegative ? 0 : rangeMin - span * 0.12;

  const step = niceStep((paddedMax - paddedMin) / 4);
  const min = allNonNegative ? 0 : Math.floor(paddedMin / step) * step;
  let max = Math.ceil(paddedMax / step) * step;
  if (max <= min) max = min + step * 4;

  const ticks = [];
  const count = Math.round((max - min) / step);
  const safeCount = Math.max(2, Math.min(8, count));
  const actualStep = (max - min) / safeCount;
  for (let i = 0; i <= safeCount; i += 1) {
    const val = min + actualStep * i;
    ticks.push(Math.abs(val) < 1e-9 ? 0 : Number(val.toPrecision(10)));
  }
  return { min, max, ticks };
}

export function lineChart({ labels, values, title = "Financial trend", formatter = (v) => String(v), color = null, unit = "" }) {
  const width = 720, height = 304;
  const margin = { top: 42, right: 26, bottom: 44, left: 74 };
  const innerW = width - margin.left - margin.right;
  const innerH = height - margin.top - margin.bottom;
  const valid = values.filter((v) => typeof v === "number" && Number.isFinite(v));
  if (!valid.length) return `<p class="empty-state">—</p>`;

  const { min, max, ticks } = buildAxisScale(valid);
  const padXLeft = labels.length > 1 ? 34 : 0;
  const padXRight = labels.length > 1 ? 24 : 0;
  const plotW = Math.max(1, innerW - padXLeft - padXRight);
  const x = (index) => margin.left + padXLeft + (labels.length === 1 ? innerW / 2 : index * plotW / (labels.length - 1));
  const y = (value) => margin.top + (max - value) * innerH / (max - min);
  const zeroClamped = Math.max(min, Math.min(max, 0));
  const baselineY = y(zeroClamped);
  const nonZeroHasDecimal = ticks.some((tick) => Math.abs(tick) >= 1e-9 && /\.\d/.test(formatter(tick)));
  const formatAxisTick = (tick) => {
    const out = formatter(tick);
    if (Math.abs(tick) < 1e-9 && !nonZeroHasDecimal) {
      return out.replace(/\.0+(?=%?$)/, "");
    }
    return out;
  };

  const points = values.map((value, index) => Number.isFinite(value) ? { x: x(index), y: y(value), value, index } : null);
  const segments = [];
  let segment = [];
  points.forEach((point) => {
    if (point) segment.push(point);
    else if (segment.length) { segments.push(segment); segment = []; }
  });
  if (segment.length) segments.push(segment);

  const paths = segments.map((items) => items.map((point, index) => `${index ? "L" : "M"}${point.x.toFixed(1)},${point.y.toFixed(1)}`).join(" "));
  const firstSegment = segments[0] || [];
  const area = firstSegment.length > 1
    ? `${paths[0]} L${firstSegment.at(-1).x.toFixed(1)},${baselineY.toFixed(1)} L${firstSegment[0].x.toFixed(1)},${baselineY.toFixed(1)} Z`
    : "";
  const safeColor = typeof color === "string" && /^#[0-9a-fA-F]{3,8}$/.test(color.trim()) ? color.trim() : null;
  const unitText = typeof unit === "string" ? unit.trim() : "";

  return `<svg viewBox="0 0 ${width} ${height}" role="img" aria-label="${escape(title)}">
    <title>${escape(title)}</title>
    ${unitText ? `<text class="chart-unit-text" x="${margin.left}" y="18" text-anchor="start">${escape(unitText)}</text>` : ""}
    ${ticks.map((tick) => {
      const ty = y(tick);
      const isZero = Math.abs(tick) < 1e-9;
      return `<line class="${isZero ? "chart-grid chart-grid--zero" : "chart-grid"}" x1="${margin.left}" x2="${width - margin.right}" y1="${ty.toFixed(1)}" y2="${ty.toFixed(1)}"></line><text class="chart-axis-text" x="${margin.left - 10}" y="${(ty + 4).toFixed(1)}" text-anchor="end">${escape(formatAxisTick(tick))}</text>`;
    }).join("")}
    ${area ? `<path class="chart-area" d="${area}"${safeColor ? ` style="fill:${safeColor}"` : ""}></path>` : ""}
    ${paths.map((path) => `<path class="chart-line" d="${path}"${safeColor ? ` style="stroke:${safeColor}"` : ""}></path>`).join("")}
    ${points.filter(Boolean).map((point) => `<circle class="chart-dot" cx="${point.x.toFixed(1)}" cy="${point.y.toFixed(1)}" r="4"${safeColor ? ` style="stroke:${safeColor}"` : ""}></circle><text class="chart-value" x="${point.x.toFixed(1)}" y="${(point.y - 11).toFixed(1)}" text-anchor="middle">${escape(formatter(point.value))}</text>`).join("")}
    ${labels.map((label, index) => `<text class="chart-axis-text" x="${x(index).toFixed(1)}" y="${height - 14}" text-anchor="middle">${escape(label)}</text>`).join("")}
  </svg>`;
}

export function projectionChart(projections, formatter, title = "5-Year cash flow / excess return forecast", unit = "") {
  return lineChart({
    labels: projections.map((item) => `FY+${item.year}`),
    values: projections.map((item) => Number.isFinite(item.residualIncome) ? item.residualIncome : item.fcff),
    title,
    formatter,
    unit
  });
}
