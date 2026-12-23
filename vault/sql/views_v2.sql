-- ============================================================================
-- HKYHUGH · /vault/ v2.0
-- 四轨窗口分析视图：盈利质量、财务健康、资本配置与长期复利种子
-- 所有视图均输出 track、sub_regime、trust_tier、indices_json、index_status。
-- ============================================================================

-- ----------------------------------------------------------------------------
-- 视图 1：同业盈利能力与现金质量排行
-- 最新财年按公司隔离，利润排名同时提供全局、行业与轨道三个比较范围。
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
    c.track,
    c.sub_regime,
    c.trust_tier,
    c.indices_json,
    c.index_status,
    c.has_deep_dive,
    c.deep_dive_url,
    c.batch_tier,
    c.data_source,
    lf.fiscal_year AS latest_fiscal_year,
    ROUND(lf.revenue_usd_mn, 1) AS revenue_usd_mn,
    ROUND(lf.revenue_native_mn, 1) AS revenue_native_mn,
    ROUND(lf.net_income_usd_mn, 1) AS net_income_usd_mn,
    ROUND(lf.net_income_native_mn, 1) AS net_income_native_mn,
    ROUND(lf.gross_margin_pct, 1) AS gross_margin_pct,
    ROUND(lf.operating_margin_pct, 1) AS operating_margin_pct,
    ROUND(lf.net_margin_pct, 1) AS net_margin_pct,
    ROUND(
        CASE
            WHEN c.track = 'REIT' THEN
                CASE
                    WHEN lf.total_assets_usd_mn > 0 AND lf.ocf_usd_mn IS NOT NULL
                    THEN lf.ocf_usd_mn / lf.total_assets_usd_mn * 100.0
                    ELSE NULL
                END
            ELSE COALESCE(lf.roic_pct, lf.roe_pct)
        END,
        1
    ) AS core_return_pct,
    ROUND(lf.ocf_to_ni_ratio, 2) AS ocf_to_ni_ratio,
    CASE
        WHEN c.track = 'FINANCIAL' THEN 'FINANCIAL_REGIME'
        WHEN c.track = 'REIT' THEN 'REIT_REGIME'
        WHEN c.track = 'UTILITY' THEN 'UTILITY_REGIME'
        WHEN lf.net_income_usd_mn <= 0 THEN 'LOSS_MAKING'
        WHEN lf.ocf_to_ni_ratio IS NULL THEN 'INSUFFICIENT_DATA'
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
    RANK() OVER (
        PARTITION BY c.track
        ORDER BY lf.net_income_usd_mn DESC
    ) AS track_profit_rank,
    ROUND(
        PERCENT_RANK() OVER (ORDER BY lf.net_income_usd_mn ASC) * 100.0,
        1
    ) AS profit_percentile
FROM latest_filing lf
JOIN dim_companies c ON c.ticker = lf.ticker
WHERE lf.rn_latest = 1;


