-- ============================================================================
-- HKYHUGH · 系列 02《价值投资百企数据库》(/vault/)
-- 核心 SQL 窗口函数排行与资本配置分析视图 (可直接公开于网页「SQL 车间」)
-- ============================================================================

-- ----------------------------------------------------------------------------
-- 视图 1：Tab 1 · 同业赚钱实力与真实现金含金量排行榜 (vw_tab1_profit_power)
-- 大白话原理：
--   1) 用 ROW_NUMBER() 锁定每家公司最新一个完整经审计财年；
--   2) 用 RANK() OVER (PARTITION BY sector_code ...) 在同一赛道内排比纯利润；
--   3) 用 ocf_to_ni_ratio (经营现金流 ÷ 净利润) 检验账面利润是不是真收回了兜里现金。
-- ----------------------------------------------------------------------------
DROP VIEW IF EXISTS vw_tab1_profit_power;
CREATE VIEW vw_tab1_profit_power AS
WITH latest_filing AS (
    SELECT
        f.*,
        ROW_NUMBER() OVER (
            PARTITION BY f.ticker
            ORDER BY f.fiscal_year DESC
        ) AS rn_latest
    FROM fact_annual_financials f
)
SELECT
    c.ticker,
    c.name_zh,
    c.name_en,
    c.market,
    c.sector_code,
    c.subsector_zh,
    c.subsector_en,
    c.accounting_std,
    c.reporting_currency,
    c.accounting_regime,
    c.has_deep_dive,
    c.deep_dive_url,
    c.batch_tier,
    lf.fiscal_year AS latest_fiscal_year,
    ROUND(lf.revenue_usd_mn, 1) AS revenue_usd_mn,
    ROUND(lf.revenue_native_mn, 1) AS revenue_native_mn,
    ROUND(lf.net_income_usd_mn, 1) AS net_income_usd_mn,
    ROUND(lf.net_income_native_mn, 1) AS net_income_native_mn,
    ROUND(lf.gross_margin_pct, 1) AS gross_margin_pct,
    ROUND(lf.operating_margin_pct, 1) AS operating_margin_pct,
    ROUND(lf.net_margin_pct, 1) AS net_margin_pct,
    ROUND(COALESCE(lf.roic_pct, lf.roe_pct), 1) AS core_return_pct,
    ROUND(lf.ocf_to_ni_ratio, 2) AS ocf_to_ni_ratio,
    CASE
        WHEN c.accounting_regime IN ('BANK', 'INSURER') THEN 'FIG_REGIME'
        WHEN lf.net_income_usd_mn <= 0 THEN 'LOSS_MAKING'
        WHEN lf.ocf_to_ni_ratio >= 1.10 THEN 'CASH_COW'
        WHEN lf.ocf_to_ni_ratio >= 0.85 THEN 'SOLID'
        ELSE 'ACCRUAL_WATCH'
    END AS cash_quality_tier,
    RANK() OVER (
        ORDER BY lf.net_income_usd_mn DESC
    ) AS global_profit_rank,
    RANK() OVER (
        PARTITION BY c.sector_code
        ORDER BY lf.net_income_usd_mn DESC
    ) AS sector_profit_rank,
    ROUND(
        PERCENT_RANK() OVER (ORDER BY lf.net_income_usd_mn ASC) * 100.0,
        1
    ) AS profit_percentile
FROM latest_filing lf
JOIN dim_companies c ON c.ticker = lf.ticker
WHERE lf.rn_latest = 1;


