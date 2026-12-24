const escape = (value) => String(value).replace(/[&<>"']/g, (char) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[char]));

export function lineChart({ labels, values, title = "Financial trend", formatter = (v) => String(v), color = null }) {
  const width = 720, height = 300;
  const margin = { top: 34, right: 24, bottom: 46, left: 60 };
  const innerW = width - margin.left - margin.right;
  const innerH = height - margin.top - margin.bottom;
  const valid = values.filter((v) => typeof v === "number" && Number.isFinite(v));
  if (!valid.length) return `<p class="empty-state">—</p>`;
  let min = Math.min(0, ...valid), max = Math.max(...valid);
  if (min === max) { min -= 1; max += 1; }
  const padding = (max - min) * .12;
  max += padding;
  if (min > 0) min = Math.max(0, min - padding); else min -= padding;
  const x = (index) => margin.left + (labels.length === 1 ? innerW / 2 : index * innerW / (labels.length - 1));
  const y = (value) => margin.top + (max - value) * innerH / (max - min);
  const baselineY = Math.max(margin.top, Math.min(margin.top + innerH, y(0)));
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
  const area = firstSegment.length > 1 ? `${paths[0]} L${firstSegment.at(-1).x.toFixed(1)},${baselineY.toFixed(1)} L${firstSegment[0].x.toFixed(1)},${baselineY.toFixed(1)} Z` : "";
  const ticks = Array.from({ length: 4 }, (_, index) => min + (max - min) * index / 3);
  const safeColor = typeof color === "string" && /^#[0-9a-fA-F]{3,8}$/.test(color.trim()) ? color.trim() : null;
  return `<svg viewBox="0 0 ${width} ${height}" role="img" aria-label="${escape(title)}">
    <title>${escape(title)}</title>
    ${ticks.map((tick) => `<line class="chart-grid" x1="${margin.left}" x2="${width - margin.right}" y1="${y(tick)}" y2="${y(tick)}"></line><text class="chart-axis-text" x="${margin.left - 10}" y="${y(tick) + 4}" text-anchor="end">${escape(formatter(tick))}</text>`).join("")}
    ${area ? `<path class="chart-area" d="${area}"${safeColor ? ` style="fill:${safeColor}"` : ""}></path>` : ""}
    ${paths.map((path) => `<path class="chart-line" d="${path}"${safeColor ? ` style="stroke:${safeColor}"` : ""}></path>`).join("")}
    ${points.filter(Boolean).map((point) => `<circle class="chart-dot" cx="${point.x}" cy="${point.y}" r="4"${safeColor ? ` style="stroke:${safeColor}"` : ""}></circle><text class="chart-value" x="${point.x}" y="${point.y - 12}" text-anchor="middle">${escape(formatter(point.value))}</text>`).join("")}
    ${labels.map((label, index) => `<text class="chart-axis-text" x="${x(index)}" y="${height - 16}" text-anchor="middle">${escape(label)}</text>`).join("")}
  </svg>`;
}

export function projectionChart(projections, formatter, title = "5-Year cash flow / excess return forecast") {
  return lineChart({
    labels: projections.map((item) => `FY+${item.year}`),
    values: projections.map((item) => Number.isFinite(item.residualIncome) ? item.residualIncome : item.fcff),
    title,
    formatter
  });
}
