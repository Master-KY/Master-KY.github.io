/**
 * Master-KY.github.io — Dedicated Client & App Security Regression Suite (M7)
 * Run via: node research/scripts/test_security_regressions.mjs
 */

import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { describe, it, beforeEach } from 'node:test';
import { fileURLToPath, pathToFileURL } from 'node:url';
import vm from 'node:vm';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const ROOT = path.resolve(__dirname, '../..');

function createMemoryStorage() {
  const map = new Map();
  return {
    getItem: (k) => (map.has(String(k)) ? map.get(String(k)) : null),
    setItem: (k, v) => map.set(String(k), String(v)),
    removeItem: (k) => map.delete(String(k)),
    clear: () => map.clear()
  };
}

globalThis.localStorage = createMemoryStorage();
globalThis.window = globalThis;
globalThis.window.dispatchEvent = () => true;
globalThis.CustomEvent = class CustomEvent { constructor(type, init = {}) { this.type = type; this.detail = init.detail; } };
globalThis.document = {
  documentElement: { lang: 'zh-Hans' },
  querySelectorAll: () => [],
  dispatchEvent: () => true
};
if (!globalThis.navigator) {
  Object.defineProperty(globalThis, 'navigator', {
    value: { languages: ['zh-CN'], language: 'zh-CN' },
    configurable: true
  });
}

const gameI18n = await import(pathToFileURL(path.join(ROOT, 'game', 'js', 'game-i18n.js')).href);
const gameState = await import(pathToFileURL(path.join(ROOT, 'game', 'js', 'state.js')).href);
const vaultEngine = await import(pathToFileURL(path.join(ROOT, 'vault', 'js', 'vault-engine.js')).href);
const toolsEngine = await import(pathToFileURL(path.join(ROOT, 'assets', 'js', 'engines', 'tools.js')).href);
const chartsUi = await import(pathToFileURL(path.join(ROOT, 'assets', 'js', 'ui', 'charts.js')).href);
const siteI18n = await import(pathToFileURL(path.join(ROOT, 'assets', 'js', 'ui', 'i18n.js')).href);

function loadGameDb() {
  const readJson = (rel) => JSON.parse(fs.readFileSync(path.join(ROOT, 'game', 'data', rel), 'utf8'));
  gameState.initDatabase({
    geoData: readJson('hk18_geography.json'),
    districtsData: readJson('districts_and_plots.json'),
    shopsData: readJson('shop_types.json'),
    managersData: readJson('managers_and_unis.json'),
    rivalsData: readJson('rivals.json'),
    eventsData: readJson('events_and_news.json')
  });
}