-- ----------------------------------------------------------------------------
-- 视图 2：Tab 2 · 多年财务健康度 & 巴菲特式资本配置榜 (vw_tab2_health_capital)
-- 大白话原理 (合体原长期复利观察站核心指标)：
--   1) 用窗口函数 FIRST_VALUE / LAG 对比 3-4 年前与最新财年的健康分变化 (底子变厚 ▲ 还是透支 ▼)；
--   2) 追踪总股数 3-4 年真实增减率：负值代表公司真金白银回购并注销了股票 (每股含金量自动变高)；
--   3) 汇总多年累计分红 + 回购占累计净利润的比例，一眼筛出善待股东的长期复利机器。
-- ----------------------------------------------------------------------------
DROP VIEW IF EXISTS vw_tab2_health_capital;
CREATE VIEW vw_tab2_health_capital AS
WITH multiyear_window AS (
    SELECT
        f.ticker,
        f.fiscal_year,
        f.health_score,
        f.net_cash_native_mn,
        f.net_cash_usd_mn,
        f.net_income_usd_mn,
        f.roic_pct,
        f.roe_pct,
        f.diluted_shares_mn,
        ROW_NUMBER() OVER (
            PARTITION BY f.ticker
            ORDER BY f.fiscal_year DESC
        ) AS rn_desc,
        COUNT(*) OVER (
            PARTITION BY f.ticker
        ) AS years_count,
        FIRST_VALUE(f.fiscal_year) OVER w_asc AS start_fiscal_year,
        FIRST_VALUE(f.health_score) OVER w_asc AS start_health_score,
        LAG(f.health_score, 1) OVER w_asc AS prev1_health_score,
        LAG(f.health_score, 2) OVER w_asc AS prev2_health_score,
        FIRST_VALUE(f.diluted_shares_mn) OVER w_asc AS start_shares_mn,
        AVG(COALESCE(f.roic_pct, f.roe_pct)) OVER (
            PARTITION BY f.ticker ORDER BY f.fiscal_year DESC
            ROWS BETWEEN CURRENT ROW AND 2 FOLLOWING
        ) AS avg_core_return_pct,
        SUM(f.dividends_paid_native_mn) OVER w_full AS cum_dividends_native_mn,
        SUM(f.buybacks_native_mn) OVER w_full AS cum_buybacks_native_mn,
        SUM(f.dividends_paid_usd_mn) OVER w_full AS cum_dividends_usd_mn,
        SUM(f.buybacks_usd_mn) OVER w_full AS cum_buybacks_usd_mn,
        SUM(f.net_income_usd_mn) OVER w_full AS cum_net_income_usd_mn
    FROM fact_annual_financials f
    WINDOW
        w_asc AS (PARTITION BY f.ticker ORDER BY f.fiscal_year ASC),
        w_full AS (
            PARTITION BY f.ticker
            ORDER BY f.fiscal_year ASC
            ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING
        )
)
SELECT
    c.ticker,
    c.name_zh,
    c.name_en,
    c.market,
    c.sector_code,
    c.accounting_regime,
    c.reporting_currency,
    c.has_deep_dive,
    c.deep_dive_url,
    mw.years_count,
    mw.start_fiscal_year,
    mw.fiscal_year AS latest_fiscal_year,
    ROUND(mw.prev2_health_score, 1) AS health_y_minus_2,
    ROUND(mw.prev1_health_score, 1) AS health_y_minus_1,
    ROUND(mw.health_score, 1) AS health_score_latest,
    ROUND(mw.health_score - mw.start_health_score, 1) AS health_delta_multiyear,
    CASE
        WHEN (mw.health_score - mw.start_health_score) >= 3.0 THEN 'IMPROVING'
        WHEN (mw.health_score - mw.start_health_score) <= -3.0 THEN 'ERODING'
        ELSE 'STABLE'
    END AS health_trend_flag,
    ROUND(mw.net_cash_usd_mn, 1) AS net_cash_usd_mn,
    ROUND(mw.net_cash_native_mn, 1) AS net_cash_native_mn,
    ROUND(mw.avg_core_return_pct, 1) AS avg_core_return_pct,
    CASE
        WHEN mw.start_shares_mn > 0 AND mw.diluted_shares_mn > 0
        THEN ROUND((mw.diluted_shares_mn - mw.start_shares_mn) / mw.start_shares_mn * 100.0, 2)
        ELSE NULL
    END AS share_count_change_pct,
    ROUND(mw.cum_dividends_usd_mn + mw.cum_buybacks_usd_mn, 1) AS cum_capital_return_usd_mn,
    ROUND(mw.cum_dividends_native_mn + mw.cum_buybacks_native_mn, 1) AS cum_capital_return_native_mn,
    CASE
        WHEN mw.cum_net_income_usd_mn > 0
        THEN ROUND((mw.cum_dividends_usd_mn + mw.cum_buybacks_usd_mn) / mw.cum_net_income_usd_mn * 100.0, 1)
        ELSE NULL
    END AS capital_return_to_ni_pct,
    CASE
        WHEN mw.health_score >= 72.0
         AND COALESCE(mw.avg_core_return_pct, 0) >= 12.0
         AND (c.accounting_regime != 'NON_FIN' OR COALESCE(mw.net_cash_usd_mn, -1) >= 0)
         AND mw.start_shares_mn > 0
         AND mw.diluted_shares_mn > 0
         AND ((mw.diluted_shares_mn - mw.start_shares_mn) / mw.start_shares_mn * 100.0) <= 0.8
        THEN 1
        ELSE 0
    END AS is_buffett_compounder,
    RANK() OVER (
        ORDER BY mw.health_score DESC, mw.avg_core_return_pct DESC
    ) AS global_health_rank,
    RANK() OVER (
        PARTITION BY c.sector_code
        ORDER BY mw.health_score DESC, mw.avg_core_return_pct DESC
    ) AS sector_health_rank