-- ----------------------------------------------------------------------------
-- 视图 2：多年财务健康与资本配置
-- FIRST_VALUE 建立最早财年基准，LAG 提供逐年健康度及股数对照；
-- 复利筛选仅对 GENERAL 强制净现金条件，避免特殊行业口径造成误判。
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
        f.ocf_to_ni_ratio,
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
        LAG(f.diluted_shares_mn, 1) OVER w_asc AS prev1_shares_mn,
        AVG(
            CASE
                WHEN dc.track = 'REIT' THEN
                    CASE
                        WHEN f.total_assets_usd_mn > 0 AND f.ocf_usd_mn IS NOT NULL
                        THEN f.ocf_usd_mn / f.total_assets_usd_mn * 100.0
                        ELSE NULL
                    END
                ELSE COALESCE(f.roic_pct, f.roe_pct)
            END
        ) OVER (
            PARTITION BY f.ticker ORDER BY f.fiscal_year DESC
            ROWS BETWEEN CURRENT ROW AND 2 FOLLOWING
        ) AS avg_core_return_pct,
        SUM(f.dividends_paid_native_mn) OVER w_full AS cum_dividends_native_mn,
        SUM(f.buybacks_native_mn) OVER w_full AS cum_buybacks_native_mn,
        SUM(f.dividends_paid_usd_mn) OVER w_full AS cum_dividends_usd_mn,
        SUM(f.buybacks_usd_mn) OVER w_full AS cum_buybacks_usd_mn,
        SUM(f.net_income_usd_mn) OVER w_full AS cum_net_income_usd_mn
    FROM fact_annual_financials f
    JOIN dim_companies dc ON dc.ticker = f.ticker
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
    c.track,
    c.sub_regime,
    c.trust_tier,
    c.indices_json,
    c.index_status,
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
        THEN ROUND(
            (mw.diluted_shares_mn - mw.start_shares_mn)
            / mw.start_shares_mn * 100.0,
            2
        )
        ELSE NULL
    END AS share_count_change_pct,
    CASE
        WHEN mw.prev1_shares_mn > 0 AND mw.diluted_shares_mn > 0
        THEN ROUND(
            (mw.diluted_shares_mn - mw.prev1_shares_mn)
            / mw.prev1_shares_mn * 100.0,
            2
        )
        ELSE NULL
    END AS share_count_change_yoy_pct,
    ROUND(mw.cum_dividends_usd_mn + mw.cum_buybacks_usd_mn, 1)
        AS cum_capital_return_usd_mn,
    ROUND(mw.cum_dividends_native_mn + mw.cum_buybacks_native_mn, 1)
        AS cum_capital_return_native_mn,
    CASE
        WHEN mw.cum_net_income_usd_mn > 0
        THEN ROUND(
            (mw.cum_dividends_usd_mn + mw.cum_buybacks_usd_mn)
            / mw.cum_net_income_usd_mn * 100.0,
            1
        )
        ELSE NULL
    END AS capital_return_to_ni_pct,
    CASE
        WHEN c.track = 'FINANCIAL' THEN 'FINANCIAL_REGIME'
        WHEN c.track = 'REIT' THEN 'REIT_REGIME'
        WHEN c.track = 'UTILITY' THEN 'UTILITY_REGIME'
        WHEN mw.net_income_usd_mn <= 0 THEN 'LOSS_MAKING'
        WHEN mw.ocf_to_ni_ratio IS NULL THEN 'INSUFFICIENT_DATA'
        WHEN mw.ocf_to_ni_ratio >= 1.10 THEN 'CASH_COW'
        WHEN mw.ocf_to_ni_ratio >= 0.85 THEN 'SOLID'
        ELSE 'ACCRUAL_WATCH'
    END AS cash_quality_tier,
    CASE
        WHEN mw.health_score >= 72.0
         AND COALESCE(mw.avg_core_return_pct, 0) >= 12.0
         AND (
             c.track != 'GENERAL'
             OR COALESCE(mw.net_cash_usd_mn, -1) >= 0
         )
         AND mw.start_shares_mn > 0
         AND mw.diluted_shares_mn > 0
         AND (
             (mw.diluted_shares_mn - mw.start_shares_mn)
             / mw.start_shares_mn * 100.0
         ) <= 0.8
        THEN 1
        ELSE 0
    END AS is_buffett_compounder,
    RANK() OVER (
        ORDER BY mw.health_score DESC, mw.avg_core_return_pct DESC
    ) AS global_health_rank,
    RANK() OVER (
        PARTITION BY c.sector_code
        ORDER BY mw.health_score DESC, mw.avg_core_return_pct DESC
    ) AS sector_health_rank,
    RANK() OVER (
        PARTITION BY c.track
        ORDER BY mw.health_score DESC, mw.avg_core_return_pct DESC
    ) AS track_health_rank,
    ROUND(
        PERCENT_RANK() OVER (ORDER BY mw.health_score ASC) * 100.0,
        1
    ) AS health_percentile
FROM multiyear_window mw
JOIN dim_companies c ON c.ticker = mw.ticker
WHERE mw.rn_desc = 1;


