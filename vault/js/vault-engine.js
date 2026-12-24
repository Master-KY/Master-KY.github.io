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

export function decodeIndexCompanies(dataset) {
  if (!dataset || typeof dataset !== "object") return [];
  const rawRows = Array.isArray(dataset.companies) ? dataset.companies : [];
  const fields = dataset.encoding === "columnar" && Array.isArray(dataset.fields) ? dataset.fields : null;
  const fxRates = dataset.fxRatesToUsd && typeof dataset.fxRatesToUsd === "object" ? dataset.fxRatesToUsd : {};

  return rawRows.map((entry) => {
    const raw = fields && Array.isArray(entry)
      ? Object.fromEntries(fields.map((field, index) => [field, entry[index]]))
      : (entry && typeof entry === "object" ? entry : {});
    const repCurr = raw.repCurr || raw.reporting_currency || "USD";
    const fx = numericValue(fxRates[repCurr]);
    const capRetUsd = numericValue(raw.capRetUsdMn ?? raw.cum_capital_return_usd_mn);
    const capRetNative = numericValue(raw.capRetNativeMn ?? raw.cum_capital_return_native_mn)
      ?? (capRetUsd !== null && fx !== null ? Math.round(capRetUsd * fx * 10) / 10 : null);
    const track = String(raw.track || "GENERAL").toUpperCase();
    const subRegime = String(raw.subRegime || raw.sub_regime || raw.accounting_regime || "NON_FIN").toUpperCase();
    const accountingRegime = subRegime === "BANK" || subRegime === "INSURER"
      ? subRegime
      : (track === "FINANCIAL" ? "BANK" : "NON_FIN");
    const indices = Array.isArray(raw.indices) ? raw.indices.map((item) => String(item).toUpperCase()) : [];

    return {
      ticker: String(raw.ticker || ""),
      name_zh: raw.nameZh ?? raw.name_zh ?? "",
      name_en: raw.nameEn ?? raw.name_en ?? "",
      market: String(raw.market || "").toUpperCase(),
      indices,
      index_status: String(raw.indexStatus || raw.index_status || "ACTIVE").toUpperCase(),
      sector_code: raw.sector ?? raw.sector_code ?? "",
      subsector_zh: raw.subsectorZh ?? raw.subsector_zh ?? "",
      subsector_en: raw.subsectorEn ?? raw.subsector_en ?? "",
      track,
      sub_regime: subRegime,
      accounting_regime: accountingRegime,
      trust_tier: String(raw.tier || raw.trust_tier || "TIER2").toUpperCase(),
      accounting_std: raw.std ?? raw.accounting_std ?? "",
      reporting_currency: repCurr,
      trading_currency: raw.trdCurr ?? raw.trading_currency ?? repCurr,
      has_deep_dive: Number(raw.hasDeepDive ?? raw.has_deep_dive ?? 0) === 1 ? 1 : 0,
      deep_dive_url: raw.deepDiveUrl ?? raw.deep_dive_url ?? null,
      detail_path: raw.detailPath ?? raw.detail_path ?? null,
      data_source: raw.source ?? raw.data_source ?? "",
      quality_grade: raw.grade ?? raw.quality_grade ?? "",
      latest_fiscal_year: numericValue(raw.fy ?? raw.latest_fiscal_year),
      base_fiscal_year: numericValue(raw.fy ?? raw.base_fiscal_year ?? raw.latest_fiscal_year),
      years_count: numericValue(raw.years ?? raw.years_count),
      revenue_usd_mn: numericValue(raw.revUsdMn ?? raw.revenue_usd_mn),
      revenue_native_mn: numericValue(raw.revNativeMn ?? raw.revenue_native_mn),
      net_income_usd_mn: numericValue(raw.niUsdMn ?? raw.net_income_usd_mn),
      net_income_native_mn: numericValue(raw.niNativeMn ?? raw.net_income_native_mn),
      gross_margin_pct: numericValue(raw.gm ?? raw.gross_margin_pct),
      operating_margin_pct: numericValue(raw.om ?? raw.operating_margin_pct),
      net_margin_pct: numericValue(raw.nm ?? raw.net_margin_pct),
      core_return_pct: numericValue(raw.cr ?? raw.core_return_pct),
      roic_pct: numericValue(raw.roicPct ?? raw.roic_pct),
      ocf_to_ni_ratio: numericValue(raw.ocfNi ?? raw.ocf_to_ni_ratio),
      cash_quality_tier: raw.cq ?? raw.cash_quality_tier ?? null,
      global_profit_rank: numericValue(raw.gProfitRank ?? raw.global_profit_rank),
      sector_profit_rank: numericValue(raw.sProfitRank ?? raw.sector_profit_rank),
      health_score_latest: numericValue(raw.hs ?? raw.health_score_latest),
      health_delta_multiyear: numericValue(raw.hsDelta ?? raw.health_delta_multiyear),
      health_trend_flag: raw.ht ?? raw.health_trend_flag ?? "STABLE",
      net_cash_usd_mn: numericValue(raw.ncUsdMn ?? raw.net_cash_usd_mn),
      net_cash_native_mn: numericValue(raw.ncNativeMn ?? raw.net_cash_native_mn),
      avg_core_return_pct: numericValue(raw.avgCr ?? raw.avg_core_return_pct),
      share_count_change_pct: numericValue(raw.scPct ?? raw.share_count_change_pct),
      cum_capital_return_usd_mn: capRetUsd,
      cum_capital_return_native_mn: capRetNative,
      capital_return_to_ni_pct: numericValue(raw.capRetNiPct ?? raw.capital_return_to_ni_pct),
      is_buffett_compounder: Number(raw.cmp ?? raw.is_buffett_compounder ?? 0) === 1 ? 1 : 0,
      global_health_rank: numericValue(raw.gHealthRank ?? raw.global_health_rank),
      sector_health_rank: numericValue(raw.sHealthRank ?? raw.sector_health_rank),
      base_compounding_profit_usd_mn: numericValue(raw.seedProfitUsdMn ?? raw.base_compounding_profit_usd_mn),
      base_shares_mn: numericValue(raw.sharesMn ?? raw.base_shares_mn),
      hist_revenue_cagr_pct: numericValue(raw.revCagrPct ?? raw.hist_revenue_cagr_pct),
      hist_annual_buyback_shrink_pct: numericValue(raw.buybackShrinkPct ?? raw.hist_annual_buyback_shrink_pct),
      share_price: numericValue(raw.price ?? raw.share_price),
      market_cap_usd_mn: numericValue(raw.mcapUsdMn ?? raw.market_cap_usd_mn),
      reference_multiple_pe: numericValue(raw.pe ?? raw.reference_multiple_pe),
      pb_latest: numericValue(raw.pb ?? raw.pb_latest),
      pfcf_latest: numericValue(raw.pfcf ?? raw.pfcf_latest),
      dividend_yield_pct: numericValue(raw.divYield ?? raw.dividend_yield_pct),
      snapshot_date: raw.snapDate ?? raw.snapshot_date ?? dataset.snapshotDate ?? null,
    };
  });
}

