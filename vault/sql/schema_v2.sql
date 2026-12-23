-- ============================================================================
-- HKYHUGH · /vault/ v2.0
-- SQLite 3.45+ 标准化表结构：四轨会计口径、双层信任边界与多指数成员关系
-- 金额字段统一采用百万单位；fx_to_usd 表示 1 USD 可兑换的原币种金额。
-- ============================================================================

PRAGMA foreign_keys = ON;

-- 1. 公司维度表
-- 保留 v1 核心字段；accounting_regime 用于兼容既有清洗程序，
-- track 与 sub_regime 分别承载四轨评分和行业细分口径。
CREATE TABLE IF NOT EXISTS dim_companies (
    ticker              TEXT PRIMARY KEY,
    yfinance_symbol     TEXT NOT NULL UNIQUE,
    sec_cik             TEXT,
    name_zh             TEXT NOT NULL,
    name_en             TEXT NOT NULL,
    market              TEXT NOT NULL CHECK (market IN ('US', 'HKEX')),
    sector_code         TEXT NOT NULL CHECK (sector_code IN (
                            'tech_ai',
                            'internet_platform',
                            'consumer_retail',
                            'healthcare',
                            'industrials_moat',
                            'financials_fig',
                            'real_estate_reit',
                            'utilities_energy'
                        )),
    subsector_zh        TEXT NOT NULL,
    subsector_en        TEXT NOT NULL,
    accounting_std      TEXT NOT NULL CHECK (accounting_std IN ('US GAAP', 'IFRS')),
    reporting_currency  TEXT NOT NULL CHECK (reporting_currency IN (
                            'USD', 'RMB', 'HKD', 'EUR', 'TWD',
                            'JPY', 'GBP', 'CHF', 'CAD'
                        )),
    trading_currency    TEXT NOT NULL CHECK (trading_currency IN (
                            'USD', 'RMB', 'HKD', 'EUR', 'TWD',
                            'JPY', 'GBP', 'CHF', 'CAD'
                        )),
    accounting_regime   TEXT NOT NULL DEFAULT 'NON_FIN'
                        CHECK (accounting_regime IN ('NON_FIN', 'BANK', 'INSURER')),
    track               TEXT NOT NULL DEFAULT 'GENERAL'
                        CHECK (track IN ('GENERAL', 'FINANCIAL', 'REIT', 'UTILITY')),
    sub_regime          TEXT NOT NULL DEFAULT 'NON_FIN',
    trust_tier          TEXT NOT NULL DEFAULT 'TIER2'
                        CHECK (trust_tier IN ('TIER1', 'TIER2')),
    indices_json        TEXT NOT NULL DEFAULT '["CURATED"]'
                        CHECK (
                            json_valid(indices_json)
                            AND json_type(indices_json) = 'array'
                        ),
    index_status        TEXT NOT NULL DEFAULT 'ACTIVE'
                        CHECK (index_status IN ('ACTIVE', 'REMOVED')),
    has_deep_dive       INTEGER NOT NULL DEFAULT 0 CHECK (has_deep_dive IN (0, 1)),
    deep_dive_url       TEXT,
    batch_tier          INTEGER NOT NULL DEFAULT 1 CHECK (batch_tier >= 1),
    data_source         TEXT NOT NULL DEFAULT 'YFINANCE'
);

CREATE INDEX IF NOT EXISTS idx_companies_sector_market
    ON dim_companies (sector_code, market, accounting_regime);

CREATE INDEX IF NOT EXISTS idx_companies_track_sector
    ON dim_companies (track, sector_code, index_status);

CREATE INDEX IF NOT EXISTS idx_companies_trust_tier
    ON dim_companies (trust_tier, index_status);