-- ----------------------------------------------------------------------------
-- 视图 3：长期复利分析种子表
-- 以最早及最新完整财年计算历史营收复合增速和年均股数缩减率；
-- 金融机构缺少可比自由现金流时以净利润作为复利分析起点。
-- ----------------------------------------------------------------------------
DROP VIEW IF EXISTS vw_tab3_compounder_seed;
CREATE VIEW vw_tab3_compounder_seed AS
WITH span AS (
    SELECT
        f.ticker,
        f.fiscal_year,
        f.revenue_usd_mn,
        f.net_income_usd_mn,
        f.ocf_to_ni_ratio,
        f.fcf_usd_mn,
        f.diluted_shares_mn,
        ROW_NUMBER() OVER (
            PARTITION BY f.ticker ORDER BY f.fiscal_year DESC
        ) AS rn_desc,
        COUNT(*) OVER (
            PARTITION BY f.ticker
        ) AS n_years,
        FIRST_VALUE(f.revenue_usd_mn) OVER (
            PARTITION BY f.ticker ORDER BY f.fiscal_year ASC
        ) AS rev_start,
        FIRST_VALUE(f.diluted_shares_mn) OVER (
            PARTITION BY f.ticker ORDER BY f.fiscal_year ASC
        ) AS shares_start
    FROM fact_annual_financials f
)
SELECT
    c.ticker,
    c.name_zh,
    c.name_en,
    c.market,
    c.sector_code,
    c.accounting_regime,
    c.track,
    c.sub_regime,
    c.trust_tier,
    c.indices_json,
    c.index_status,
    c.has_deep_dive,
    c.deep_dive_url,
    c.trading_currency,
    s.fiscal_year AS base_fiscal_year,
    s.n_years,
    ROUND(s.net_income_usd_mn, 1) AS base_net_income_usd_mn,
    ROUND(COALESCE(s.fcf_usd_mn, s.net_income_usd_mn), 1)
        AS base_compounding_profit_usd_mn,
    ROUND(s.diluted_shares_mn, 2) AS base_shares_mn,
    CASE
        WHEN s.n_years > 1 AND s.rev_start > 0 AND s.revenue_usd_mn > 0
        THEN ROUND(
            (POWER(s.revenue_usd_mn / s.rev_start, 1.0 / (s.n_years - 1)) - 1.0)
            * 100.0,
            2
        )
        ELSE NULL
    END AS hist_revenue_cagr_pct,
    CASE
        WHEN s.n_years > 1 AND s.shares_start > 0 AND s.diluted_shares_mn > 0
        THEN ROUND(
            (1.0 - POWER(
                s.diluted_shares_mn / s.shares_start,
                1.0 / (s.n_years - 1)
            )) * 100.0,
            2
        )
        ELSE NULL
    END AS hist_annual_buyback_shrink_pct,
    CASE
        WHEN c.track = 'FINANCIAL' THEN 'FINANCIAL_REGIME'
        WHEN c.track = 'REIT' THEN 'REIT_REGIME'
        WHEN c.track = 'UTILITY' THEN 'UTILITY_REGIME'
        WHEN s.net_income_usd_mn <= 0 THEN 'LOSS_MAKING'
        WHEN s.ocf_to_ni_ratio IS NULL THEN 'INSUFFICIENT_DATA'
        WHEN s.ocf_to_ni_ratio >= 1.10 THEN 'CASH_COW'
        WHEN s.ocf_to_ni_ratio >= 0.85 THEN 'SOLID'
        ELSE 'ACCRUAL_WATCH'
    END AS cash_quality_tier,
    RANK() OVER (
        ORDER BY COALESCE(s.fcf_usd_mn, s.net_income_usd_mn) DESC
    ) AS global_compounding_profit_rank,
    RANK() OVER (
        PARTITION BY c.track
        ORDER BY COALESCE(s.fcf_usd_mn, s.net_income_usd_mn) DESC
    ) AS track_compounding_profit_rank,
    ROUND(
        PERCENT_RANK() OVER (
            ORDER BY COALESCE(s.fcf_usd_mn, s.net_income_usd_mn) ASC
        ) * 100.0,
        1
    ) AS compounding_profit_percentile,
    mv.share_price,
    mv.market_cap_usd_mn,
    ROUND(
        COALESCE(
            mv.pe_ttm,
            CASE
                WHEN s.net_income_usd_mn > 0
                THEN mv.market_cap_usd_mn / s.net_income_usd_mn
                ELSE NULL
            END
        ),
        1
    ) AS reference_multiple_pe,
    ROUND(mv.dividend_yield_pct, 2) AS dividend_yield_pct
FROM span s
JOIN dim_companies c ON c.ticker = s.ticker
LEFT JOIN market_valuation_snapshots mv ON mv.ticker = s.ticker
WHERE s.rn_desc = 1;