export function filterRows(rows, options = {}) {
  const source = Array.isArray(rows) ? rows : [];
  const queryText = String(options.query || "").trim().toLocaleLowerCase();
  const queries = [...new Set([queryText, toTraditionalHK(queryText).toLocaleLowerCase()])].filter(Boolean);
  const indexPool = String(options.indexPool || "ALL").toUpperCase();
  const market = String(options.market || "ALL").toUpperCase();
  const track = String(options.track || "ALL").toUpperCase();
  const sector = String(options.sector || "ALL");
  const compounderOnly = Boolean(options.compounderOnly);

  return source.filter((row) => {
    if (indexPool === "TIER1" && String(row.trust_tier || "").toUpperCase() !== "TIER1") return false;
    if (indexPool !== "ALL" && indexPool !== "TIER1") {
      const indices = Array.isArray(row.indices) ? row.indices : [];
      if (!indices.includes(indexPool)) return false;
    }
    if (market !== "ALL" && String(row.market || "").toUpperCase() !== market) return false;
    if (track !== "ALL" && String(row.track || "GENERAL").toUpperCase() !== track) return false;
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
  const pageSize = showAll ? Math.max(total, 1) : Math.max(1, Math.trunc(Number(options.pageSize) || 50));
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

export function countRowsByIndex(rows) {
  const counts = { ALL: Array.isArray(rows) ? rows.length : 0, TIER1: 0, SP500: 0, HSI: 0, CURATED: 0 };
  if (!Array.isArray(rows)) return counts;
  for (const row of rows) {
    if (String(row.trust_tier || "").toUpperCase() === "TIER1") counts.TIER1 += 1;
    const indices = Array.isArray(row.indices) ? row.indices : [];
    for (const label of indices) {
      counts[label] = (counts[label] || 0) + 1;
    }
  }
  return counts;
}

export function parseCsv(text) {
  const cleaned = String(text || "").replace(/^\uFEFF/, "");
  const rows = [];
  let row = [];
  let cell = "";
  let inQuotes = false;

  for (let i = 0; i < cleaned.length; i += 1) {
    const char = cleaned[i];
    if (inQuotes) {
      if (char === '"') {
        if (cleaned[i + 1] === '"') {
          cell += '"';
          i += 1;
        } else {
          inQuotes = false;
        }
      } else {
        cell += char;
      }
      continue;
    }
    if (char === '"') {
      inQuotes = true;
    } else if (char === ",") {
      row.push(cell);
      cell = "";
    } else if (char === "\r") {
      if (cleaned[i + 1] === "\n") i += 1;
      row.push(cell);
      rows.push(row);
      row = [];
      cell = "";
    } else if (char === "\n") {
      row.push(cell);
      rows.push(row);
      row = [];
      cell = "";
    } else {
      cell += char;
    }
  }
  if (cell.length > 0 || row.length > 0) {
    row.push(cell);
    rows.push(row);
  }
  if (!rows.length) return { headers: [], records: [] };
  const headers = rows[0].map((col) => col.trim());
  const records = [];
  for (let index = 1; index < rows.length; index += 1) {
    const values = rows[index];
    if (values.length === 1 && values[0] === "") continue;
    const record = {};
    for (let col = 0; col < headers.length; col += 1) {
      record[headers[col]] = values[col] ?? "";
    }
    records.push(record);
  }
  return { headers, records };
}

export function isSafeReadOnlySql(sql) {
  const source = String(sql || "").trim();
  if (!source) return false;
  // Single-pass lexical scan: strip string literals & comments in true SQL token order
  // so patterns like `SELECT '--'; DROP TABLE ...` can never spoof comment stripping.
  let sanitized = "";
  let i = 0;
  while (i < source.length) {
    const ch = source[i];
    const next = source[i + 1] || "";
    if (ch === "'") {
      sanitized += " '' ";
      i += 1;
      let closed = false;
      while (i < source.length) {
        if (source[i] === "'") {
          if (source[i + 1] === "'") {
            i += 2;
            continue;
          }
          i += 1;
          closed = true;
          break;
        }
        i += 1;
      }
      if (!closed) return false;
      continue;
    }
    if (ch === '"') {
      sanitized += ' "" ';
      i += 1;
      let closed = false;
      while (i < source.length) {
        if (source[i] === '"') {
          if (source[i + 1] === '"') {
            i += 2;
            continue;
          }
          i += 1;
          closed = true;
          break;
        }
        i += 1;
      }
      if (!closed) return false;
      continue;
    }
    if (ch === "`") {
      sanitized += " `` ";
      i += 1;
      let closed = false;
      while (i < source.length) {
        if (source[i] === "`") {
          if (source[i + 1] === "`") {
            i += 2;
            continue;
          }
          i += 1;
          closed = true;
          break;
        }
        i += 1;
      }
      if (!closed) return false;
      continue;
    }
    if (ch === "[") {
      sanitized += " [] ";
      i += 1;
      let closed = false;
      while (i < source.length) {
        if (source[i] === "]") {
          i += 1;
          closed = true;
          break;
        }
        i += 1;
      }
      if (!closed) return false;
      continue;
    }
    if (ch === "-" && next === "-") {
      i += 2;
      while (i < source.length && source[i] !== "\n") i += 1;
      sanitized += " ";
      continue;
    }
    if (ch === "/" && next === "*") {
      i += 2;
      let closed = false;
      while (i < source.length) {
        if (source[i] === "*" && source[i + 1] === "/") {
          i += 2;
          closed = true;
          break;
        }
        i += 1;
      }
      if (!closed) return false;
      sanitized += " ";
      continue;
    }
    sanitized += ch;
    i += 1;
  }
  const normalized = sanitized.trim();
  if (!/^(SELECT|WITH|EXPLAIN)\b/i.test(normalized)) return false;
  const withoutTrailingSemicolon = normalized.replace(/;\s*$/, "");
  if (withoutTrailingSemicolon.includes(";")) return false;
  if (/\b(INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|ATTACH|DETACH|REPLACE|VACUUM|REINDEX|PRAGMA|RECURSIVE)\b/i.test(withoutTrailingSemicolon)) {
    return false;
  }
  return true;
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
  if (!Number.isInteger(years) || years < 1 || years > 100) throw new RangeError("years must be an integer from 1 to 100");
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
