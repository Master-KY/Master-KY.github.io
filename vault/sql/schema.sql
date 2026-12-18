-- ============================================================================
-- HKYHUGH · 系列 02《价值投资百企数据库》(/vault/)
-- SQLite 3.45+ 标准化表结构 (支持 120 -> 200 -> 300+ 家跨市场公司平滑扩容)
-- ============================================================================

PRAGMA foreign_keys = ON;

-- 1. 公司维度户口本 (dim_companies)
-- 区分 NON_FIN (实体企业)、BANK (商业银行/投行)、INSURER (保险集团)，防止跨会计制度乱算毛利率/净现金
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
                            'financials_fig'
                        )),
    subsector_zh        TEXT NOT NULL,
    subsector_en        TEXT NOT NULL,
    accounting_std      TEXT NOT NULL CHECK (accounting_std IN ('US GAAP', 'IFRS')),
    reporting_currency  TEXT NOT NULL CHECK (reporting_currency IN ('USD', 'RMB', 'HKD', 'EUR', 'TWD', 'JPY', 'GBP')),
    trading_currency    TEXT NOT NULL CHECK (trading_currency IN ('USD', 'HKD')),
    accounting_regime   TEXT NOT NULL CHECK (accounting_regime IN ('NON_FIN', 'BANK', 'INSURER')),
    has_deep_dive       INTEGER NOT NULL DEFAULT 0 CHECK (has_deep_dive IN (0, 1)),
    deep_dive_url       TEXT,
    batch_tier          INTEGER NOT NULL DEFAULT 1 CHECK (batch_tier >= 1),
    data_source         TEXT NOT NULL DEFAULT 'YFINANCE'
);

CREATE INDEX IF NOT EXISTS idx_companies_sector_market
    ON dim_companies (sector_code, market, accounting_regime);

-- 2. 年度经审计核心财报事实表 (fact_annual_financials)
-- 同时保存【原财报币种百万单位】与【按财年汇率统一折算的美元百万 USD mn 口径】
-- 汇率约定与 /tools/ 一致：fx_to_usd 表示 1 USD 可兑换多少原财报货币 (USD_mn = native_mn / fx_to_usd)
CREATE TABLE IF NOT EXISTS fact_annual_financials (
    ticker                      TEXT NOT NULL REFERENCES dim_companies(ticker) ON DELETE CASCADE,
    fiscal_year                 INTEGER NOT NULL CHECK (fiscal_year BETWEEN 2018 AND 2035),
    period_end_date             TEXT,
    fx_to_usd                   REAL NOT NULL CHECK (fx_to_usd > 0),

    -- 原财报币种核心字段 (单位: 百万 reporting_currency)
    revenue_native_mn           REAL NOT NULL,
    gross_profit_native_mn      REAL,   -- BANK / INSURER 允许为 NULL (金融股不适用传统毛利)
    operating_income_native_mn  REAL,
    net_income_native_mn        REAL NOT NULL,
    ocf_native_mn               REAL,
    capex_native_mn             REAL,   -- 资本开支绝对正值
    fcf_native_mn               REAL,
    cash_and_st_native_mn       REAL,
    total_debt_native_mn        REAL,   -- 实体企业含表内有息债 + 租赁负债
    net_cash_native_mn          REAL,   -- cash_and_st - total_debt (BANK / INSURER 为 NULL)
    total_equity_native_mn      REAL NOT NULL,
    dividends_paid_native_mn    REAL NOT NULL DEFAULT 0,
    buybacks_native_mn          REAL NOT NULL DEFAULT 0,
    diluted_shares_mn           REAL CHECK (diluted_shares_mn IS NULL OR diluted_shares_mn > 0),

    -- 统一美元可比口径 (单位: 百万美元 USD mn)
    revenue_usd_mn              REAL NOT NULL,
    gross_profit_usd_mn         REAL,
    operating_income_usd_mn     REAL,
    net_income_usd_mn           REAL NOT NULL,
    ocf_usd_mn                  REAL,
    fcf_usd_mn                  REAL,
    net_cash_usd_mn             REAL,
    total_equity_usd_mn         REAL NOT NULL,
    dividends_paid_usd_mn       REAL NOT NULL DEFAULT 0,
    buybacks_usd_mn             REAL NOT NULL DEFAULT 0,

    -- 核心财务效率与健康度指标
    gross_margin_pct            REAL,   -- BANK / INSURER 为 NULL
    operating_margin_pct        REAL,
    net_margin_pct              REAL,
    roe_pct                     REAL,
    roic_pct                    REAL,   -- BANK / INSURER 为 NULL (金融股统一看 ROE / RoTE)
    ocf_to_ni_ratio             REAL,   -- 真实现金含金量 = 经营现金流 / 净利润 (净利润 > 0 的实体企业)
    health_score                REAL NOT NULL CHECK (health_score BETWEEN 0 AND 100),

    PRIMARY KEY (ticker, fiscal_year)
);

CREATE INDEX IF NOT EXISTS idx_financials_year_profit
    ON fact_annual_financials (fiscal_year DESC, net_income_usd_mn DESC);

-- 3. 最新市场市值与估值倍数快照表 (供 Tab 3 长期复利沙盘选股推演)
CREATE TABLE IF NOT EXISTS market_valuation_snapshots (
    ticker              TEXT PRIMARY KEY REFERENCES dim_companies(ticker) ON DELETE CASCADE,
    snapshot_date       TEXT NOT NULL,
    share_price         REAL NOT NULL CHECK (share_price > 0),
    trading_currency    TEXT NOT NULL CHECK (trading_currency IN ('USD', 'HKD')),
    market_cap_usd_mn   REAL NOT NULL CHECK (market_cap_usd_mn > 0),
    pe_ttm              REAL,
    pb_latest           REAL,
    pfcf_latest         REAL,
    dividend_yield_pct  REAL
);

-- 4. 数据清洗质检台账 (ETL Data Quality Audit Log)
CREATE TABLE IF NOT EXISTS etl_quality_audit (
    ticker              TEXT PRIMARY KEY REFERENCES dim_companies(ticker) ON DELETE CASCADE,
    years_covered       INTEGER NOT NULL CHECK (years_covered >= 1),
    min_fiscal_year     INTEGER NOT NULL,
    max_fiscal_year     INTEGER NOT NULL,
    source_tag          TEXT NOT NULL,
    quality_grade       TEXT NOT NULL CHECK (quality_grade IN ('GOLD_AUDITED', 'PASS_CLEAN', 'PASS_PARTIAL')),
    audit_note          TEXT
);
