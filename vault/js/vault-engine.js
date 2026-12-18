import { toTraditionalHK } from "../../assets/js/ui/zh-hk-converter.js";

const isFiniteNumber = (value) => typeof value === "number" && Number.isFinite(value);

function numericValue(value) {
  if (value === null || value === undefined || value === "") return null;
  const number = typeof value === "number" ? value : Number(value);
  return Number.isFinite(number) ? number : null;
}

function searchableText(row) {
  return [row.ticker, row.name_zh, row.name_en, row.subsector_zh, row.subsector_en]
    .filter((value) => typeof value === "string")
    .flatMap((value) => [value, toTraditionalHK(value)])
    .join(" ")
    .toLocaleLowerCase();
}

export function filterRows(rows, options = {}) {
  const source = Array.isArray(rows) ? rows : [];
  const queryText = String(options.query || "").trim().toLocaleLowerCase();
  const queries = [...new Set([queryText, toTraditionalHK(queryText).toLocaleLowerCase()])].filter(Boolean);
  const market = String(options.market || "ALL").toUpperCase();
  const sector = String(options.sector || "ALL");
  const compounderOnly = Boolean(options.compounderOnly);

  return source.filter((row) => {
    if (market !== "ALL" && String(row.market || "").toUpperCase() !== market) return false;
    if (sector !== "ALL" && row.sector_code !== sector) return false;
    if (compounderOnly && Number(row.is_buffett_compounder) !== 1) return false;
    return !queries.length || queries.some((query) => searchableText(row).includes(query));
  });
}

export function sortRows(rows, key, direction = "desc") {
  const source = Array.isArray(rows) ? [...rows] : [];
  const sign = direction === "asc" ? 1 : -1;
  return source
    .map((row, index) => ({ row, index }))
    .sort((a, b) => {
      const left = a.row[key];
      const right = b.row[key];
      const leftNumber = numericValue(left);
      const rightNumber = numericValue(right);
      if (leftNumber === null && rightNumber === null) {
        const leftText = String(left ?? "");
        const rightText = String(right ?? "");
        return leftText.localeCompare(rightText) * sign || a.index - b.index;
      }
      if (leftNumber === null) return 1;
      if (rightNumber === null) return -1;
      return (leftNumber - rightNumber) * sign || a.index - b.index;
    })
    .map(({ row }) => row);
}

export function paginateRows(rows, options = {}) {
  const source = Array.isArray(rows) ? rows : [];
  const total = source.length;
  const showAll = options.pageSize === "all" || options.pageSize === "ALL" || Number(options.pageSize) <= 0;
  const pageSize = showAll ? Math.max(total, 1) : Math.max(1, Math.trunc(Number(options.pageSize) || 25));
  const totalPages = Math.max(1, Math.ceil(total / pageSize));
  const requestedPage = Math.trunc(Number(options.page) || 1);
  const page = Math.min(totalPages, Math.max(1, requestedPage));
  const startIndex = showAll ? 0 : (page - 1) * pageSize;
  const endIndex = showAll ? total : Math.min(startIndex + pageSize, total);
  return {
    items: source.slice(startIndex, endIndex),
    page,
    pageSize: showAll ? "all" : pageSize,
    total,
    totalPages,
    start: total ? startIndex + 1 : 0,
    end: endIndex,
  };
}

export function countRowsBy(rows, key) {
  const counts = { ALL: Array.isArray(rows) ? rows.length : 0 };
  if (!Array.isArray(rows)) return counts;
  for (const row of rows) {
    const value = String(row[key] ?? "UNKNOWN");
    counts[value] = (counts[value] || 0) + 1;
  }
  return counts;
}

function requireFinite(name, value) {
  if (!isFiniteNumber(value)) throw new TypeError(`${name} must be a finite number`);
}

export function simulateCompounder(inputs = {}) {
  const years = inputs.years;
  const growthPct = inputs.growthPct;
  const buybackShrinkPct = inputs.buybackShrinkPct;
  const dividendYieldPct = inputs.dividendYieldPct;
  const entryPe = inputs.entryPe;
  const exitPe = inputs.exitPe;

  for (const [name, value] of Object.entries({ years, growthPct, buybackShrinkPct, dividendYieldPct, entryPe, exitPe })) {
    requireFinite(name, value);
  }
  if (!Number.isInteger(years) || years < 1) throw new RangeError("years must be a positive integer");
  if (growthPct <= -100) throw new RangeError("growthPct must be greater than -100");
  if (buybackShrinkPct <= -100 || buybackShrinkPct / 100 >= 0.5) throw new RangeError("Normalized buyback shrink must be greater than -1 and less than 0.5");
  if (dividendYieldPct < 0) throw new RangeError("dividendYieldPct cannot be negative");
  if (entryPe <= 0 || exitPe <= 0) throw new RangeError("P/E multiples must be positive");

  const growth = growthPct / 100;
  const shrink = buybackShrinkPct / 100;
  const dividendYield = dividendYieldPct / 100;
  const shareRatio = (1 - shrink) ** years;
  const profitRatio = (1 + growth) ** years;
  const epsRatio = profitRatio / shareRatio;
  const priceRatio = epsRatio * (exitPe / entryPe);
  let cumDivRatio = 0;
  for (let year = 1; year <= years; year += 1) {
    cumDivRatio += dividendYield * (1 + growth) ** (year - 1);
  }
  const totalValueMultiple = priceRatio + cumDivRatio;
  const totalReturnCagrPct = (totalValueMultiple ** (1 / years) - 1) * 100;

  return {
    years,
    shareRatio,
    profitRatio,
    epsRatio,
    priceRatio,
    cumDivRatio,
    totalValueMultiple,
    totalReturnCagrPct,
    contributions: {
      businessGrowth: profitRatio - 1,
      buybackShrink: epsRatio - profitRatio,
      dividends: cumDivRatio,
      valuationChange: priceRatio - epsRatio,
    },
  };
}
