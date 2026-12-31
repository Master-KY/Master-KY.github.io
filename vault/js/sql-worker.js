/* eslint-env worker */
/**
 * HKYHUGH /vault/ v2.0 — Dedicated SQLite WASM & CSV Parser Web Worker.
 * Runs 1.85 MB CSV parsing, :memory: SQLite hydration, and read-only SQL execution
 * completely off the UI main thread so runaway queries can be terminated after 5 s.
 */

const VENDOR_BASE = "../vendor/";
const CACHE_BUST = "20261223";
const MAX_RETURN_ROWS = 500;
const MAX_CELL_CHARS = 512;
const MAX_RESULT_BYTES = 256 * 1024;
const textEncoder = new TextEncoder();

let db = null;
let readyMeta = null;

function parseCsv(text) {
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

function isSafeReadOnlySql(sql) {
  const source = String(sql || "").trim();
  if (!source) return false;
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

function parseSqlCell(value, isNumeric) {
  if (value === "" || value === null || value === undefined) return null;
  if (!isNumeric) return value;
  const num = Number(value);
  return Number.isFinite(num) ? num : null;
}

function hydrateSqliteDb(SQL, schemaSql, viewsSql, csvRecords) {
  const database = new SQL.Database();
  database.run("PRAGMA foreign_keys = OFF;");
  database.run(schemaSql);

  const tableCols = (table) => {
    const res = database.exec(`PRAGMA table_info(${table});`);
    if (!res.length) return [];
    return res[0].values.map((r) => ({ name: r[1], numeric: /INT|REAL|NUM/i.test(String(r[2] || "")) }));
  };

  const dimCols = tableCols("dim_companies");
  const factCols = tableCols("fact_annual_financials");
  const snapCols = tableCols("market_valuation_snapshots");
  const auditCols = tableCols("etl_quality_audit");

  const seenDim = new Set();
  const seenSnap = new Set();
  const seenAudit = new Set();

  const insertMany = (table, cols, rowsList) => {
    if (!rowsList.length) return;
    const sql = `INSERT OR IGNORE INTO ${table} (${cols.map((c) => c.name).join(",")}) VALUES (${cols.map(() => "?").join(",")})`;
    const stmt = database.prepare(sql);
    for (const row of rowsList) {
      stmt.run(cols.map((col) => parseSqlCell(row[col.name], col.numeric)));
    }
    stmt.free();
  };

  const cleanNameZh = (val) => {
    if (typeof val !== "string") return val;
    return val.split(/[｜|]/)[0].trim();
  };

  const dimRows = [];
  const snapRows = [];
  const auditRows = [];
  for (const rec of csvRecords) {
    const ticker = rec.ticker;
    if (!ticker) continue;
    if (typeof rec.name_zh === "string" && /[｜|]/.test(rec.name_zh)) {
      rec.name_zh = cleanNameZh(rec.name_zh);
    }
    if (!seenDim.has(ticker)) {
      seenDim.add(ticker);
      dimRows.push(rec);
    }
    if (!seenSnap.has(ticker) && rec.snapshot_date && rec.share_price && rec.market_cap_usd_mn) {
      seenSnap.add(ticker);
      snapRows.push(rec);
    }
    if (!seenAudit.has(ticker) && rec.years_covered) {
      seenAudit.add(ticker);
      auditRows.push(rec);
    }
  }

  database.run("BEGIN TRANSACTION;");
  insertMany("dim_companies", dimCols, dimRows);
  insertMany("fact_annual_financials", factCols, csvRecords);
  insertMany("market_valuation_snapshots", snapCols, snapRows);
  insertMany("etl_quality_audit", auditCols, auditRows);
  database.run("COMMIT;");
  database.run(viewsSql);
  database.run("PRAGMA query_only = ON;");
  return { database, companyCount: seenDim.size, rowCount: csvRecords.length };
}

async function handleInit() {
  if (db && readyMeta) {
    self.postMessage({ type: "ready", ...readyMeta });
    return;
  }
  if (typeof self.initSqlJs !== "function") {
    importScripts(`${VENDOR_BASE}sql-wasm.js?v=${CACHE_BUST}`);
  }
  if (typeof self.initSqlJs !== "function") {
    throw new Error("initSqlJs missing after loading sql-wasm.js");
  }
  const [SQL, csvResp, schemaResp, viewsResp] = await Promise.all([
    self.initSqlJs({ locateFile: (file) => `${VENDOR_BASE}${file}` }),
    fetch("../data/vault_clean_v2.csv", { cache: "no-cache" }),
    fetch("../sql/schema_v2.sql", { cache: "no-cache" }),
    fetch("../sql/views_v2.sql", { cache: "no-cache" }),
  ]);
  if (!csvResp.ok) throw new Error(`HTTP ${csvResp.status} · vault_clean_v2.csv`);
  if (!schemaResp.ok) throw new Error(`HTTP ${schemaResp.status} · schema_v2.sql`);
  if (!viewsResp.ok) throw new Error(`HTTP ${viewsResp.status} · views_v2.sql`);
  const [csvText, schemaText, viewsText] = await Promise.all([
    csvResp.text(),
    schemaResp.text(),
    viewsResp.text(),
  ]);
  const parsed = parseCsv(csvText);
  const hydrated = hydrateSqliteDb(SQL, schemaText, viewsText, parsed.records);
  db = hydrated.database;
  readyMeta = {
    companyCount: hydrated.companyCount,
    rowCount: hydrated.rowCount,
    viewsText,
  };
  self.postMessage({ type: "ready", ...readyMeta });
}

function handleQuery(id, sql) {
  if (!db) {
    self.postMessage({ type: "error", id, message: "SQLite worker database not initialized" });
    return;
  }
  if (!isSafeReadOnlySql(sql)) {
    self.postMessage({ type: "error", id, message: "Read-only guard rejected statement" });
    return;
  }
  const started = performance.now();
  try {
    let stmtCount = 0;
    for (const _stmt of db.iterateStatements(sql)) {
      stmtCount += 1;
    }
    if (stmtCount > 1) {
      self.postMessage({ type: "error", id, message: "Read-only guard rejected multi-statement SQL" });
      return;
    }
    if (stmtCount === 0) {
      self.postMessage({ type: "result", id, columns: [], values: [], totalRows: 0, elapsedMs: performance.now() - started });
      return;
    }

    const stmt = db.prepare(sql);
    const columns = [];
    const values = [];
    let totalRows = 0;
    try {
      for (const col of stmt.getColumnNames()) {
        const colName = String(col ?? "");
        columns.push(colName.length > MAX_CELL_CHARS ? colName.slice(0, MAX_CELL_CHARS) : colName);
      }
      const baseOverhead = textEncoder.encode(
        JSON.stringify({ type: "result", id, columns, values: [], totalRows: 0, elapsedMs: 0 })
      ).length + 64;
      let byteBudget = Math.max(0, MAX_RESULT_BYTES - baseOverhead);
      let budgetExhausted = false;

      while (stmt.step()) {
        totalRows += 1;
        if (values.length < MAX_RETURN_ROWS && !budgetExhausted) {
          const row = stmt.get().map((cell) => {
            if (typeof cell === "string" && cell.length > MAX_CELL_CHARS) {
              return cell.slice(0, MAX_CELL_CHARS);
            }
            return cell;
          });
          const rowBytes = textEncoder.encode(JSON.stringify(row)).length + 1;
          if (rowBytes <= byteBudget) {
            values.push(row);
            byteBudget -= rowBytes;
          } else {
            budgetExhausted = true;
          }
        }
      }
    } finally {
      stmt.free();
    }

    const elapsedMs = performance.now() - started;
    const payload = {
      type: "result",
      id,
      columns,
      values,
      totalRows,
      elapsedMs,
    };
    while (values.length > 0 && textEncoder.encode(JSON.stringify(payload)).length > MAX_RESULT_BYTES) {
      values.pop();
    }
    self.postMessage(payload);
  } catch (error) {
    self.postMessage({
      type: "error",
      id,
      message: error instanceof Error ? error.message : String(error),
    });
  }
}

self.onmessage = async (event) => {
  const msg = event.data || {};
  if (msg.type === "init") {
    try {
      await handleInit();
    } catch (error) {
      self.postMessage({
        type: "init-error",
        message: error instanceof Error ? error.message : String(error),
      });
    }
    return;
  }
  if (msg.type === "query") {
    handleQuery(msg.id, msg.sql);
  }
};