FROM multiyear_window mw
JOIN dim_companies c ON c.ticker = mw.ticker
WHERE mw.rn_desc = 1;


-- ----------------------------------------------------------------------------
-- 视图 3：Tab 3 · 长期复利沙盘选股种子表 (vw_tab3_compounder_seed)
-- 为入库每家公司提供 5-10 年复利推演的真实历史起点（增长率、年均缩股率、估值倍数与股息率）
-- ----------------------------------------------------------------------------
DROP VIEW IF EXISTS vw_tab3_compounder_seed;
CREATE VIEW vw_tab3_compounder_seed AS
WITH span AS (
    SELECT
        f.ticker,
        f.fiscal_year,
        f.revenue_usd_mn,
        f.net_income_usd_mn,
        f.fcf_usd_mn,
        f.diluted_shares_mn,
        ROW_NUMBER() OVER (PARTITION BY f.ticker ORDER BY f.fiscal_year DESC) AS rn_desc,
        COUNT(*) OVER (PARTITION BY f.ticker) AS n_years,
        FIRST_VALUE(f.revenue_usd_mn) OVER (PARTITION BY f.ticker ORDER BY f.fiscal_year ASC) AS rev_start,
        FIRST_VALUE(f.diluted_shares_mn) OVER (PARTITION BY f.ticker ORDER BY f.fiscal_year ASC) AS shares_start
    FROM fact_annual_financials f
)
SELECT
    c.ticker,
    c.name_zh,
    c.name_en,
    c.market,
    c.sector_code,
    c.accounting_regime,
    c.has_deep_dive,
    c.deep_dive_url,
    c.trading_currency,
    s.fiscal_year AS base_fiscal_year,
    s.n_years,
    ROUND(s.net_income_usd_mn, 1) AS base_net_income_usd_mn,
    ROUND(COALESCE(s.fcf_usd_mn, s.net_income_usd_mn), 1) AS base_compounding_profit_usd_mn,
    ROUND(s.diluted_shares_mn, 2) AS base_shares_mn,
    CASE
        WHEN s.n_years > 1 AND s.rev_start > 0 AND s.revenue_usd_mn > 0
        THEN ROUND((POWER(s.revenue_usd_mn / s.rev_start, 1.0 / (s.n_years - 1)) - 1.0) * 100.0, 2)
        ELSE NULL
    END AS hist_revenue_cagr_pct,
    CASE
        WHEN s.n_years > 1 AND s.shares_start > 0 AND s.diluted_shares_mn > 0
        THEN ROUND((1.0 - POWER(s.diluted_shares_mn / s.shares_start, 1.0 / (s.n_years - 1))) * 100.0, 2)
        ELSE NULL
    END AS hist_annual_buyback_shrink_pct,
    mv.share_price,
    mv.market_cap_usd_mn,
    ROUND(COALESCE(mv.pe_ttm, CASE WHEN s.net_income_usd_mn > 0 THEN mv.market_cap_usd_mn / s.net_income_usd_mn ELSE NULL END), 1) AS reference_multiple_pe,
    ROUND(mv.dividend_yield_pct, 2) AS dividend_yield_pct
FROM span s
JOIN dim_companies c ON c.ticker = s.ticker
LEFT JOIN market_valuation_snapshots mv ON mv.ticker = s.ticker
WHERE s.rn_desc = 1;
