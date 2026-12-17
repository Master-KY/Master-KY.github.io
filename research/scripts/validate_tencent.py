#!/usr/bin/env python3
"""Tencent 0700.HK Schema v2.0, CPA reconciliation and valuation validator.

Standard library only. Run from any working directory:
    python cool01/research/scripts/validate_tencent.py
"""

import json
import math
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
DATA_PATH = ROOT / "data" / "companies" / "0700.HK.json"
YEARS = ["FY2023", "FY2024", "FY2025"]
SECTIONS = ["incomeStatement", "balanceSheet", "cashFlow", "operationalKPIs"]
DETAIL_SECTIONS = ["investmentPortfolioDetails", "nonIfrsReconciliation"]
EXPECTED_CHECKS = [
    "tech_cash_conversion_fcf",
    "tech_non_ifrs_quality_gap",
    "tech_ai_capex_intensity",
    "tech_sbc_buyback_offset",
    "tech_deferred_revenue_buffer",
    "tech_investment_balance_sheet_exposure",
]
REQUIRED_FIELDS = {
    "incomeStatement": {
        "revenueTotal", "revenueVAS", "revenueDomesticGames", "revenueInternationalGames", "revenueSocialNetworks",
        "revenueMarketingServices", "revenueFinTechAndBusinessServices", "revenueOthers", "costOfSales", "grossProfit",
        "grossMarginPct", "grossMarginVASPct", "grossMarginMarketingPct", "grossMarginFinTechPct", "sellingAndMarketingExp",
        "generalAndAdminExp", "rdExpDisclosed", "operatingProfitEBIT", "operatingMarginPct", "interestIncome",
        "otherGainsLossesNet", "netGainsLossesInvestmentsAndOthers", "operatingProfitIFRS", "operatingProfitNonIFRS", "shareOfProfitLossAssociatesJVs",
        "financeCosts", "profitBeforeTax", "incomeTaxExpense", "netProfitIFRS", "attributableProfit", "netProfitNonIFRS",
        "shareBasedCompensation", "depreciationAndAmortization",
    },
    "balanceSheet": {
        "cashAndEquivalents", "termDepositsTotal", "otherLiquidTreasuryAssets", "termDepositsAndShortTermInvestments",
        "tradeReceivables", "deferredRevenue", "investmentsInAssociates", "investmentsInJointVentures", "fvtplFinancialAssets",
        "fvtociFinancialAssets", "equityInvestmentPortfolioCarryingTotal", "listedInvestmentsFairValue", "totalAssets",
        "borrowingsTotal", "notesPayableTotal", "bankBorrowingsTotal", "leaseLiabilitiesTotal_IFRS16", "totalLiabilities",
        "attributableEquity", "totalEquity",
    },
    "cashFlow": {
        "operatingCashFlow_IFRS", "operatingCapex", "capexPaidCash", "mediaContentPayments", "leasePaymentsPaid_IFRS16",
        "freeCashFlow", "dividendsPaid", "shareBuybacks",
    },
    "operationalKPIs": {
        "weixinMauMillion", "qqMobileMauMillion", "feeBasedVasSubscriptionsMillion", "capexToRevenuePct",
        "sbcToAttributableProfitPct", "netCashOfficialRmbMillion", "periodEndNetSharesMillion", "dilutedSharesMillion",
        "epsDilutedIfrsRmb", "epsDilutedNonIfrsRmb", "dpsHkd", "roePct",
    },
    "investmentPortfolioDetails": {
        "associatesListedCarrying", "associatesUnlistedCarrying", "jointVenturesCarrying", "fvtplCurrentAndNoncurrent",
        "fvtociCarrying", "listedInvestmentsFairValue", "unlistedInvestmentsCarryingValue", "treasuryInvestmentsWithinFvtplFvoci",
    },
    "nonIfrsReconciliation": {
        "opIfrsOperatingProfit", "opAdjShareBasedCompensation", "opAdjAmortizationOfIntangibleAssets",
        "opAdjSsvAndCpp", "opAdjOthers", "opNonIfrsOperatingProfit",
        "ifrsAttributableProfit", "adjShareBasedCompensation", "adjNetGainsLossesFromInvesteeCompanies",
        "adjAmortizationOfIntangibleAssets", "adjImpairmentProvisionsAndOthers", "adjIncomeTaxEffects",
        "nonIfrsAttributableProfit",
    },
}