describe('Master-KY.github.io Security Regressions (M7)', () => {
  beforeEach(() => {
    globalThis.localStorage.clear();
  });

  it('hardens /game/ esc() and importSaveCode/hydrateState against XSS, __proto__, >64KB, invalid IDs, and bubbleIcon spoofing', () => {
    loadGameDb();

    // 1. esc()
    assert.equal(
      gameI18n.esc('<img src=x onerror="alert(1)">\'&'),
      '&lt;img src=x onerror=&quot;alert(1)&quot;&gt;&#39;&amp;'
    );

    // 2. > 64KB save code rejected
    const hugeJson = JSON.stringify({ cash: 180000, day: 1, pad: 'A'.repeat(70_000) });
    const hugeB64 = Buffer.from(hugeJson, 'utf8').toString('base64');
    assert.equal(gameState.importSaveCode(`CK2:${hugeB64}`).ok, false);

    // 3. __proto__, invalid shopTypeId/plotId, XSS liveFeed, spoofed bubbleIcon
    const firstPlotId = gameState.DB.plots[0].id;
    const firstShopId = gameState.DB.shopTypes[0].id;
    const firstEvent = gameState.DB.interactiveEvents[0];
    const maliciousSave = `{
      "cash": 200000,
      "day": 5,
      "__proto__": { "pollutedGame": true },
      "stores": {
        "${firstPlotId}": { "plotId": "${firstPlotId}", "shopTypeId": "${firstShopId}", "level": 99 },
        "evil_plot_id": { "plotId": "evil_plot_id", "shopTypeId": "${firstShopId}" },
        "p02": { "plotId": "p02", "shopTypeId": "evil_shop_id" }
      },
      "activeBubbles": [{
        "uid": "b1",
        "eventId": "${firstEvent.id}",
        "plotId": "${firstPlotId}",
        "bubbleIcon": "<img src=x onerror=alert(1)>",
        "bubbleType": "<script>",
        "daysLeft": 2
      }],
      "liveFeed": [{
        "day": 5,
        "text": { "sc": "<script>alert(1)</script>", "tc": "ok", "en": "ok" },
        "tone": "evil_tone"
      }]
    }`;
    const b64 = Buffer.from(maliciousSave, 'utf8').toString('base64');
    const res = gameState.importSaveCode(`CK2:${b64}`);
    assert.equal(res.ok, true);
    assert.equal(({}).pollutedGame, undefined);
    assert.equal(res.state.stores.evil_plot_id, undefined);
    assert.equal(res.state.stores.p02, undefined);
    assert.equal(res.state.stores[firstPlotId].level, 3); // clamped to 1..3
    assert.equal(res.state.activeBubbles[0].bubbleIcon, firstEvent.bubbleIcon || '✨');
    assert.equal(res.state.activeBubbles[0].bubbleType, firstEvent.bubbleType || 'opportunity');
    assert.equal(res.state.liveFeed[0].tone, 'info');
  });

  it('enforces /vault/ SQLite read-only guard against [...]/`...` identifier bypasses and multi-statement execution in sql-worker.js', () => {
    // 1. vault-engine.js isSafeReadOnlySql
    assert.equal(vaultEngine.isSafeReadOnlySql('SELECT ticker FROM dim_companies LIMIT 5'), true);
    assert.equal(vaultEngine.isSafeReadOnlySql('SELECT [col;DROP TABLE x] FROM dim_companies'), true);
    assert.equal(vaultEngine.isSafeReadOnlySql('SELECT `col;DELETE FROM x` FROM dim_companies'), true);
    assert.equal(vaultEngine.isSafeReadOnlySql('SELECT [unclosed FROM dim_companies'), false);
    assert.equal(vaultEngine.isSafeReadOnlySql('SELECT `unclosed FROM dim_companies'), false);
    assert.equal(vaultEngine.isSafeReadOnlySql("SELECT '--'; DROP TABLE dim_companies"), false);
    assert.equal(vaultEngine.isSafeReadOnlySql('SELECT [ok]; PRAGMA writable_schema=ON'), false);
    assert.equal(vaultEngine.isSafeReadOnlySql('WITH RECURSIVE r(x) AS (SELECT 1 UNION ALL SELECT x+1 FROM r) SELECT * FROM r'), false);

    // 2. sql-worker.js single-statement iterateStatements + prepare execution
    const workerCode = fs.readFileSync(path.join(ROOT, 'vault', 'js', 'sql-worker.js'), 'utf8');
    const posted = [];
    const ctx = {
      TextEncoder,
      performance: { now: () => 0 },
      self: {
        postMessage: (msg) => posted.push(msg),
        onmessage: null
      }
    };
    ctx.self.self = ctx.self;
    vm.runInNewContext(workerCode, ctx);

    // Inject mock db with multi-statement iterateStatements to verify worker rejects >1 statement even if parser passed
    const fakeDb = {
      iterateStatements: (sql) => (sql.includes('MULTI') ? [{}, {}] : [{}]),
      prepare: () => ({
        getColumnNames: () => ['ticker'],
        step: (() => {
          let done = false;
          return () => { if (done) return false; done = true; return true; };
        })(),
        get: () => ['0700.HK'],
        free: () => {}
      })
    };
    // Access handleQuery indirectly by hydrating via vm test helper or checking single-statement enforcement
    // Hydrate db inside vm via exposed handleInit-style mock? Instead call vm.runInNewContext test expression:
    vm.runInNewContext(
      `db = fakeDb; handleQuery('q1', 'SELECT ticker FROM MULTI'); handleQuery('q2', 'SELECT ticker FROM dim_companies');`,
      Object.assign(ctx, { fakeDb })
    );
    assert.equal(posted[0].type, 'error');
    assert.ok(posted[0].message.includes('multi-statement'));
    assert.equal(posted[1].type, 'result');
    assert.deepEqual(JSON.parse(JSON.stringify(posted[1].values)), [['0700.HK']]);
    assert.ok(workerCode.includes('PRAGMA query_only = ON;'));
  });

  it('validates workbench auditTrail paths, projectCagr & simulateCompounder years<=100, i18n Object.hasOwn, charts safeColor, and HTML CSP/referrer meta', () => {
    // 1. workbench.js safeAuditPath & safeHttpUrl behavior
    const wbSrc = fs.readFileSync(path.join(ROOT, 'assets', 'js', 'ui', 'workbench.js'), 'utf8');
    const safeAuditMatch = wbSrc.match(/const safeAuditPath = [\s\S]*?\n\};/);
    assert.ok(safeAuditMatch, 'safeAuditPath must exist in workbench.js');
    const safeAuditPath = vm.runInNewContext(`(${safeAuditMatch[0].replace(/^const safeAuditPath = /, '').replace(/;$/, '')})`);

    assert.equal(safeAuditPath('../data/companies/0700.HK.json'), '../data/companies/0700.HK.json');
    assert.equal(safeAuditPath('../research/raw-notes/0700_HK_audit_report.md'), '../research/raw-notes/0700_HK_audit_report.md');
    assert.equal(safeAuditPath('../research/scripts/validate_0700.py'), '../research/scripts/validate_0700.py');
    assert.equal(safeAuditPath('../../etc/passwd'), null);
    assert.equal(safeAuditPath('../data/companies/../../secret.json'), null);
    assert.equal(safeAuditPath('https://evil.example/a.json'), null);
    assert.equal(safeAuditPath('javascript:alert(1)'), null);
    assert.equal(safeAuditPath('..\\data\\companies\\a.json'), null);

    // 2. projectCagr & simulateCompounder years > 100 guard
    assert.throws(() => toolsEngine.projectCagr({ startValue: 100, cagrPct: 10, years: 101 }));
    assert.throws(() => toolsEngine.projectCagr({ startValue: 100, cagrPct: 10, years: 0 }));
    assert.throws(() => vaultEngine.simulateCompounder({ years: 101, growthPct: 10, buybackShrinkPct: 1, dividendYieldPct: 2, entryPe: 15, exitPe: 15 }), RangeError);
    assert.throws(() => vaultEngine.simulateCompounder({ years: 0, growthPct: 10, buybackShrinkPct: 1, dividendYieldPct: 2, entryPe: 15, exitPe: 15 }), RangeError);

    // 3. i18n.js Object.hasOwn blocks prototype keys like toString/constructor
    assert.equal(siteI18n.t('toString'), 'toString');
    assert.equal(siteI18n.t('constructor'), 'constructor');

    // 4. charts.js color CSS injection guard
    const evilSvg = chartsUi.lineChart({
      labels: ['2024', '2025'],
      values: [10, 20],
      color: 'red;background-image:url(https://evil.test)'
    });
    assert.equal(evilSvg.includes('evil.test'), false);
    assert.equal(evilSvg.includes('style="stroke:'), false);

    const goodSvg = chartsUi.lineChart({
      labels: ['2024', '2025'],
      values: [10, 20],
      color: '#1f4b99'
    });
    assert.ok(goodSvg.includes('style="stroke:#1f4b99"'));

    // 5. Strict CSP & referrer <meta> on all 5 HTML pages
    for (const rel of ['index.html', 'workbench/index.html', 'tools/index.html', 'game/index.html', 'vault/index.html']) {
      const html = fs.readFileSync(path.join(ROOT, rel), 'utf8');
      assert.ok(html.includes('name="referrer" content="strict-origin-when-cross-origin"'), `${rel} missing referrer meta`);
      assert.ok(html.includes('http-equiv="Content-Security-Policy"'), `${rel} missing CSP meta`);
      assert.ok(html.includes("object-src 'none'"), `${rel} CSP missing object-src 'none'`);
      if (rel === 'vault/index.html') {
        assert.ok(html.includes("'wasm-unsafe-eval'") && html.includes("worker-src 'self'"), 'vault CSP must allow wasm-unsafe-eval + worker-src self');
      } else {
        assert.ok(html.includes("script-src 'self';"), `${rel} CSP must restrict script-src 'self'`);
      }
    }
  });

  it('executes assets/js/ui/workbench.js end-to-end for ?ticker=9992.HK without ReferenceError, escaping fy/std and blocking invalid auditTrail/source.url', async () => {
    const prevDocument = globalThis.document;
    const prevLocation = globalThis.location;
    const prevHistory = globalThis.history;
    const prevFetch = globalThis.fetch;
    const prevRAF = globalThis.requestAnimationFrame;
    const prevGetComputedStyle = globalThis.getComputedStyle;
    const prevScrollY = globalThis.scrollY;
    const prevInnerHeight = globalThis.innerHeight;
    const prevAddEventListener = globalThis.window.addEventListener;

    const makeClassList = () => {
      const set = new Set();
      return {
        add: (...cls) => cls.forEach((c) => set.add(c)),
        remove: (...cls) => cls.forEach((c) => set.delete(c)),
        toggle: (c, force) => {
          if (force === undefined) {
            if (set.has(c)) { set.delete(c); return false; }
            set.add(c); return true;
          }
          if (force) set.add(c); else set.delete(c);
          return Boolean(force);
        },
        contains: (c) => set.has(c)
      };
    };

    const makeEl = (tag = 'div', id = '') => {
      const attrs = new Map();
      const children = [];
      const el = {
        tagName: tag.toUpperCase(),
        id,
        hidden: false,
        disabled: false,
        open: false,
        value: '',
        valueAsNumber: NaN,
        textContent: '',
        innerHTML: '',
        className: '',
        dataset: {},
        style: {},
        children,
        classList: makeClassList(),
        setAttribute(k, v) { attrs.set(String(k), String(v)); },
        getAttribute(k) { return attrs.has(String(k)) ? attrs.get(String(k)) : null; },
        removeAttribute(k) { attrs.delete(String(k)); },
        addEventListener() {},
        appendChild(c) { children.push(c); return c; },
        querySelector: () => null,
        querySelectorAll: () => [],
        closest: () => null,
        getBoundingClientRect: () => ({ top: 0, left: 0, width: 100, height: 20 })
      };
      if (id === 'chart-metric') {
        el.options = [{ textContent: '' }, { textContent: '' }, { textContent: '' }];
      }
      return el;
    };

    const elementsById = new Map();
    const getOrMakeEl = (id) => {
      if (!elementsById.has(id)) elementsById.set(id, makeEl('div', id));
      return elementsById.get(id);
    };

    for (const id of [
      'audit-json-link', 'audit-report-link', 'audit-validator-link', 'audited-annual-note',
      'badge-standard', 'badge-unit', 'badge-years', 'bank-ri-control-set', 'behavior-heading',
      'behavior-list', 'behavior-note', 'capex-input', 'chart-metric', 'company-name',
      'company-select', 'company-tagline', 'credibility-score', 'credibility-verdict',
      'dcf-controls', 'dcf-error', 'download-assumptions', 'drawer-company-select',
      'enterprise-value', 'eq-card-label', 'equity-value', 'error-state', 'ev-card-label',
      'fair-value', 'fair-value-unit', 'fcff-control-set', 'financial-body',
      'financial-citation', 'financial-head', 'financial-note', 'financial-tabs',
      'football-field', 'forensic-list', 'forensic-summary', 'implied-ev-ebitda',
      'implied-pe', 'implied-pe-label', 'implied-second-label', 'insurance-av-control-set',
      'loading-state', 'main-chart', 'menu-toggle', 'mobile-company-select',
      'multiples-panel', 'nav-backdrop', 'nav-behavior-label', 'nav-company-market',
      'nav-company-ticker', 'overview-kpis', 'projection-chart', 'projection-heading-note',
      'projection-heading-title', 'promise-list', 'ref-delta-badge', 'regional-mix',
      'regional-mix-title', 'regional-year', 'reset-dcf', 'sensitivity-body',
      'sensitivity-head', 'sensitivity-heading-title', 'sensitivity-unit-label',
      'source-register', 'tab-balance', 'tab-cashflow', 'tab-income', 'tab-kpis',
      'tax-input', 'terminal-weight', 'tv-card-label', 'valuation-heading', 'workbench-content'
    ]) {
      getOrMakeEl(id);
    }

    const bodyEl = makeEl('body');
    globalThis.document = {
      documentElement: { lang: 'zh-Hans', scrollHeight: 1200 },
      body: bodyEl,
      querySelector: (sel) => {
        if (sel.startsWith('#')) return getOrMakeEl(sel.slice(1));
        return makeEl();
      },
      querySelectorAll: () => [],
      addEventListener: () => {},
      dispatchEvent: () => true
    };
    globalThis.location = new URL('https://master-ky.github.io/workbench/?ticker=9992.HK');
    globalThis.history = { replaceState: () => {} };
    globalThis.requestAnimationFrame = () => 1;
    globalThis.getComputedStyle = () => ({ getPropertyValue: () => '78' });
    globalThis.scrollY = 0;
    globalThis.innerHeight = 900;
    globalThis.window.addEventListener = () => {};

    const companiesJson = JSON.parse(fs.readFileSync(path.join(ROOT, 'data', 'companies.json'), 'utf8'));
    const popMartJson = JSON.parse(fs.readFileSync(path.join(ROOT, 'data', 'companies', '9992.HK.json'), 'utf8'));
    // Inject XSS into fy/std and invalid source.url + auditTrail paths on cloned 9992.HK payload
    const xssYear = 'FY2024<script>alert(1)</script>';
    popMartJson.meta.fiscalYears[popMartJson.meta.fiscalYears.length - 1] = xssYear;
    popMartJson.meta.accountingStandard = 'IFRS<img src=x onerror=alert(1)>';
    popMartJson.meta.auditTrail = {
      reportPath: '../../etc/passwd',
      jsonPath: '../data/companies/9992.HK.json',
      validatorPath: 'https://evil.test/validate.py'
    };
    popMartJson.evidenceSources = [
      { title: { zh: 'Evil', en: 'Evil' }, scope: { zh: 'S', en: 'S' }, url: 'javascript:alert(1)' },
      ...(popMartJson.evidenceSources || [])
    ];

    globalThis.fetch = async (url) => {
      const u = String(url);
      if (u.includes('companies.json')) {
        return new Response(JSON.stringify(companiesJson), { status: 200 });
      }
      if (u.includes('9992.HK.json')) {
        return new Response(JSON.stringify(popMartJson), { status: 200 });
      }
      if (u.includes('market-pulse.json')) {
        return new Response(JSON.stringify({ equities: { '9992.HK': { price: 134.5 } } }), { status: 200 });
      }
      return new Response('{}', { status: 404 });
    };

    try {
      await import(`${pathToFileURL(path.join(ROOT, 'assets', 'js', 'ui', 'workbench.js')).href}?sec=runtime`);
      await new Promise((r) => setTimeout(r, 40));

      assert.equal(getOrMakeEl('error-state').hidden, true, `workbench init errored: ${getOrMakeEl('error-state').textContent}`);
      assert.equal(getOrMakeEl('workbench-content').hidden, false);

      const ffHtml = getOrMakeEl('football-field').innerHTML;
      assert.ok(ffHtml.includes('&lt;script&gt;alert(1)&lt;/script&gt;'), 'fy must be HTML-escaped in football-field');
      assert.equal(ffHtml.includes('<script>'), false);

      assert.equal(getOrMakeEl('badge-standard').textContent, 'IFRS<img src=x onerror=alert(1)>');

      const srcHtml = getOrMakeEl('source-register').innerHTML;
      assert.equal(srcHtml.includes('href="javascript:'), false, 'javascript: source.url must not render as anchor');

      assert.equal(getOrMakeEl('audit-report-link').hidden, true);
      assert.equal(getOrMakeEl('audit-report-link').href, undefined);
      assert.equal(getOrMakeEl('audit-validator-link').hidden, true);
      assert.equal(getOrMakeEl('audit-json-link').hidden, false);
      assert.equal(getOrMakeEl('audit-json-link').href, '../data/companies/9992.HK.json');
    } finally {
      globalThis.document = prevDocument;
      globalThis.location = prevLocation;
      globalThis.history = prevHistory;
      globalThis.fetch = prevFetch;
      globalThis.requestAnimationFrame = prevRAF;
      globalThis.getComputedStyle = prevGetComputedStyle;
      globalThis.scrollY = prevScrollY;
      globalThis.innerHeight = prevInnerHeight;
      globalThis.window.addEventListener = prevAddEventListener;
    }
  });
});