-- 2. 年度核心财报事实表
-- 同时保留原财报币种与 USD 可比口径；空值表示该指标不适用于相应会计轨道。
CREATE TABLE IF NOT EXISTS fact_annual_financials (
    ticker                      TEXT NOT NULL REFERENCES dim_companies(ticker) ON DELETE CASCADE,
    fiscal_year                 INTEGER NOT NULL CHECK (fiscal_year BETWEEN 2018 AND 2035),
    period_end_date             TEXT,
    fx_to_usd                   REAL NOT NULL CHECK (fx_to_usd > 0),

    -- 原财报币种核心字段（单位：百万 reporting_currency）
    revenue_native_mn           REAL NOT NULL,
    gross_profit_native_mn      REAL,
    operating_income_native_mn  REAL,
    net_income_native_mn        REAL NOT NULL,
    ocf_native_mn               REAL,
    capex_native_mn             REAL,
    fcf_native_mn               REAL,
    cash_and_st_native_mn       REAL,
    total_debt_native_mn        REAL,
    total_assets_native_mn      REAL,
    net_cash_native_mn          REAL,
    total_equity_native_mn      REAL NOT NULL,
    dividends_paid_native_mn    REAL NOT NULL DEFAULT 0,
    buybacks_native_mn          REAL NOT NULL DEFAULT 0,
    diluted_shares_mn           REAL CHECK (diluted_shares_mn IS NULL OR diluted_shares_mn > 0),

    -- 统一美元可比口径（单位：百万 USD）
    revenue_usd_mn              REAL NOT NULL,
    gross_profit_usd_mn         REAL,
    operating_income_usd_mn     REAL,
    net_income_usd_mn           REAL NOT NULL,
    ocf_usd_mn                  REAL,
    capex_usd_mn                REAL,
    fcf_usd_mn                  REAL,
    cash_and_st_usd_mn          REAL,
    total_debt_usd_mn           REAL,
    total_assets_usd_mn         REAL,
    net_cash_usd_mn             REAL,
    total_equity_usd_mn         REAL NOT NULL,
    dividends_paid_usd_mn       REAL NOT NULL DEFAULT 0,
    buybacks_usd_mn             REAL NOT NULL DEFAULT 0,

    -- 税前利润与所得税用于税率及盈利质量核验。
    pretax_income_native_mn     REAL,
    tax_expense_native_mn       REAL,
    pretax_income_usd_mn        REAL,
    tax_expense_usd_mn          REAL,

    -- 核心财务效率与健康度指标
    gross_margin_pct            REAL,
    operating_margin_pct        REAL,
    net_margin_pct              REAL,
    roe_pct                     REAL,
    roic_pct                    REAL,
    ocf_to_ni_ratio             REAL,
    health_score                REAL NOT NULL CHECK (health_score BETWEEN 0 AND 100),

    PRIMARY KEY (ticker, fiscal_year)
);

CREATE INDEX IF NOT EXISTS idx_financials_year_profit
    ON fact_annual_financials (fiscal_year DESC, net_income_usd_mn DESC);

CREATE INDEX IF NOT EXISTS idx_financials_ticker_year
    ON fact_annual_financials (ticker, fiscal_year DESC);

-- 3. 市场估值快照表
CREATE TABLE IF NOT EXISTS market_valuation_snapshots (
    ticker              TEXT PRIMARY KEY REFERENCES dim_companies(ticker) ON DELETE CASCADE,
    snapshot_date       TEXT NOT NULL,
    share_price         REAL NOT NULL CHECK (share_price > 0),
    trading_currency    TEXT NOT NULL CHECK (trading_currency IN (
                            'USD', 'RMB', 'HKD', 'EUR', 'TWD',
                            'JPY', 'GBP', 'CHF', 'CAD'
                        )),
    market_cap_usd_mn   REAL NOT NULL CHECK (market_cap_usd_mn > 0),
    pe_ttm              REAL,
    pb_latest           REAL,
    pfcf_latest         REAL,
    dividend_yield_pct  REAL
);

-- 4. 数据清洗质检台账
CREATE TABLE IF NOT EXISTS etl_quality_audit (
    ticker              TEXT PRIMARY KEY REFERENCES dim_companies(ticker) ON DELETE CASCADE,
    years_covered       INTEGER NOT NULL CHECK (years_covered >= 1),
    min_fiscal_year     INTEGER NOT NULL,
    max_fiscal_year     INTEGER NOT NULL,
    source_tag          TEXT NOT NULL,
    quality_grade       TEXT NOT NULL CHECK (quality_grade IN (
                            'GOLD_AUDITED', 'PASS_CLEAN', 'PASS_PARTIAL'
                        )),
    audit_note          TEXT
);
