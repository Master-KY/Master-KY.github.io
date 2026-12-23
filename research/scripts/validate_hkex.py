"""HKEX 0388.HK Schema v2.0, accounting and valuation validator.

Run from the workspace root:
    python research/scripts/validate_hkex.py

Standard library only: json, math, re, unittest and pathlib.
"""

import json
import math
import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
DATA_PATH = ROOT / "data" / "companies" / "0388.HK.json"
REPORT_PATH = ROOT / "research" / "raw-notes" / "hkex_exchange_and_audit_report.md"
YEARS = ["FY2023", "FY2024", "FY2025"]
TABLES = ["incomeStatement", "balanceSheet", "cashFlow", "operationalKPIs"]
BANNED_WORDS = ["大白话", "人话", "兜里", "脑洞", "Cool Stuff", "lorem ipsum", "placeholder", "待补", "待填"]
TRACKING_PARAMETERS = re.compile(r"[?&](?:utm_[^=&]+|gclid|fbclid|mc_cid|mc_eid)=", re.IGNORECASE)


def bilingual(zh, en):
    return {"zh": zh, "en": en}


def close(actual, expected, tolerance=1e-7):
    return math.isclose(actual, expected, rel_tol=tolerance, abs_tol=tolerance)


def first_sentence(text, language):
    if language == "zh":
        return re.split(r"[。！？]", text, maxsplit=1)[0]
    return re.split(r"(?<=[.!?])\s+", text, maxsplit=1)[0]


def run_fcff(base_revenue, base_margin, assumptions, net_cash, shares):
    growth = assumptions["revenueCagr5YrBasePct"] / 100
    tax_rate = assumptions["effectiveTaxRatePct"] / 100
    capex_rate = assumptions["capexPctOfRevenue"] / 100
    da_rate = assumptions["daPctOfRevenue"] / 100
    nwc_rate = assumptions["nwcChangePctOfRevenueDelta"] / 100
    wacc = assumptions["waccBasePct"] / 100
    terminal_growth = assumptions["terminalGrowthPct"] / 100
    years = assumptions["projectionYears"]
    yearly = []
    previous_revenue = base_revenue
    explicit_pv = 0.0
    for year in range(1, years + 1):
        revenue = base_revenue * (1 + growth) ** year
        margin = base_margin + (assumptions["ebitMarginTargetPct"] - base_margin) * year / years
        ebit = revenue * margin / 100
        nopat = ebit * (1 - tax_rate)
        da = revenue * da_rate
        capex = revenue * capex_rate
        nwc_change = (revenue - previous_revenue) * nwc_rate
        fcff = nopat + da - capex - nwc_change
        discount_factor = 1 / (1 + wacc) ** year
        pv_fcff = fcff * discount_factor
        yearly.append({
            "year": year,
            "revenue": revenue,
            "ebitMarginPct": margin,
            "ebit": ebit,
            "nopat": nopat,
            "da": da,
            "capex": capex,
            "nwcChange": nwc_change,
            "fcff": fcff,
            "discountFactor": discount_factor,
            "pvFcff": pv_fcff,
        })
        explicit_pv += pv_fcff
        previous_revenue = revenue
    last = yearly[-1]
    terminal_value = last["fcff"] * (1 + terminal_growth) / (wacc - terminal_growth)
    pv_terminal = terminal_value * last["discountFactor"]
    enterprise_value = explicit_pv + pv_terminal
    equity_value = enterprise_value + net_cash
    return {
        "discountConvention": "year_end",
        "yearlyProjection": yearly,
        "explicitPeriodPv": explicit_pv,
        "terminalValue": terminal_value,
        "pvTerminalValue": pv_terminal,
        "enterpriseValue": enterprise_value,
        "netCash": net_cash,
        "equityValue": equity_value,
        "perShareHkd": equity_value / shares,
        "terminalValuePct": pv_terminal / enterprise_value * 100,
        "sharesMillion": shares,
    }


class HKEXDataPackageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with DATA_PATH.open("r", encoding="utf-8") as handle:
            cls.data = json.load(handle)
        cls.historical = cls.data["historicalFinancials"]
        cls.income = cls.historical["incomeStatement"]
        cls.balance = cls.historical["balanceSheet"]
        cls.cash = cls.historical["cashFlow"]
        cls.kpis = cls.historical["operationalKPIs"]

    def assert_close(self, actual, expected, message="", tolerance=1e-7):
        self.assertTrue(close(actual, expected, tolerance), f"{message}: {actual} != {expected}")

    def assert_bilingual(self, value, path):
        self.assertIsInstance(value, dict, path)
        self.assertEqual(set(value), {"zh", "en"}, path)
        for language in ("zh", "en"):
            self.assertIsInstance(value[language], str, f"{path}.{language}")
            self.assertTrue(value[language].strip(), f"{path}.{language}")

    def walk(self, value, path="$"):
        if isinstance(value, dict):
            if "zh" in value or "en" in value or "tc" in value:
                self.assert_bilingual(value, path)
            for key, child in value.items():
                self.assertNotEqual(key, "tc", path)
                self.walk(child, f"{path}.{key}")
        elif isinstance(value, list):
            for index, child in enumerate(value):
                self.walk(child, f"{path}[{index}]")
        elif isinstance(value, str):
            for word in BANNED_WORDS:
                self.assertNotIn(word, value, path)
            self.assertIsNone(TRACKING_PARAMETERS.search(value), path)

    def test_01_schema_bilingual_text_and_sources(self):
        self.walk(self.data)
        meta = self.data["meta"]
        self.assertEqual(meta["schemaVersion"], "2.0")
        self.assertEqual(meta["ticker"], "0388.HK")
        self.assertEqual(meta["accountingStandard"], "HKFRS")
        self.assertEqual(meta["reportingCurrency"], "HKD")
        self.assertEqual(meta["tradingCurrency"], "HKD")
        self.assertEqual(meta["unit"], "HKD_Million")
        self.assertEqual(meta["fxRateRmbToHkd"], 1.0)
        self.assertEqual(meta["fiscalYears"], YEARS)
        self.assertTrue(REPORT_PATH.is_file())
        for source in self.data["evidenceSources"]:
            self.assert_bilingual(source["title"], "evidenceSources.title")
            self.assert_bilingual(source["scope"], "evidenceSources.scope")
            self.assertRegex(source["url"], r"^https://")
            self.assertIsNone(TRACKING_PARAMETERS.search(source["url"]))
        self.assertTrue(DATA_PATH.stat().st_size > 1000)

    def test_02_gallery_and_overview_contract(self):
        gallery = self.data["meta"]["gallerySummary"]
        self.assertLessEqual(len(gallery["heroMetric"]), 8)
        limits = {
            "heroMetricLabel": (10, 24),
            "shortHook": (28, 68),
            "specimenMetric": (12, 24),
            "specimenSub": (22, 52),
        }
        for field, (zh_limit, en_limit) in limits.items():
            self.assertLessEqual(len(gallery[field]["zh"]), zh_limit, field)
            self.assertLessEqual(len(gallery[field]["en"]), en_limit, field)
        cards = self.data["meta"]["overviewKpis"]
        self.assertEqual(len(cards), 4)
        for card in cards:
            self.assertLessEqual(len(card["displayValue"]), 12)
            self.assertIsInstance(card["displayValue"], str)
            for field in ("label", "note", "source"):
                self.assert_bilingual(card[field], f"overviewKpis.{field}")
        counts = {status: 0 for status in ("green", "yellow", "red")}
        for check in self.data["forensicChecks"]:
            counts[check["status"]] += 1
        for count in counts.values():
            self.assertIn(str(count), gallery["specimenSub"]["zh"])
            self.assertIn(str(count), gallery["specimenSub"]["en"])

    def test_03_three_year_arrays_order_and_labels(self):
        labels = self.historical["customFieldLabels"]
        for table in TABLES:
            block = self.historical[table]
            order = self.historical["statementOrder"][table]
            self.assertEqual(len(order), len(set(order)))
            self.assertEqual(set(order), set(block), table)
            for field, values in block.items():
                self.assertIsInstance(values, list, f"{table}.{field}")
                self.assertEqual(len(values), 3, f"{table}.{field}")
                self.assertTrue(all(isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) for v in values), field)
                self.assert_bilingual(labels[field], f"customFieldLabels.{field}")
                sources = self.data["fieldSources"][table][field]
                self.assertEqual(len(sources), 3, f"fieldSources.{table}.{field}")
                for source in sources:
                    self.assert_bilingual(source, f"fieldSources.{table}.{field}")
                    self.assertIn("Annual Report", source["en"])
                    self.assertRegex(source["en"], r"(?:page|p{1,2}\.)\s*\d")
        for check in self.data["forensicChecks"]:
            for field in check["metrics"]:
                self.assert_bilingual(labels[field], f"customFieldLabels.{field}")
        for field in self.data["citations"]:
            self.assert_bilingual(labels[field], f"customFieldLabels.{field}")

    def test_04_income_statement_identities(self):
        segment_fields = [
            "revenueCashSegment", "revenueDerivativesSegment", "revenueCommoditiesSegment",
            "revenueDataAndConnectivitySegment", "revenueCorporateItems",
        ]
        for i in range(3):
            self.assert_close(sum(self.income[f][i] for f in segment_fields), self.income["revenueTotal"][i], "segment revenue")
            self.assert_close(self.income["feeBasedCoreRevenue"][i] + self.income["marginAndClearingFundsNii"][i], self.income["coreBusinessRevenue"][i], "core revenue")
            self.assert_close(self.income["revenueTotal"][i] - self.income["transactionRelatedExpenses"][i] - self.income["operatingExpensesExDa"][i], self.income["ebitda"][i], "EBITDA")
            self.assert_close(self.income["ebitda"][i] - self.income["depreciationAndAmortization"][i], self.income["operatingProfitEBIT"][i], "EBIT")
            self.assert_close(self.income["operatingProfitEBIT"][i] - self.income["financeCosts"][i] + self.income["shareOfProfitsJVs"][i], self.income["profitBeforeTax"][i], "PBT")
            self.assert_close(self.income["profitBeforeTax"][i] - self.income["incomeTaxExpense"][i], self.income["netProfitConsolidated"][i], "net profit")
            self.assert_close(self.income["netProfitConsolidated"][i] - self.income["nonControllingInterestsProfit"][i], self.income["netProfitIFRS"][i], "attributable profit")
            self.assert_close(self.income["operatingProfitEBIT"][i] / self.income["revenueTotal"][i] * 100, self.income["operatingMarginPct"][i], "EBIT margin")
            official_margin = self.income["ebitda"][i] / (self.income["revenueTotal"][i] - self.income["transactionRelatedExpenses"][i]) * 100
            self.assertLessEqual(abs(round(official_margin) - self.income["ebitdaMarginPct"][i]), 0.01)
        self.assert_close(sum(item["value"] for item in self.historical["revenueMix"]), self.income["revenueTotal"][2], "revenue mix")

    def test_05_balance_sheet_and_corporate_funds_isolation(self):
        b = self.balance
        for i in range(3):
            self.assert_close(b["totalLiabilities"][i] + b["totalEquity"][i], b["totalAssets"][i], "balance sheet")
            liquid_funds = b["cashAndEquivalents"][i] + b["termDepositsAndShortTermInvestments"][i]
            self.assertLessEqual(liquid_funds, b["corporateFundsTotal"][i] * 1.05)
            self.assertGreater(b["cashAndDepositsTotalConsolidated"][i], b["cashAndEquivalents"][i])
            self.assertEqual(b["bankBorrowingsTotal"][i], 0)
            net_cash = liquid_funds - b["bankBorrowingsTotal"][i] - b["leaseLiabilitiesTotal_IFRS16"][i]
            self.assert_close(net_cash, self.kpis["corporateNetCashHkdMillion"][i], "corporate net cash")
            corporate_bridge = (
                b["cashAndEquivalents"][i] + b["termDepositsAndShortTermInvestments"][i]
                + b["externalPortfolio"][i] + b["unlistedEquitySecurities"][i]
            )
            self.assert_close(corporate_bridge, b["corporateFundsTotal"][i], "Corporate Funds bridge")
            client_related = (
                b["marginAndClearingHouseFundsAssets"][i] + b["derivativeFinancialAssets"][i]
                + b["cashPrepaymentsAndCollateralForAShares"][i]
            )
            self.assert_close(client_related / b["totalAssets"][i] * 100, self.kpis["clientFundsToTotalAssetsPct"][i], "client funds ratio")

    def test_06_cash_flow_roe_payout_and_eps(self):
        opening_equity = self.data["calculationBaselines"]["FY2022"]["attributableEquity"]
        for i in range(3):
            self.assert_close(self.cash["operatingCashFlow_IFRS"][i] - self.cash["capexPPE"][i], self.cash["freeCashFlow"][i], "recurring FCF")
            self.assert_close(self.cash["freeCashFlow"][i] - self.cash["hqPropertyPurchaseOutflow"][i], self.cash["freeCashFlowAfterTotalCashCapex"][i], "FCF after HQ")
            closing_equity = self.balance["attributableEquity"][i]
            roe = self.income["netProfitIFRS"][i] / ((opening_equity + closing_equity) / 2) * 100
            self.assert_close(roe, self.kpis["roePct"][i], "ROE", 1e-5)
            opening_equity = closing_equity
            self.assertEqual(self.kpis["dividendPayoutRatioPct"][i], 90)
            simple_payout = self.cash["dividendsDeclaredToShareholders"][i] / self.income["netProfitIFRS"][i] * 100
            self.assertLessEqual(abs(simple_payout - 90), 1.0)
            eps = self.income["netProfitIFRS"][i] / self.kpis["dilutedSharesMillion"][i]
            self.assertLessEqual(abs(eps - self.kpis["epsDilutedHkd"][i]), 0.011)
            nii_ratio = (self.income["marginAndClearingFundsNii"][i] + self.income["corporateFundsNii"][i]) / self.income["revenueTotal"][i] * 100
            self.assert_close(nii_ratio, self.kpis["totalNiiShareOfRevenuePct"][i], "NII share")
            goodwill_ratio = self.balance["goodwill"][i] / self.balance["attributableEquity"][i] * 100
            self.assert_close(goodwill_ratio, self.kpis["goodwillToEquityPct"][i], "goodwill ratio")
        self.assertEqual(self.data["meta"]["latestMarketSnapshot"]["dilutedSharesMillion"], self.kpis["periodEndSharesMillion"][2])

    def test_07_exchange_funds_and_interest_sensitivity(self):
        block = self.data["exchangeFundsAndMargins"]
        self.assertEqual(block["fiscalYears"], YEARS)
        for pool in ("hkMarginFunds", "hkClearingHouseFunds", "lmeClearMarginFunds", "lmeClearClearingHouseFunds", "total"):
            item = block["pools"][pool]
            for field in ("averageSizeHkdBillion", "netInvestmentIncomeHkdMillion", "annualisedYieldPct"):
                self.assertEqual(len(item[field]), 3)
                self.assertTrue(all(math.isfinite(v) for v in item[field]))
            for i in range(3):
                calculated_yield = item["netInvestmentIncomeHkdMillion"][i] / (item["averageSizeHkdBillion"][i] * 1000) * 100
                self.assertLessEqual(abs(calculated_yield - item["annualisedYieldPct"][i]), 0.011)
        for i in range(3):
            self.assert_close(sum(block["pools"][p]["netInvestmentIncomeHkdMillion"][i] for p in ("hkMarginFunds", "hkClearingHouseFunds", "lmeClearMarginFunds", "lmeClearClearingHouseFunds")), self.income["marginAndClearingFundsNii"][i])
            self.assert_close(sum(block["pools"][p]["averageSizeHkdBillion"][i] for p in ("hkMarginFunds", "hkClearingHouseFunds", "lmeClearMarginFunds", "lmeClearClearingHouseFunds")), self.kpis["avgMarginAndClearingFundsHkdBillion"][i])
        self.assertGreaterEqual(len(block["interestRateSensitivity"]), 2)
        for item in block["interestRateSensitivity"]:
            self.assertIn(item["fiscalYear"], ("FY2023", "FY2024", "FY2025"))
            self.assertIn(item["shockBps"], (25, 50, 75))
            self.assertIn("profit after tax", item["scope"]["en"].lower())

    def test_08_forensic_checks_independent_recalculation(self):
        expected_ids = {
            "exch_balance_sheet_grossup_isolation", "exch_adt_cyclicality_dependence",
            "exch_nii_rate_cycle_exposure", "exch_goodwill_and_lme_overhang",
            "exch_ebitda_margin_operating_leverage", "exch_fcf_dividend_coverage",
        }
        checks = self.data["forensicChecks"]
        self.assertEqual({c["id"] for c in checks}, expected_ids)
        required_keys = {"id", "name", "formula", "direction", "unit", "valuesByYear", "latestValue", "thresholds", "status", "metrics", "calculation", "cpaCommentary", "source"}
        for check in checks:
            self.assertEqual(set(check), required_keys)
            self.assertEqual(check["unit"], "pct")
            self.assertEqual(len(check["valuesByYear"]), 3)
            self.assertEqual(set(check["thresholds"]), {"green", "yellow"})
            m = check["metrics"]
            values = []
            for i in range(3):
                if check["id"] == "exch_balance_sheet_grossup_isolation":
                    numerator = m["marginAndClearingHouseFundsAssets"][i] + m["derivativeFinancialAssets"][i] + m["cashPrepaymentsAndCollateralForAShares"][i]
                    value = numerator / m["totalAssets"][i] * 100
                elif check["id"] == "exch_adt_cyclicality_dependence":
                    value = m["tradingAndClearingFees"][i] / m["revenueTotal"][i] * 100
                elif check["id"] == "exch_nii_rate_cycle_exposure":
                    value = (m["marginAndClearingFundsNii"][i] + m["corporateFundsNii"][i]) / m["revenueTotal"][i] * 100
                elif check["id"] == "exch_goodwill_and_lme_overhang":
                    value = (m["goodwill"][i] + m["otherIntangiblesNet"][i]) / m["attributableEquity"][i] * 100
                elif check["id"] == "exch_ebitda_margin_operating_leverage":
                    value = m["ebitda"][i] / m["revenueTotal"][i] * 100
                else:
                    value = m["freeCashFlow"][i] / m["dividendsPaid"][i] * 100
                values.append(value)
                self.assert_close(value, check["valuesByYear"][i], check["id"], 1e-6)
            self.assert_close(check["latestValue"], values[-1], check["id"])
            if check["direction"] == "lower":
                status = "green" if values[-1] <= check["thresholds"]["green"] else "yellow" if values[-1] <= check["thresholds"]["yellow"] else "red"
            else:
                status = "green" if values[-1] >= check["thresholds"]["green"] else "yellow" if values[-1] >= check["thresholds"]["yellow"] else "red"
            self.assertEqual(status, check["status"])
            self.assert_executive_sentence(check["cpaCommentary"])

    def assert_executive_sentence(self, text):
        zh = first_sentence(text["zh"], "zh")
        en = first_sentence(text["en"], "en")
        self.assertTrue(22 <= len(zh) <= 45, f"Chinese first sentence length {len(zh)}: {zh}")
        words = re.findall(r"[A-Za-z0-9]+(?:[.'%$-][A-Za-z0-9]+)*", en)
        self.assertTrue(15 <= len(words) <= 28, f"English first sentence length {len(words)}: {en}")

    def test_09_behavioral_moat_executive_sentences(self):
        moats = self.data["behavioralMoat"]
        self.assertEqual(len(moats), 3)
        for moat in moats:
            self.assertEqual(set(moat), {"id", "title", "psychologyLogic", "financialImpact", "source"})
            self.assert_executive_sentence(moat["psychologyLogic"])
            self.assert_executive_sentence(moat["financialImpact"])

    def test_10_management_credibility_score(self):
        management = self.data["managementCredibility"]
        promises = management["promises"]
        self.assertTrue(10 <= len(promises) <= 14)
        self.assertEqual(len({p["id"] for p in promises}), len(promises))
        weights = {"exceeded": 100, "met": 100, "partial": 50, "missed": 0, "delayed": 0}
        scored = []
        required = {"id", "dateOrReportMade", "executive", "category", "promiseStatement", "targetPeriod", "targetMetric", "actualResult", "status", "evidenceTier", "sourcePromise", "sourceActual", "verificationNote", "scoringMethod"}
        for promise in promises:
            self.assertTrue(required.issubset(promise))
            self.assertIn(promise["status"], set(weights) | {"ongoing", "pending"})
            self.assertEqual(promise["evidenceTier"], "T1")
            self.assertIn("Annual Report", promise["sourcePromise"]["en"] + promise["sourceActual"]["en"])
            self.assertRegex(promise["sourceActual"]["en"], r"(?:Results|Report|Announcement|Review|release|HKEX|LME)")
            if promise["status"] in weights:
                scored.append(weights[promise["status"]])
        self.assertTrue(scored)
        expected = round(sum(scored) / len(scored), 1)
        self.assert_close(management["overallScorePct"], expected, "management score")

    def test_11_fcff_base_case_and_rationale(self):
        assumptions = self.data["dcfAssumptionsBase"]
        self.assertEqual(assumptions["valuationModel"], "fcff")
        self.assertEqual(assumptions["projectionYears"], 5)
        self.assertTrue(4 <= assumptions["revenueCagr5YrBasePct"] <= 7)
        self.assertTrue(66 <= assumptions["ebitMarginTargetPct"] <= 72)
        self.assertLessEqual(assumptions["ebitMarginTargetPct"], 75)
        self.assertTrue(8.2 <= assumptions["waccBasePct"] <= 9.0)
        self.assertGreater(assumptions["waccBasePct"], assumptions["terminalGrowthPct"])
        shares = self.data["meta"]["latestMarketSnapshot"]["dilutedSharesMillion"]
        expected = run_fcff(self.income["revenueTotal"][2], self.income["operatingMarginPct"][2], assumptions, self.kpis["corporateNetCashHkdMillion"][2], shares)
        actual = self.data["baseCaseValuation"]
        self.assertEqual(actual["discountConvention"], "year_end")
        self.assertEqual(len(actual["yearlyProjection"]), 5)
        for expected_year, actual_year in zip(expected["yearlyProjection"], actual["yearlyProjection"]):
            for field, value in expected_year.items():
                self.assert_close(actual_year[field], value, f"DCF year {expected_year['year']} {field}", 1e-8)
        for field in ("explicitPeriodPv", "terminalValue", "pvTerminalValue", "enterpriseValue", "netCash", "equityValue", "perShareHkd", "terminalValuePct", "sharesMillion"):
            self.assert_close(actual[field], expected[field], f"DCF {field}", 1e-8)
        self.assert_close(actual["enterpriseValue"] + actual["netCash"], actual["equityValue"])
        self.assert_close(actual["yearlyProjection"][-1]["ebitMarginPct"], assumptions["ebitMarginTargetPct"])
        self.assertEqual(actual["referenceSharePriceHkd"], self.data["meta"]["latestMarketSnapshot"]["referenceSharePriceHkd"])
        rationale = assumptions["rationale"]
        for language in ("zh", "en"):
            text = rationale[language]
            for value in (f"{actual['explicitPeriodPv']:,.1f}", f"{actual['terminalValue']:,.1f}", f"{actual['pvTerminalValue']:,.1f}", f"{actual['enterpriseValue']:,.1f}", f"{actual['equityValue']:,.1f}", f"{actual['perShareHkd']:,.2f}", f"{actual['sharesMillion']:,.3f}"):
                self.assertIn(value, text)
            self.assertIn("353.40", text)
            self.assertIn("2026-12-22", text)
        self.assertIn("非投資建議", rationale["zh"])
        self.assertIn("not investment advice", rationale["en"].lower())
        self.assertIn("客戶", rationale["zh"])
        self.assertIn("client", rationale["en"].lower())

    def test_12_adjusted_ebit_memo_no_double_counting(self):
        memo = self.data["baseCaseValuation"]["adjustedBaseCaseMemo"]
        adjusted_margin = (self.income["operatingProfitEBIT"][2] - self.income["corporateFundsNii"][2]) / self.income["revenueTotal"][2] * 100
        self.assert_close(memo["baseEbitMarginPct"], adjusted_margin)
        expected = run_fcff(self.income["revenueTotal"][2], adjusted_margin, self.data["dcfAssumptionsBase"], self.kpis["corporateNetCashHkdMillion"][2], self.data["meta"]["latestMarketSnapshot"]["dilutedSharesMillion"])
        for field in ("explicitPeriodPv", "terminalValue", "pvTerminalValue", "enterpriseValue", "netCash", "equityValue", "perShareHkd", "terminalValuePct", "sharesMillion"):
            self.assert_close(memo[field], expected[field], f"adjusted DCF {field}", 1e-8)
        self.assertEqual(len(memo["yearlyProjection"]), 5)
        for expected_year, actual_year in zip(expected["yearlyProjection"], memo["yearlyProjection"]):
            for field, value in expected_year.items():
                self.assert_close(actual_year[field], value, f"adjusted DCF year {expected_year['year']} {field}", 1e-8)
        self.assertLess(memo["perShareHkd"], self.data["baseCaseValuation"]["perShareHkd"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