class Validator:
    def __init__(self, data, raw):
        self.data = data
        self.raw = raw
        self.errors = []
        self.count = 0

    def check(self, condition, message):
        self.count += 1
        if not condition:
            self.errors.append(f"Check {self.count}: {message}")

    def close(self, actual, expected, tolerance, message):
        self.check(
            finite(actual) and finite(expected) and abs(actual - expected) <= tolerance,
            f"{message}; actual={actual!r}, expected={expected!r}, tolerance={tolerance}",
        )

    def bilingual(self, value, path):
        self.check(isinstance(value, dict), f"{path} must be a bilingual object")
        if not isinstance(value, dict):
            return
        self.check("zh" in value and "en" in value, f"{path} lacks zh/en")
        self.check("tc" not in value, f"{path} must not contain tc")
        for lang in ("zh", "en"):
            self.check(
                isinstance(value.get(lang), str) and bool(value.get(lang, "").strip()),
                f"{path}.{lang} must be non-empty text",
            )
        self.check(not re.search(r"[\u3400-\u9fff]", value.get("en", "")), f"{path}.en contains untranslated Chinese characters")

    def series(self, section, field, parent=None):
        parent = self.data if parent is None else parent
        value = parent.get(section, {}).get(field)
        self.check(isinstance(value, list) and len(value) == 3, f"{section}.{field} must have three annual values")
        if isinstance(value, list):
            for index, item in enumerate(value):
                self.check(finite(item), f"{section}.{field}[{index}] must be finite")
        return value if isinstance(value, list) and len(value) == 3 else [float("nan")] * 3

    def run(self):
        d = self.data
        meta = d.get("meta", {})
        hist = d.get("historicalFinancials", {})

        self.check(meta.get("schemaVersion") == "2.0", "schemaVersion must be 2.0")
        self.check(meta.get("ticker") == "0700.HK", "ticker must be 0700.HK")
        self.check(meta.get("fiscalYears") == YEARS, "fiscalYears must be FY2023-FY2025")
        self.check(meta.get("accountingStandard") == "IFRS", "accountingStandard must be IFRS")
        self.check(meta.get("reportingCurrency") == "RMB", "reportingCurrency must be RMB")
        self.check(meta.get("tradingCurrency") == "HKD", "tradingCurrency must be HKD")
        self.check(meta.get("unit") == "RMB_Million", "unit must be RMB_Million")
        self.check(finite(meta.get("fxRateRmbToHkd")) and meta.get("fxRateRmbToHkd") > 0, "FX rate must be positive")
        for key in ("name", "sector", "tagline", "unitLabel"):
            self.bilingual(meta.get(key), f"meta.{key}")
        for key in ("nav", "title", "note"):
            self.bilingual(meta.get("moatSection", {}).get(key), f"meta.moatSection.{key}")

        gallery = meta.get("gallerySummary", {})
        self.check(isinstance(gallery.get("heroMetric"), str) and len(gallery["heroMetric"]) <= 8, "heroMetric exceeds eight characters")
        for key, zh_limit, en_limit in (("heroMetricLabel", 10, 24), ("shortHook", 28, 68), ("specimenMetric", 12, 24), ("specimenSub", 22, 52)):
            self.bilingual(gallery.get(key), f"gallerySummary.{key}")
            if isinstance(gallery.get(key), dict):
                self.check(len(gallery[key].get("zh", "")) <= zh_limit, f"gallerySummary.{key}.zh too long")
                self.check(len(gallery[key].get("en", "")) <= en_limit, f"gallerySummary.{key}.en too long")

        kpis = meta.get("overviewKpis", [])
        self.check(isinstance(kpis, list) and len(kpis) == 4, "overviewKpis must contain four cards")
        for index, card in enumerate(kpis if isinstance(kpis, list) else []):
            for key in ("label", "displayValue", "note"):
                self.bilingual(card.get(key), f"overviewKpis[{index}].{key}")
            for lang in ("zh", "en"):
                self.check(len(card.get("displayValue", {}).get(lang, "")) <= 12, f"overviewKpis[{index}].displayValue.{lang} exceeds 12 characters")

        snapshot = meta.get("latestMarketSnapshot", {})
        self.check(finite(snapshot.get("referenceSharePriceHkd")) and snapshot.get("referenceSharePriceHkd") > 0, "reference price must be positive")
        self.check(finite(snapshot.get("dilutedSharesMillion")) and snapshot.get("dilutedSharesMillion") > 0, "snapshot shares must be positive")
        self.bilingual(snapshot.get("source"), "latestMarketSnapshot.source")
        expected_trail = {
            "reportPath": "../research/raw-notes/tencent_ecosystem_and_audit_report.md",
            "jsonPath": "../data/companies/0700.HK.json",
            "validatorPath": "../research/scripts/validate_tencent.py",
        }
        self.check(meta.get("auditTrail") == expected_trail, "auditTrail paths do not match the mandate")

        self.check(not re.search(r"\b(?:TBD|TODO|FIXME)\b", self.raw, re.I), "placeholder token found")
        self.check(not re.search(r"[?&](?:utm_[^=&]+|fbclid|gclid)=", self.raw, re.I), "URL tracking parameter found")
        self.check('"tc"' not in self.raw, "traditional-Chinese tc key found")

        def walk_bilingual(value, path="root"):
            if isinstance(value, dict):
                if "zh" in value or "en" in value:
                    self.bilingual(value, path)
                for key, item in value.items():
                    self.check(key != "tc", f"tc key found at {path}.{key}")
                    walk_bilingual(item, f"{path}.{key}")
            elif isinstance(value, list):
                for index, item in enumerate(value):
                    walk_bilingual(item, f"{path}[{index}]")
        walk_bilingual(d)

        def walk_finite(value, path="root"):
            if isinstance(value, dict):
                for key, item in value.items():
                    walk_finite(item, f"{path}.{key}")
            elif isinstance(value, list):
                for index, item in enumerate(value):
                    walk_finite(item, f"{path}[{index}]")
            elif isinstance(value, float):
                self.check(math.isfinite(value), f"non-finite float at {path}")
        walk_finite(d)

        series_map = {}
        for section in SECTIONS:
            fields = hist.get(section, {})
            self.check(isinstance(fields, dict) and bool(fields), f"historicalFinancials.{section} missing")
            self.check(set(fields) == REQUIRED_FIELDS[section], f"historicalFinancials.{section} fields differ from Schema v2.0")
            for field in fields:
                series_map[(section, field)] = self.series(section, field, hist)
        for section in DETAIL_SECTIONS:
            detail = d.get(section, {})
            expected_detail_keys = REQUIRED_FIELDS[section] | ({"netCashReconciliationNote"} if section == "investmentPortfolioDetails" else set())
            self.check(set(detail) == expected_detail_keys, f"{section} fields differ from Schema v2.0")
            for field, value in detail.items():
                if field == "netCashReconciliationNote":
                    self.bilingual(value, f"{section}.{field}")
                else:
                    series_map[(section, field)] = self._detail_series(section, field, value)

        labels = hist.get("customFieldLabels", {})
        required_label_keys = set()
        for section in SECTIONS:
            required_label_keys.update(hist.get(section, {}).keys())
        for check in d.get("forensicChecks", []):
            required_label_keys.update(check.get("metrics", {}).keys())
        for section in DETAIL_SECTIONS:
            required_label_keys.update(k for k in d.get(section, {}) if k != "netCashReconciliationNote")
        for key in sorted(required_label_keys):
            self.bilingual(labels.get(key), f"customFieldLabels.{key}")
        for key in labels:
            self.check(key in required_label_keys, f"customFieldLabels has unexpected key {key}")

        for key in ("revenueMixTitle",):
            self.bilingual(hist.get(key), f"historicalFinancials.{key}")
        for section in SECTIONS:
            self.bilingual(hist.get("tabLabels", {}).get(section), f"tabLabels.{section}")
            order = hist.get("statementOrder", {}).get(section)
            expected = set(hist.get(section, {}).keys())
            self.check(isinstance(order, list) and len(order) == len(set(order)), f"statementOrder.{section} contains duplicates")
            self.check(isinstance(order, list) and set(order) == expected, f"statementOrder.{section} does not exactly cover its fields")

        field_sources = d.get("fieldSources", {})
        for section in SECTIONS + DETAIL_SECTIONS:
            source_fields = field_sources.get(section, {})
            expected_fields = {field for sec, field in series_map if sec == section}
            self.check(set(source_fields) == expected_fields, f"fieldSources.{section} keys do not match numeric series")
            for field in sorted(expected_fields):
                sources = source_fields.get(field)
                self.check(isinstance(sources, list) and len(sources) == 3, f"fieldSources.{section}.{field} must have three entries")
                for index, source in enumerate(sources if isinstance(sources, list) else []):
                    self.bilingual(source, f"fieldSources.{section}.{field}[{index}]")
                    if isinstance(source, dict):
                        for lang in ("zh", "en"):
                            text = source.get(lang, "")
                            self.check("FY" in text and re.search(r"p{1,2}\.\s*\d", text) is not None, f"fieldSources.{section}.{field}[{index}].{lang} lacks fiscal year or printed page")

        income = {key: series_map[("incomeStatement", key)] for key in hist.get("incomeStatement", {})}
        balance = {key: series_map[("balanceSheet", key)] for key in hist.get("balanceSheet", {})}
        cash = {key: series_map[("cashFlow", key)] for key in hist.get("cashFlow", {})}
        kpi = {key: series_map[("operationalKPIs", key)] for key in hist.get("operationalKPIs", {})}
        portfolio = {key: series_map[("investmentPortfolioDetails", key)] for key in d.get("investmentPortfolioDetails", {}) if key != "netCashReconciliationNote"}
        non_ifrs = {key: series_map[("nonIfrsReconciliation", key)] for key in d.get("nonIfrsReconciliation", {})}

        for i, year in enumerate(YEARS):
            self.close(income["revenueVAS"][i] + income["revenueMarketingServices"][i] + income["revenueFinTechAndBusinessServices"][i] + income["revenueOthers"][i], income["revenueTotal"][i], 0.01, f"{year} segment revenue sum")
            self.close(income["revenueDomesticGames"][i] + income["revenueInternationalGames"][i] + income["revenueSocialNetworks"][i], income["revenueVAS"][i], 2.0, f"{year} VAS game/social reconciliation")
            self.close(income["revenueTotal"][i] - income["costOfSales"][i], income["grossProfit"][i], 0.01, f"{year} gross profit")
            self.close(income["grossProfit"][i] / income["revenueTotal"][i] * 100, income["grossMarginPct"][i], 0.051, f"{year} gross margin")
            self.close(income["grossProfit"][i] - income["sellingAndMarketingExp"][i] - income["generalAndAdminExp"][i], income["operatingProfitEBIT"][i], 0.01, f"{year} Core EBIT")
            self.close(income["operatingProfitEBIT"][i] / income["revenueTotal"][i] * 100, income["operatingMarginPct"][i], 0.051, f"{year} Core EBIT margin")
            self.close(income["operatingProfitEBIT"][i] + income["otherGainsLossesNet"][i], income["operatingProfitIFRS"][i], 0.01, f"{year} Core EBIT to IFRS operating profit; interest income is below operating profit")
            self.close(income["operatingProfitIFRS"][i] + income["netGainsLossesInvestmentsAndOthers"][i] + income["interestIncome"][i] - income["financeCosts"][i] + income["shareOfProfitLossAssociatesJVs"][i], income["profitBeforeTax"][i], 0.01, f"{year} complete IFRS operating profit to profit-before-tax bridge")
            self.close(income["profitBeforeTax"][i] - income["incomeTaxExpense"][i], income["netProfitIFRS"][i], 0.01, f"{year} IFRS profit after tax")
            self.close(non_ifrs["opIfrsOperatingProfit"][i], income["operatingProfitIFRS"][i], 0.01, f"{year} Non-IFRS operating bridge opening profit")
            self.close(non_ifrs["opNonIfrsOperatingProfit"][i], income["operatingProfitNonIFRS"][i], 0.01, f"{year} Non-IFRS operating bridge closing profit")
            self.close(non_ifrs["opIfrsOperatingProfit"][i] + non_ifrs["opAdjShareBasedCompensation"][i] + non_ifrs["opAdjAmortizationOfIntangibleAssets"][i] + non_ifrs["opAdjSsvAndCpp"][i] + non_ifrs["opAdjOthers"][i], non_ifrs["opNonIfrsOperatingProfit"][i], 0.01, f"{year} IFRS to Non-IFRS operating-profit bridge")
            self.close(non_ifrs["ifrsAttributableProfit"][i], income["attributableProfit"][i], 0.01, f"{year} Non-IFRS bridge opening profit")
            self.close(non_ifrs["nonIfrsAttributableProfit"][i], income["netProfitNonIFRS"][i], 0.01, f"{year} Non-IFRS bridge closing profit")
            self.close(non_ifrs["ifrsAttributableProfit"][i] + non_ifrs["adjShareBasedCompensation"][i] + non_ifrs["adjNetGainsLossesFromInvesteeCompanies"][i] + non_ifrs["adjAmortizationOfIntangibleAssets"][i] + non_ifrs["adjImpairmentProvisionsAndOthers"][i] + non_ifrs["adjIncomeTaxEffects"][i], non_ifrs["nonIfrsAttributableProfit"][i], 0.01, f"{year} IFRS to Non-IFRS attributable-profit bridge")

            self.close(balance["termDepositsTotal"][i] + balance["otherLiquidTreasuryAssets"][i], balance["termDepositsAndShortTermInvestments"][i], 0.01, f"{year} treasury assets")
            self.close(balance["borrowingsTotal"][i] + balance["notesPayableTotal"][i], balance["bankBorrowingsTotal"][i], 0.01, f"{year} total debt")
            self.close(balance["investmentsInAssociates"][i] + balance["investmentsInJointVentures"][i] + balance["fvtplFinancialAssets"][i] + balance["fvtociFinancialAssets"][i], balance["equityInvestmentPortfolioCarryingTotal"][i], 0.01, f"{year} investment portfolio carrying total")
            self.close(balance["totalAssets"][i] - balance["totalLiabilities"][i], balance["totalEquity"][i], 0.01, f"{year} accounting equation")
            self.close(balance["cashAndEquivalents"][i] + balance["termDepositsAndShortTermInvestments"][i] - balance["bankBorrowingsTotal"][i], kpi["netCashOfficialRmbMillion"][i], 0.01, f"{year} official net cash before lease liabilities")
            self.close(portfolio["listedInvestmentsFairValue"][i], balance["listedInvestmentsFairValue"][i], 0.01, f"{year} listed investment cross-reference")
            self.close(portfolio["associatesListedCarrying"][i] + portfolio["associatesUnlistedCarrying"][i], balance["investmentsInAssociates"][i], 0.01, f"{year} associate listed/unlisted split")
            self.close(portfolio["jointVenturesCarrying"][i], balance["investmentsInJointVentures"][i], 0.01, f"{year} joint ventures")
            self.close(portfolio["fvtplCurrentAndNoncurrent"][i], balance["fvtplFinancialAssets"][i], 0.01, f"{year} FVTPL")
            self.close(portfolio["fvtociCarrying"][i], balance["fvtociFinancialAssets"][i], 0.01, f"{year} FVOCI")
            self.check(0 <= portfolio["treasuryInvestmentsWithinFvtplFvoci"][i] <= portfolio["fvtplCurrentAndNoncurrent"][i] + portfolio["fvtociCarrying"][i], f"{year} treasury investments must be a bounded component of FVPL/FVOCI")

            self.close(cash["operatingCashFlow_IFRS"][i] - cash["capexPaidCash"][i] - cash["mediaContentPayments"][i] - cash["leasePaymentsPaid_IFRS16"][i], cash["freeCashFlow"][i], 0.01, f"{year} official free cash flow")
            self.close(cash["operatingCapex"][i] / income["revenueTotal"][i] * 100, kpi["capexToRevenuePct"][i], 0.051, f"{year} operating CapEx intensity")
            self.close(income["shareBasedCompensation"][i] / income["attributableProfit"][i] * 100, kpi["sbcToAttributableProfitPct"][i], 0.051, f"{year} SBC/profit")
            opening_equity = d["calculationBaselines"]["FY2022"]["attributableEquity"] if i == 0 else balance["attributableEquity"][i - 1]
            self.close(income["attributableProfit"][i] / ((opening_equity + balance["attributableEquity"][i]) / 2) * 100, kpi["roePct"][i], 0.051, f"{year} average-equity ROE")

        mix = hist.get("revenueMix", [])
        self.check(isinstance(mix, list) and len(mix) == 4, "revenueMix must have four segments")
        self.close(sum(item.get("value", float("nan")) for item in mix), income["revenueTotal"][-1], 0.01, "FY2025 revenueMix sum")
        for index, item in enumerate(mix):
            self.bilingual(item.get("label"), f"revenueMix[{index}].label")
        self.close(snapshot["dilutedSharesMillion"], kpi["periodEndNetSharesMillion"][-1], 0.0001, "latest snapshot uses FY2025 period-end net shares")

        checks = d.get("forensicChecks", [])
        self.check(isinstance(checks, list) and len(checks) == 6, "forensicChecks must contain exactly six items")
        self.check([item.get("id") for item in checks] == EXPECTED_CHECKS, "forensic check IDs or order differ from mandate")
        metric_sources = {
            "freeCashFlow": cash["freeCashFlow"],
            "netProfitNonIFRS": income["netProfitNonIFRS"],
            "attributableProfit": income["attributableProfit"],
            "shareBasedCompensation": income["shareBasedCompensation"],
            "sbcToAttributableProfitPct": kpi["sbcToAttributableProfitPct"],
            "adjNetGainsLossesFromInvesteeCompanies": non_ifrs["adjNetGainsLossesFromInvesteeCompanies"],
            "adjImpairmentProvisionsAndOthers": non_ifrs["adjImpairmentProvisionsAndOthers"],
            "operatingCapex": cash["operatingCapex"],
            "revenueTotal": income["revenueTotal"],
            "shareBuybacks": cash["shareBuybacks"],
            "deferredRevenue": balance["deferredRevenue"],
            "revenueVAS": income["revenueVAS"],
            "equityInvestmentPortfolioCarryingTotal": balance["equityInvestmentPortfolioCarryingTotal"],
            "totalAssets": balance["totalAssets"],
        }
        formulas = {
            "tech_cash_conversion_fcf": lambda m, i: m["freeCashFlow"][i] / m["netProfitNonIFRS"][i],
            "tech_non_ifrs_quality_gap": lambda m, i: abs(m["netProfitNonIFRS"][i] - m["attributableProfit"][i]) / m["attributableProfit"][i] * 100,
            "tech_ai_capex_intensity": lambda m, i: m["operatingCapex"][i] / m["revenueTotal"][i] * 100,
            "tech_sbc_buyback_offset": lambda m, i: m["shareBasedCompensation"][i] / m["shareBuybacks"][i] * 100,
            "tech_deferred_revenue_buffer": lambda m, i: m["deferredRevenue"][i] / m["revenueVAS"][i] * 100,
            "tech_investment_balance_sheet_exposure": lambda m, i: m["equityInvestmentPortfolioCarryingTotal"][i] / m["totalAssets"][i] * 100,
        }
        for item in checks:
            check_id = item["id"]
            for key in ("name", "calculation", "cpaCommentary", "source"):
                self.bilingual(item.get(key), f"forensicChecks.{check_id}.{key}")
            self.check(item.get("direction") in ("higher", "lower"), f"{check_id} invalid direction")
            self.check(item.get("unit") in ("pct", "x"), f"{check_id} invalid unit")
            metrics = item.get("metrics", {})
            for key, values in metrics.items():
                self.check(key in metric_sources, f"{check_id}.{key} lacks an audited source binding")
                if key in metric_sources:
                    self.check(values == metric_sources[key], f"{check_id}.{key} differs from its underlying audited series")
            for i, year in enumerate(YEARS):
                recomputed = formulas[check_id](metrics, i)
                expected_rounded = round(recomputed, 2 if item["unit"] == "x" else 1)
                self.close(item["valuesByYear"][i], expected_rounded, 0.0001, f"{check_id} {year} independent recomputation")
            self.close(item["latestValue"], item["valuesByYear"][-1], 0.0001, f"{check_id} latestValue")
            latest = item["valuesByYear"][-1]
            if item["direction"] == "higher":
                expected_status = "green" if latest >= item["thresholds"]["green"] else "yellow" if latest >= item["thresholds"]["yellow"] else "red"
            else:
                expected_status = "green" if latest <= item["thresholds"]["green"] else "yellow" if latest <= item["thresholds"]["yellow"] else "red"
            self.check(item["status"] == expected_status, f"{check_id} status must be {expected_status}")

        moat = d.get("behavioralMoat", [])
        self.check(isinstance(moat, list) and len(moat) == 3, "behavioralMoat must contain three cards")
        self.check(len({item.get("id") for item in moat}) == 3, "behavioralMoat IDs must be unique")
        for index, item in enumerate(moat):
            for key in ("title", "psychologyLogic", "financialImpact", "source"):
                self.bilingual(item.get(key), f"behavioralMoat[{index}].{key}")

        self.validate_dcf()
        self.validate_management()
        self.validate_sources()

    def _detail_series(self, section, field, value):
        self.check(isinstance(value, list) and len(value) == 3, f"{section}.{field} must have three annual values")
        if isinstance(value, list):
            for index, item in enumerate(value):
                self.check(finite(item), f"{section}.{field}[{index}] must be finite")
        return value if isinstance(value, list) and len(value) == 3 else [float("nan")] * 3

    def validate_dcf(self):
        d = self.data
        hist = d["historicalFinancials"]
        a = d["dcfAssumptionsBase"]
        income = hist["incomeStatement"]
        balance = hist["balanceSheet"]
        snapshot = d["meta"]["latestMarketSnapshot"]
        self.check(a.get("valuationModel") == "fcff", "valuationModel must be fcff")
        self.check(a.get("projectionYears") == 5, "projectionYears must be five")
        self.check(a["waccBasePct"] > a["terminalGrowthPct"], "WACC must exceed terminal growth")

        n = a["projectionYears"]
        r = a["revenueCagr5YrBasePct"] / 100
        target_margin = a["ebitMarginTargetPct"]
        tax = a["effectiveTaxRatePct"] / 100
        da = a["daPctOfRevenue"] / 100
        capex = a["capexPctOfRevenue"] / 100
        nwc = a["nwcChangePctOfRevenueDelta"] / 100
        wacc = a["waccBasePct"] / 100
        growth = a["terminalGrowthPct"] / 100
        base_revenue = income["revenueTotal"][-1]
        base_margin = income["operatingMarginPct"][-1]
        explicit_pv = 0.0
        last_fcff = None
        last_df = None
        previous_revenue = base_revenue
        for year in range(1, n + 1):
            revenue = base_revenue * (1 + r) ** year
            margin = base_margin + (target_margin - base_margin) * year / n
            ebit = revenue * margin / 100
            nopat = ebit * (1 - tax)
            fcff = nopat + revenue * da - revenue * capex - (revenue - previous_revenue) * nwc
            df = (1 + wacc) ** (-year)
            explicit_pv += fcff * df
            last_fcff = fcff
            last_df = df
            previous_revenue = revenue
        terminal_value = last_fcff * (1 + growth) / (wacc - growth)
        enterprise_value = explicit_pv + terminal_value * last_df
        net_cash = balance["cashAndEquivalents"][-1] + balance["termDepositsAndShortTermInvestments"][-1] - balance["bankBorrowingsTotal"][-1] - balance["leaseLiabilitiesTotal_IFRS16"][-1]
        equity_value = enterprise_value + net_cash
        per_share = equity_value / snapshot["dilutedSharesMillion"] * d["meta"]["fxRateRmbToHkd"]

        base = a["baseCaseValuation"]
        self.close(base["enterpriseValueRmbMillion"], round(enterprise_value, 1), 0.051, "DCF enterprise value")
        self.close(base["netCashRmbMillion"], round(net_cash, 1), 0.051, "DCF net cash after lease liabilities")
        self.close(base["equityValueRmbMillion"], round(equity_value, 1), 0.051, "DCF equity value")
        self.close(base["perShareHkd"], round(per_share, 2), 0.0011, "DCF core value per share")
        self.close(base["referenceSharePriceHkd"], snapshot["referenceSharePriceHkd"], 0.0001, "DCF reference price")
        upside = (per_share / snapshot["referenceSharePriceHkd"] - 1) * 100
        self.close(base["upsideDownsidePct"], round(upside, 1), 0.051, "DCF upside/downside")

        memo = a["sotpInvestmentMemo"]
        listed = memo["listedFairValueRmbMillion"]
        unlisted = memo["unlistedCarryingValueRmbMillion"]
        self.close(listed, balance["listedInvestmentsFairValue"][-1], 0.01, "SOTP listed value binding")
        self.close(unlisted, d["investmentPortfolioDetails"]["unlistedInvestmentsCarryingValue"][-1], 0.01, "SOTP unlisted value binding")
        gross = listed + unlisted
        net_addon = gross * (1 - memo["conglomerateDiscountPct"] / 100)
        addon_per_share = net_addon / snapshot["dilutedSharesMillion"] * d["meta"]["fxRateRmbToHkd"]
        sotp = per_share + addon_per_share
        self.close(memo["grossInvestmentPortfolioRmbMillion"], round(gross, 1), 0.051, "SOTP gross investment portfolio")
        self.close(memo["conglomerateDiscountPct"], 30.0, 0.0001, "SOTP discount")
        self.close(memo["netInvestmentAddonRmbMillion"], round(net_addon, 1), 0.051, "SOTP net investment add-on")
        self.close(memo["investmentAddonPerShareHkd"], round(addon_per_share, 2), 0.0011, "SOTP add-on per share")
        self.close(memo["coreDcfPerShareHkd"], round(per_share, 2), 0.0011, "SOTP core value binding")
        self.close(memo["sotpImpliedPerShareHkd"], round(sotp, 2), 0.011, "SOTP full value per share")

        for lang in ("zh", "en"):
            text = a["rationale"][lang]
            for number in (base["enterpriseValueRmbMillion"], base["netCashRmbMillion"], base["equityValueRmbMillion"], memo["coreDcfPerShareHkd"], memo["investmentAddonPerShareHkd"], memo["sotpImpliedPerShareHkd"]):
                self.check(rationale_has_number(text, number), f"rationale.{lang} omits valuation number {number}")
            self.check("not investment advice" in text.lower() if lang == "en" else "不构成投资建议" in text, f"rationale.{lang} lacks research-only disclaimer")

    def validate_management(self):
        management = self.data["managementCredibility"]
        promises = management["promises"]
        self.check(10 <= len(promises) <= 14, "management promises must contain 10-14 items")
        self.check(len({item.get("id") for item in promises}) == len(promises), "management promise IDs must be unique")
        score_map = {"exceeded": 100, "met": 100, "partial": 50, "missed": 0, "delayed": 0}
        scored = []
        for index, item in enumerate(promises):
            for key in ("dateOrReportMade", "executive", "category", "promiseStatement", "targetPeriod", "targetMetric", "actualResult", "sourcePromise", "sourceActual", "verificationNote", "scoringMethod"):
                self.bilingual(item.get(key), f"managementCredibility.promises[{index}].{key}")
            status = item.get("status")
            self.check(status in score_map or status in ("ongoing", "pending"), f"invalid management status {status}")
            self.check(item.get("achievementRatioPct") is None, f"promise {item.get('id')} must keep achievementRatioPct null")
            if status in score_map:
                scored.append(score_map[status])
        self.check(bool(scored), "no scored management promises")
        expected = round(sum(scored) / len(scored), 1) if scored else 0.0
        self.close(management["overallScorePct"], expected, 0.051, "management credibility score")
        self.bilingual(management.get("verdict"), "managementCredibility.verdict")

    def validate_sources(self):
        baselines = self.data["calculationBaselines"]
        self.check(finite(baselines["FY2022"].get("attributableEquity")), "FY2022 attributable equity baseline missing")
        self.bilingual(baselines["FY2022"].get("source"), "calculationBaselines.FY2022.source")
        for key in ("coreEbitConvention", "officialNetCashConvention"):
            self.bilingual(baselines.get(key), f"calculationBaselines.{key}")
        for key in ("statementConvention", "coreEbitConvention", "netCashAndInvestmentConvention", "cashFlowConvention", "nonIfrsConvention", "marketPulseCompatibility"):
            self.bilingual(self.data["citations"].get(key), f"citations.{key}")
        sources = self.data["evidenceSources"]
        self.check(isinstance(sources, list) and len(sources) >= 5, "evidenceSources must list official reports and market sources")
        urls = []
        for index, item in enumerate(sources):
            self.bilingual(item.get("title"), f"evidenceSources[{index}].title")
            self.bilingual(item.get("scope"), f"evidenceSources[{index}].scope")
            url = item.get("url", "")
            self.check(url.startswith("https://"), f"evidenceSources[{index}] URL must be HTTPS")
            self.check(not re.search(r"[?&](?:utm_|fbclid|gclid)", url, re.I), f"evidenceSources[{index}] tracking URL")
            urls.append(url)
        self.check(len(urls) == len(set(urls)), "evidenceSources URLs must be unique")


def finite(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def rationale_has_number(text, number):
    candidates = {str(number), f"{number:,.1f}", f"{number:,.2f}", f"{number:.2f}", f"{number:.1f}"}
    if isinstance(number, float) and number.is_integer():
        candidates.add(f"{number:,.0f}")
    return any(candidate in text for candidate in candidates)


def reject_constant(value):
    raise ValueError(f"Non-finite JSON constant: {value}")


def main():
    raw = DATA_PATH.read_text(encoding="utf-8")
    data = json.loads(raw, parse_constant=reject_constant)
    validator = Validator(data, raw)
    validator.run()
    if validator.errors:
        print(f"VALIDATION FAIL: {len(validator.errors)} error(s) across {validator.count} checks")
        for error in validator.errors:
            print(f"- {error}")
        raise SystemExit(1)
    print(f"VALIDATION PASS: {validator.count} checks")
    print("Tencent 0700.HK Schema v2.0, bilingual labels, CPA reconciliations, six forensic checks, FCFF DCF, SOTP and management scoring all passed.")


if __name__ == "__main__":
    main()
