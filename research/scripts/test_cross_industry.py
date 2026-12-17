#!/usr/bin/env python3
"""跨行业工作台集成体检：验证多公司契约、科目双语标签覆盖度、market-pulse 兼容性与银行/寿险专有估值公式。"""

from __future__ import annotations

import json
import math
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
COMPANIES_INDEX = ROOT / "data" / "companies.json"
WORKBENCH_JS = ROOT / "assets" / "js" / "ui" / "workbench.js"


def run_residual_income_reference(
    *,
    base_book_value: float,
    base_roe_pct: float,
    roe_target_pct: float,
    cost_of_equity_pct: float,
    payout_ratio_pct: float,
    terminal_growth_pct: float,
    projection_years: int,
    diluted_shares_million: float,
    fx_rate: float = 1.0,
) -> dict:
    ke = cost_of_equity_pct / 100
    payout = payout_ratio_pct / 100
    g = terminal_growth_pct / 100
    if ke <= g:
        raise ValueError("INVALID_TERMINAL_SPREAD")
    opening_bv = base_book_value
    explicit_pv = 0.0
    closing_bv = opening_bv
    for year in range(1, projection_years + 1):
        roe_pct = base_roe_pct + (roe_target_pct - base_roe_pct) * (year / projection_years)
        roe = roe_pct / 100
        ni = opening_bv * roe
        div = max(0.0, ni * payout)
        closing_bv = opening_bv + (ni - div)
        ri = ni - opening_bv * ke
        explicit_pv += ri / ((1 + ke) ** year)
        opening_bv = closing_bv
    tv = ((roe_target_pct / 100 - ke) * closing_bv) / (ke - g)
    pv_tv = tv / ((1 + ke) ** projection_years)
    equity_value = max(0.0, base_book_value + explicit_pv + pv_tv)
    return {
        "equityValue": equity_value,
        "perShare": (equity_value / diluted_shares_million) * fx_rate,
        "impliedPb": equity_value / base_book_value,
    }


def run_appraisal_value_reference(
    *,
    base_embedded_value: float,
    base_vonb: float,
    ev_multiplier_pct: float,
    vonb_growth_5yr_pct: float,
    risk_discount_rate_pct: float,
    terminal_growth_pct: float,
    projection_years: int,
    nbv_horizon_years: int,
    diluted_shares_million: float,
    fx_rate: float = 1.0,
) -> dict:
    ke = risk_discount_rate_pct / 100
    current_vonb = base_vonb
    pv_nbv = 0.0
    for year in range(1, nbv_horizon_years + 1):
        g_pct = vonb_growth_5yr_pct if year <= projection_years else terminal_growth_pct
        current_vonb *= 1 + g_pct / 100
        pv_nbv += current_vonb / ((1 + ke) ** year)
    adjusted_ev = base_embedded_value * (ev_multiplier_pct / 100)
    equity_value = max(0.0, adjusted_ev + pv_nbv)
    return {
        "adjustedEmbeddedValue": adjusted_ev,
        "pvNewBusiness": pv_nbv,
        "equityValue": equity_value,
        "perShare": (equity_value / diluted_shares_million) * fx_rate,
        "impliedPev": equity_value / base_embedded_value,
        "impliedNbvMultiple": pv_nbv / base_vonb,
    }


class CrossIndustryWorkbenchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.index = json.loads(COMPANIES_INDEX.read_text(encoding="utf-8"))
        wb_source = WORKBENCH_JS.read_text(encoding="utf-8")
        block_match = re.search(r"const fieldLabels = \{(.*?)\n\};", wb_source, re.S)
        assert block_match, "Cannot find fieldLabels in workbench.js"
        cls.defined_labels = set(re.findall(r"(?m)^\s*([A-Za-z0-9_]+)\s*:", block_match.group(1)))

    def test_live_companies_pass_market_pulse_and_field_label_contracts(self) -> None:
        live = [c for c in self.index["companies"] if c["status"] == "live"]
        self.assertGreaterEqual(len(live), 2, "At least Pop Mart and Apple must be live")
        for entry in live:
            ticker = entry["ticker"]
            rel_path = entry["dataPath"].replace("../", "")
            data_path = ROOT / rel_path
            self.assertTrue(data_path.is_file(), f"{ticker} dataPath missing: {data_path}")
            data = json.loads(data_path.read_text(encoding="utf-8"))

            meta = data["meta"]
            self.assertEqual(meta["ticker"], ticker)
            self.assertGreater(meta["fxRateRmbToHkd"], 0)
            self.assertGreater(meta["latestMarketSnapshot"]["dilutedSharesMillion"], 0)
            self.assertGreater(meta["latestMarketSnapshot"]["referenceSharePriceHkd"], 0)

            hist = data["historicalFinancials"]
            custom_labels = set((hist.get("customFieldLabels") or {}).keys())
            known = self.defined_labels | custom_labels

            # 验证三表、KPI 与排雷 metrics 的所有字段均有双语标签，绝不在界面裸露英文键名
            for section in ("incomeStatement", "balanceSheet", "cashFlow", "operationalKPIs"):
                for key in (hist.get(section) or {}).keys():
                    self.assertIn(
                        key,
                        known,
                        f"{ticker} {section}.{key} missing bilingual label in workbench.js or customFieldLabels",
                    )

            for check in data.get("forensicChecks", []):
                for key in (check.get("metrics") or {}).keys():
                    self.assertIn(
                        key,
                        known,
                        f"{ticker} forensicChecks[{check['id']}].metrics.{key} missing bilingual label",
                    )

            for cite_key in (data.get("citations") or {}).keys():
                self.assertIn(
                    cite_key,
                    known,
                    f"{ticker} citations.{cite_key} missing bilingual label in workbench.js or customFieldLabels",
                )

            # 验证首页 market-pulse.js 只读算账契约（无论企业 DCF 还是银行 Residual Income 均须满足！）
            last_idx = len(meta["fiscalYears"]) - 1
            bs = hist["balanceSheet"]
            for bridge_key in (
                "cashAndEquivalents",
                "termDepositsAndShortTermInvestments",
                "bankBorrowingsTotal",
                "leaseLiabilitiesTotal_IFRS16",
            ):
                val = bs[bridge_key][last_idx]
                self.assertIsInstance(val, (int, float))
                self.assertTrue(math.isfinite(val), f"{ticker} {bridge_key} must be finite")
            self.assertTrue(math.isfinite(hist["incomeStatement"]["revenueTotal"][last_idx]))
            self.assertTrue(math.isfinite(hist["incomeStatement"]["operatingMarginPct"][last_idx]))

            if data["dcfAssumptionsBase"].get("valuationModel") == "residual_income":
                ri = data["dcfAssumptionsBase"]
                res = run_residual_income_reference(
                    base_book_value=ri["baseBookValue"],
                    base_roe_pct=ri["baseRoePct"],
                    roe_target_pct=ri["roeTargetPct"],
                    cost_of_equity_pct=ri["costOfEquityPct"],
                    payout_ratio_pct=ri["payoutRatioPct"],
                    terminal_growth_pct=ri["terminalGrowthPct"],
                    projection_years=ri["projectionYears"],
                    diluted_shares_million=meta["latestMarketSnapshot"]["dilutedSharesMillion"],
                    fx_rate=meta["fxRateRmbToHkd"],
                )
                self.assertGreater(res["perShare"], 0)
                self.assertGreater(res["impliedPb"], 0)
            elif data["dcfAssumptionsBase"].get("valuationModel") == "appraisal_value":
                av = data["dcfAssumptionsBase"]
                res = run_appraisal_value_reference(
                    base_embedded_value=av["baseEmbeddedValue"],
                    base_vonb=av["baseVonb"],
                    ev_multiplier_pct=av["evMultiplierPct"],
                    vonb_growth_5yr_pct=av["vonbGrowth5YrPct"],
                    risk_discount_rate_pct=av["riskDiscountRatePct"],
                    terminal_growth_pct=av["terminalGrowthPct"],
                    projection_years=av["projectionYears"],
                    nbv_horizon_years=av["nbvHorizonYears"],
                    diluted_shares_million=meta["latestMarketSnapshot"]["dilutedSharesMillion"],
                    fx_rate=meta["fxRateRmbToHkd"],
                )
                self.assertGreater(res["perShare"], 0)
                self.assertGreater(res["impliedPev"], 0)
                self.assertGreater(res["impliedNbvMultiple"], 0)

    def test_bank_residual_income_gordon_pb_identity(self) -> None:
        # 稳态检验 1：ROE = 15%, Ke = 10%, payout = 80% => g = 15% * 20% = 3%
        # 无论显性预测期是 3 年、5 年还是 10 年，P/B 必须严格等于 (15 - 3) / (10 - 3) = 12/7 = 1.7142857x
        for years in (3, 5, 10):
            res = run_residual_income_reference(
                base_book_value=1000.0,
                base_roe_pct=15.0,
                roe_target_pct=15.0,
                cost_of_equity_pct=10.0,
                payout_ratio_pct=80.0,
                terminal_growth_pct=3.0,
                projection_years=years,
                diluted_shares_million=100.0,
            )
            self.assertAlmostEqual(res["impliedPb"], 12.0 / 7.0, places=9)
            self.assertAlmostEqual(res["perShare"], 10.0 * (12.0 / 7.0), places=9)

        # 稳态检验 2（破净银行）：ROE = 8%, Ke = 11%, payout = 75% => g = 2%
        # 合理 P/B = (8 - 2) / (11 - 2) = 6/9 = 0.6667x (< 1.0x 破净)
        res_discount = run_residual_income_reference(
            base_book_value=2000.0,
            base_roe_pct=8.0,
            roe_target_pct=8.0,
            cost_of_equity_pct=11.0,
            payout_ratio_pct=75.0,
            terminal_growth_pct=2.0,
            projection_years=5,
            diluted_shares_million=200.0,
        )
        self.assertAlmostEqual(res_discount["impliedPb"], 2.0 / 3.0, places=9)
        self.assertLess(res_discount["impliedPb"], 1.0)

    def test_insurance_appraisal_value_identities(self) -> None:
        # 恒等式 1：当 5 年及衰减期增速全部等于折现率 Ke（g = Ke = 10%），每期 VONB_t / (1+Ke)^t 恒等于 VONB_0，
        # 因此 H = 10 年的新业务价值现值严格等于 10.0 * VONB_0（隐含 NBV 倍数恒为 10.0x）。
        res_exact = run_appraisal_value_reference(
            base_embedded_value=50000.0,
            base_vonb=5000.0,
            ev_multiplier_pct=100.0,
            vonb_growth_5yr_pct=10.0,
            risk_discount_rate_pct=10.0,
            terminal_growth_pct=10.0,
            projection_years=5,
            nbv_horizon_years=10,
            diluted_shares_million=1000.0,
        )
        self.assertAlmostEqual(res_exact["impliedNbvMultiple"], 10.0, places=9)
        self.assertAlmostEqual(res_exact["impliedPev"], 2.0, places=9)
        self.assertAlmostEqual(res_exact["perShare"], 100.0, places=9)

        # 恒等式 2：下调存量 EV 系数至 80% 时，reported P/EV 必须单调下降（不可反向升高）
        res_haircut = run_appraisal_value_reference(
            base_embedded_value=50000.0,
            base_vonb=5000.0,
            ev_multiplier_pct=80.0,
            vonb_growth_5yr_pct=10.0,
            risk_discount_rate_pct=10.0,
            terminal_growth_pct=10.0,
            projection_years=5,
            nbv_horizon_years=10,
            diluted_shares_million=1000.0,
        )
        self.assertAlmostEqual(res_haircut["impliedPev"], 1.8, places=9)
        self.assertLess(res_haircut["impliedPev"], res_exact["impliedPev"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
