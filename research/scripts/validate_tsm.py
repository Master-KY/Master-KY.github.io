#!/usr/bin/env python3
"""TSMC TSM.US Schema v2.0, IFRS CPA and ADR/FX valuation validator.

Standard library only. Run from any working directory:
    python research/scripts/validate_tsm.py
"""

import json
import math
import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
DATA_PATH = ROOT / "data" / "companies" / "TSM.US.json"
REPORT_PATH = ROOT / "research" / "raw-notes" / "tsmc_foundry_and_audit_report.md"
YEARS = ["FY2023", "FY2024", "FY2025"]
SECTIONS = ["incomeStatement", "balanceSheet", "cashFlow", "operationalKPIs"]
EXPECTED_CHECKS = [
    "foundry_capex_intensity",
    "foundry_customer_concentration",
    "foundry_depreciation_wall",
    "foundry_advanced_node_moat",
    "foundry_fcf_dividend_coverage",
    "foundry_net_cash_fortress",
]
REQUIRED_FIELDS = {
    "incomeStatement": {
        "revenueTotal", "revenueHpc", "revenueSmartphone", "revenueIot", "revenueAutomotive",
        "revenueDceAndOther", "costOfSales", "grossProfit", "grossMarginPct",
        "researchAndDevelopmentExp", "sgaExp", "otherOperatingIncomeExpenseNet",
        "operatingExpensesTotal", "operatingProfitEBIT", "operatingMarginPct",
        "nonOperatingIncomeExpenseNet", "profitBeforeTax", "incomeTaxExpense",
        "netProfitConsolidated", "nonControllingInterestsProfit", "netProfitIFRS",
        "depreciationAndAmortization", "shareBasedCompensation",
    },
    "balanceSheet": {
        "cashAndEquivalents", "termDepositsAndShortTermInvestments", "tradeReceivables",
        "inventoryNet", "propertyAndEquipmentNet", "rightOfUseAssets_IFRS16",
        "equityMethodInvestments", "noncurrentFinancialAssets", "totalAssets", "tradePayables",
        "shortTermLoans", "bondsPayableTotal", "longTermBankLoans", "bankBorrowingsTotal",
        "leaseLiabilitiesTotal_IFRS16", "totalLiabilities", "attributableEquity",
        "nonControllingInterestsEquity", "totalEquity",
    },
    "cashFlow": {
        "operatingCashFlow_IFRS", "capexPPE", "freeCashFlow",
        "leasePrincipalAndInterestPaid_IFRS16", "governmentGrantsReceivedCash",
        "dividendsPaid", "shareBuybacks",
    },
    "operationalKPIs": {
        "advancedNodesSharePct", "node3nmSharePct", "node5nmSharePct", "hpcRevenueSharePct",
        "capexToRevenuePct", "daToRevenuePct", "rdToRevenuePct", "top10CustomersSharePct",
        "top1CustomerSharePct", "top2CustomerSharePct", "dioDays", "dsoDays", "dpoDays",
        "cashConversionCycleDays", "netCashTwdMillion", "ordinaryDilutedSharesMillion",
        "adrConversionRatio", "dilutedSharesMillion", "epsDilutedTwdPerOrdinary", "epsDilutedUsdPerAdr",
        "dpsTwdPerOrdinary", "roePct",
    },
}
DETAIL_ARRAYS = {
    "waferShipments12InchEquivThousand", "governmentGrantsDeferredBalanceTwdMillion",
    "governmentGrantsAmortizedOrOffsetTwdMillion", "averageUsdTwdExchangeRate",
}
DETAIL_GROUPS = {
    "waferRevenueShareByNode": {"3nm", "5nm", "7nm", "16nm", "28nm", "mature"},
    "platformRevenueSharePct": {"hpc", "smartphone", "iot", "automotive", "dce", "others"},
    "netCashBridgeComponents": {
        "currentFvtplFinancialAssets", "currentFvociFinancialAssets", "currentAmortizedCostFinancialAssets",
        "currentBondsPayable", "noncurrentBondsPayable", "currentLeaseLiabilities", "noncurrentLeaseLiabilities",
    },
}


def finite(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def rounded(value, digits=1):
    return round(value, digits)


def average(a, b):
    return (a + b) / 2


def reject_constant(value):
    raise ValueError(f"Non-finite JSON constant: {value}")


def has_number(text, value, digits=1):
    candidates = {f"{value:,.{digits}f}", f"{value:.{digits}f}"}
    if digits == 2:
        candidates.update({str(value), f"{value:.2f}"})
    return any(candidate in text for candidate in candidates)


def first_sentence(text, lang):
    if lang == "zh":
        return re.split(r"[。！？]", text, maxsplit=1)[0]
    return re.split(r"(?<=[.!?])\s+", text, maxsplit=1)[0]


def traffic_light(value, direction, thresholds):
    if direction == "lower":
        if value <= thresholds["green"]:
            return "green"
        if value <= thresholds["yellow"]:
            return "yellow"
        return "red"
    if value >= thresholds["green"]:
        return "green"
    if value >= thresholds["yellow"]:
        return "yellow"
    return "red"


class Validator:
    def __init__(self, data, raw):
        self.data = data
        self.raw = raw
        self.errors = []
        self.count = 0
        self.bilingual_objects = 0
        self.numeric_arrays = 0
        self.series_map = {}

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
        self.check(set(value) == {"zh", "en"}, f"{path} must contain exactly zh/en")
        for lang in ("zh", "en"):
            text = value.get(lang)
            self.check(isinstance(text, str) and bool(text.strip()), f"{path}.{lang} must be non-empty")
        self.check(not re.search(r"[\u3400-\u9fff]", value.get("en", "")), f"{path}.en contains Chinese")

    def series(self, value, path, allow_null=False):
        self.numeric_arrays += 1
        self.check(isinstance(value, list) and len(value) == 3, f"{path} must have three annual values")
        if isinstance(value, list):
            for index, item in enumerate(value):
                valid = finite(item) or (allow_null and item is None)
                self.check(valid, f"{path}[{index}] must be finite{', or null for an undisclosed value' if allow_null else ''}")
        return value if isinstance(value, list) and len(value) == 3 else [float("nan")] * 3

    def validate_bilingual_tree(self, value, path="$"):
        if isinstance(value, dict):
            self.check("tc" not in value, f"{path} contains forbidden tc key")
            if "zh" in value or "en" in value:
                self.bilingual_objects += 1
                self.bilingual(value, path)
            for key, child in value.items():
                self.validate_bilingual_tree(child, f"{path}.{key}")
        elif isinstance(value, list):
            for index, child in enumerate(value):
                self.validate_bilingual_tree(child, f"{path}[{index}]")
        elif isinstance(value, float):
            self.check(math.isfinite(value), f"{path} is non-finite")

    def validate_executive_sentences(self, value, path):
        self.bilingual(value, path)
        if not isinstance(value, dict):
            return
        zh = first_sentence(value.get("zh", ""), "zh")
        en = first_sentence(value.get("en", ""), "en")
        self.check(22 <= len(zh) <= 45, f"{path} Chinese first sentence must contain 22-45 characters")
        words = re.findall(r"[A-Za-z0-9]+(?:[-'][A-Za-z0-9]+)*", en)
        self.check(15 <= len(words) <= 28, f"{path} English first sentence must contain 15-28 words")
        self.check(not re.search(r"\b(?:U\.S\.|e\.g\.|vs\.)", en), f"{path} first sentence contains an unsafe abbreviation")

    def validate_sources_for(self, section, field, sources):
        path = f"fieldSources.{section}.{field}"
        self.check(isinstance(sources, list) and len(sources) == 3, f"{path} must have three entries")
        for index, source in enumerate((sources if isinstance(sources, list) else [])[:3]):
            self.bilingual(source, f"{path}[{index}]")
            if isinstance(source, dict):
                for lang in ("zh", "en"):
                    text = source.get(lang, "")
                    self.check(YEARS[index] in text, f"{path}[{index}].{lang} must identify {YEARS[index]}")
                    self.check(re.search(r"p{1,2}\.\s*(?:F-)?\d", text) is not None and "printed" in text.lower(), f"{path}[{index}].{lang} lacks explicit printed-page locator")
                    self.check(re.search(r"\b(?:Item|Note)\s+\d", text) is not None or "Presentation" in text or "Earnings Release" in text, f"{path}[{index}].{lang} lacks Item, Note or official release section")

    def run(self):
        d = self.data
        meta = d.get("meta", {})
        hist = d.get("historicalFinancials", {})
        details = d.get("foundryTechnologyDetails", {})
        required_top = {
            "meta", "historicalFinancials", "foundryTechnologyDetails", "forensicChecks",
            "behavioralMoat", "dcfAssumptionsBase", "managementCredibility", "fieldSources",
            "calculationBaselines", "citations", "evidenceSources",
        }
        self.check(set(d) == required_top, f"Top-level schema mismatch: missing={sorted(required_top-set(d))}, extra={sorted(set(d)-required_top)}")
        expected_detail_keys = DETAIL_ARRAYS | set(DETAIL_GROUPS) | {
            "overseasFabsStatusAndDilutionNote", "fxGrossMarginSensitivityNote", "adrConversionAndFxBridge",
            "n2VolumeProductionMilestone", "governmentGrantsAccountingAndClawbackNote", "customerConcentrationDetails",
        }
        self.check(set(details) == expected_detail_keys, f"foundryTechnologyDetails schema mismatch: missing={sorted(expected_detail_keys-set(details))}, extra={sorted(set(details)-expected_detail_keys)}")
        self.check(REPORT_PATH.is_file(), "Audit report does not exist")
        self.validate_bilingual_tree(d)
        self.check(not re.search(r"\b(?:TBD|TODO|FIXME)\b", self.raw, re.I), "Placeholder token found")
        self.check(not re.search(r"[?&](?:utm_[^=&]+|fbclid|gclid)=", self.raw, re.I), "Tracking parameter found")
        self.check(not re.search(r"大白话|人话|兜里|脑洞|Cool Stuff", self.raw, re.I), "Prohibited informal wording found")

        self.check(meta.get("schemaVersion") == "2.0", "schemaVersion must be 2.0")
        self.check(meta.get("ticker") == "TSM.US", "ticker must be TSM.US")
        self.check(meta.get("fiscalYears") == YEARS, "fiscalYears must be FY2023-FY2025")
        self.check(meta.get("accountingStandard") == "IFRS", "accountingStandard must be IFRS")
        self.check(meta.get("reportingCurrency") == "TWD", "reportingCurrency must be TWD")
        self.check(meta.get("tradingCurrency") == "USD", "tradingCurrency must be USD")
        self.check(meta.get("unit") == "TWD_Million", "unit must be TWD_Million")
        fx = meta.get("fxRateRmbToHkd")
        self.check(finite(fx) and 0.025 <= fx <= 0.040, "USD/TWD multiplier is reversed or outside 0.025-0.040")
        for key in ("name", "sector", "tagline", "unitLabel"):
            self.bilingual(meta.get(key), f"meta.{key}")
        self.check(meta.get("name") == {"zh": "台积电 TSMC", "en": "TSMC (ADR)"}, "meta.name differs from mandate")
        self.check(meta.get("sector") == {"zh": "半导体晶圆代工 · 先进制程制造垄断", "en": "Semiconductor Foundry · Leading-Edge Manufacturing"}, "meta.sector differs from mandate")
        self.check(meta.get("unitLabel") == {"zh": "百万新台币", "en": "TWD Million"}, "meta.unitLabel differs from mandate")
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
            for key in ("label", "note", "source"):
                self.bilingual(card.get(key), f"overviewKpis[{index}].{key}")
            self.check(isinstance(card.get("displayValue"), str) and len(card["displayValue"]) <= 12, f"overviewKpis[{index}].displayValue must be a string of at most 12 characters")

        snapshot = meta.get("latestMarketSnapshot", {})
        self.check(finite(snapshot.get("referenceSharePriceHkd")) and snapshot.get("referenceSharePriceHkd") > 0, "Reference ADR close must be positive")
        self.check(finite(snapshot.get("dilutedSharesMillion")) and snapshot.get("dilutedSharesMillion") > 0, "Snapshot ADR shares must be positive")
        self.check(finite(snapshot.get("twdPerUsd")) and snapshot.get("twdPerUsd") > 0, "Snapshot twdPerUsd must be positive")
        if finite(snapshot.get("twdPerUsd")) and finite(fx):
            self.check(fx == round(1 / snapshot["twdPerUsd"], 6), "FX multiplier must equal round(1/twdPerUsd, 6)")
        self.check(isinstance(snapshot.get("referenceDate"), str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", snapshot["referenceDate"]) is not None, "Snapshot referenceDate must be ISO format")
        self.bilingual(snapshot.get("source"), "latestMarketSnapshot.source")
        snapshot_text = snapshot.get("source", {}).get("en", "")
        self.check(snapshot.get("referenceDate", "") in snapshot_text, "Snapshot source must repeat the exact market date")
        self.check("1 USD =" in snapshot_text and "TWD" in snapshot_text, "Snapshot source must state 1 USD = xx TWD")
        self.check("1 ADR = 5 ordinary shares" in snapshot_text, "Snapshot source must state the five-for-one ADR ratio")
        self.check("unadjusted" in snapshot_text.lower(), "Snapshot source must identify the unadjusted closing-price basis")
        expected_trail = {
            "reportPath": "../research/raw-notes/tsmc_foundry_and_audit_report.md",
            "jsonPath": "../data/companies/TSM.US.json",
            "validatorPath": "../research/scripts/validate_tsm.py",
        }
        self.check(meta.get("auditTrail") == expected_trail, "auditTrail paths do not match the mandate")

        for section in SECTIONS:
            fields = hist.get(section, {})
            self.check(isinstance(fields, dict) and set(fields) == REQUIRED_FIELDS[section], f"{section} fields differ from Schema v2.0")
            self.check(set(d.get("fieldSources", {}).get(section, {})) == set(fields), f"fieldSources.{section} keys differ from fields")
            order = hist.get("statementOrder", {}).get(section)
            self.check(isinstance(order, list) and len(order) == len(set(order)), f"statementOrder.{section} contains duplicates")
            self.check(isinstance(order, list) and set(order) == set(fields), f"statementOrder.{section} does not exactly cover fields")
            self.bilingual(hist.get("tabLabels", {}).get(section), f"tabLabels.{section}")
            for field, values in fields.items():
                allow_null = section == "cashFlow" and field == "leasePrincipalAndInterestPaid_IFRS16"
                self.series_map[(section, field)] = self.series(values, f"{section}.{field}", allow_null=allow_null)
                self.validate_sources_for(section, field, d["fieldSources"][section].get(field))

        nullable_details = {"governmentGrantsDeferredBalanceTwdMillion", "governmentGrantsAmortizedOrOffsetTwdMillion"}
        for field in DETAIL_ARRAYS:
            self.series_map[("foundryTechnologyDetails", field)] = self.series(details.get(field), f"foundryTechnologyDetails.{field}", allow_null=field in nullable_details)
            self.validate_sources_for("foundryTechnologyDetails", field, d["fieldSources"].get("foundryTechnologyDetails", {}).get(field))
        for group, expected_fields in DETAIL_GROUPS.items():
            self.check(set(details.get(group, {})) == expected_fields, f"foundryTechnologyDetails.{group} fields differ")
            for field in sorted(expected_fields):
                values = details.get(group, {}).get(field)
                self.series_map[("foundryTechnologyDetails", f"{group}.{field}")] = self.series(values, f"foundryTechnologyDetails.{group}.{field}")
                sources = d["fieldSources"].get("foundryTechnologyDetails", {}).get(group, {}).get(field)
                self.validate_sources_for(f"foundryTechnologyDetails.{group}", field, sources)
        for key in ("overseasFabsStatusAndDilutionNote", "fxGrossMarginSensitivityNote", "adrConversionAndFxBridge", "n2VolumeProductionMilestone", "governmentGrantsAccountingAndClawbackNote"):
            self.bilingual(details.get(key), f"foundryTechnologyDetails.{key}")
        overseas = details.get("overseasFabsStatusAndDilutionNote", {}).get("en", "")
        self.check(all(term in overseas for term in ("Arizona", "Kumamoto", "Dresden")), "Overseas-fab note must cover Arizona, Kumamoto and Dresden")
        self.check(re.search(r"2%\s*[–-]\s*4%", overseas) is not None and "dilut" in overseas.lower(), "Overseas-fab note must state the 2%-4% gross-margin dilution")
        fx_note = details.get("fxGrossMarginSensitivityNote", {}).get("en", "")
        self.check("1%" in fx_note and ("40 bps" in fx_note or "0.4 percentage" in fx_note), "FX note must quantify the 1% TWD-appreciation gross-margin effect")
        adr_bridge = details.get("adrConversionAndFxBridge", {}).get("en", "")
        fx_text = f"{snapshot['twdPerUsd']:.4f}" if finite(snapshot.get("twdPerUsd")) else "<invalid FX>"
        self.check("5 ordinary shares" in adr_bridge and fx_text in adr_bridge, "ADR/FX bridge must bind the five-for-one ratio and exact FX rate")
        n2_note = details.get("n2VolumeProductionMilestone", {}).get("en", "")
        self.check("Q4 2025" in n2_note and "Hsinchu" in n2_note and "Kaohsiung" in n2_note, "N2 milestone must state Q4 2025 production at Hsinchu and Kaohsiung")
        grant_note = details.get("governmentGrantsAccountingAndClawbackNote", {}).get("en", "")
        self.check("IAS 20" in grant_note and "carrying amount" in grant_note and "clawback" in grant_note.lower(), "Grant note must cover IAS 20 asset deduction and clawback risk")
        customer_details = details.get("customerConcentrationDetails", {})
        self.check(set(customer_details) == set(YEARS), "customerConcentrationDetails must cover FY2023-FY2025")
        for year in YEARS:
            item = customer_details.get(year, {})
            revenue_customers = item.get("revenueCustomersAtLeast10Pct", [])
            receivable_customers = item.get("accountsReceivableCustomersAtLeast10Pct", [])
            self.check(isinstance(revenue_customers, list) and bool(revenue_customers), f"{year} revenue customer details missing")
            self.check(isinstance(receivable_customers, list), f"{year} receivable customer details must be an array")
            for group_name, group in (("revenue", revenue_customers), ("receivables", receivable_customers)):
                for index, customer in enumerate(group):
                    self.bilingual(customer.get("label"), f"{year} {group_name} customer {index} label")
                    self.check(finite(customer.get("sharePct")) and customer["sharePct"] >= 10.0, f"{year} {group_name} customer {index} must be disclosed at >=10%")
            self.bilingual(item.get("source"), f"customerConcentrationDetails.{year}.source")

        labels = hist.get("customFieldLabels", {})
        required_labels = set()
        for section in SECTIONS:
            required_labels.update(hist.get(section, {}))
        required_labels.update(DETAIL_ARRAYS)
        for group in DETAIL_GROUPS.values():
            required_labels.update(group)
        for item in d.get("forensicChecks", []):
            required_labels.update(item.get("metrics", {}))
        required_labels.update(d.get("citations", {}))
        self.check(set(labels) == required_labels, f"customFieldLabels coverage mismatch: missing={sorted(required_labels-set(labels))}, extra={sorted(set(labels)-required_labels)}")
        for key, value in labels.items():
            self.bilingual(value, f"customFieldLabels.{key}")
        for key, value in d.get("citations", {}).items():
            self.bilingual(value, f"citations.{key}")
        self.bilingual(hist.get("revenueMixTitle"), "historicalFinancials.revenueMixTitle")

        income = {key: self.series_map[("incomeStatement", key)] for key in REQUIRED_FIELDS["incomeStatement"]}
        balance = {key: self.series_map[("balanceSheet", key)] for key in REQUIRED_FIELDS["balanceSheet"]}
        cash = {key: self.series_map[("cashFlow", key)] for key in REQUIRED_FIELDS["cashFlow"]}
        kpi = {key: self.series_map[("operationalKPIs", key)] for key in REQUIRED_FIELDS["operationalKPIs"]}
        base = d.get("calculationBaselines", {}).get("FY2022", {})
        for key in ("tradeReceivables", "inventoryNet", "tradePayables", "attributableEquity"):
            self.check(finite(base.get(key)), f"FY2022 baseline {key} missing")
        self.bilingual(base.get("source"), "calculationBaselines.FY2022.source")

        previous_ar = [base.get("tradeReceivables", float("nan"))] + balance["tradeReceivables"][:-1]
        previous_inventory = [base.get("inventoryNet", float("nan"))] + balance["inventoryNet"][:-1]
        previous_ap = [base.get("tradePayables", float("nan"))] + balance["tradePayables"][:-1]
        previous_equity = [base.get("attributableEquity", float("nan"))] + balance["attributableEquity"][:-1]
        for i, year in enumerate(YEARS):
            platform_fields = ("revenueHpc", "revenueSmartphone", "revenueIot", "revenueAutomotive", "revenueDceAndOther")
            platform_sum = sum(income[key][i] for key in platform_fields)
            self.close(platform_sum, income["revenueTotal"][i], 0.11, f"{year} platform revenue sum")
            for field, share_key in zip(platform_fields[:4], ("hpc", "smartphone", "iot", "automotive")):
                self.check(income[field][i] >= 0, f"{year} {field} must be non-negative")
                self.close(rounded(income[field][i] / income["revenueTotal"][i] * 100), details["platformRevenueSharePct"][share_key][i], 0.751, f"{year} {share_key} official amount-to-rounded-share binding")
            dce_other_share = details["platformRevenueSharePct"]["dce"][i] + details["platformRevenueSharePct"]["others"][i]
            self.check(income["revenueDceAndOther"][i] >= 0, f"{year} DCE and other revenue must be non-negative")
            self.close(rounded(income["revenueDceAndOther"][i] / income["revenueTotal"][i] * 100), rounded(dce_other_share), 0.751, f"{year} DCE-plus-other official amount-to-rounded-share binding")
            self.close(income["revenueTotal"][i] - income["costOfSales"][i], income["grossProfit"][i], 0.11, f"{year} gross profit")
            self.close(income["researchAndDevelopmentExp"][i] + income["sgaExp"][i], income["operatingExpensesTotal"][i], 0.11, f"{year} operating expenses")
            self.close(income["grossProfit"][i] - income["operatingExpensesTotal"][i] + income["otherOperatingIncomeExpenseNet"][i], income["operatingProfitEBIT"][i], 0.11, f"{year} operating profit")
            self.close(income["operatingProfitEBIT"][i] + income["nonOperatingIncomeExpenseNet"][i], income["profitBeforeTax"][i], 0.11, f"{year} pretax bridge")
            self.close(income["profitBeforeTax"][i] - income["incomeTaxExpense"][i], income["netProfitConsolidated"][i], 0.11, f"{year} consolidated net profit")
            self.close(income["netProfitConsolidated"][i] - income["nonControllingInterestsProfit"][i], income["netProfitIFRS"][i], 0.11, f"{year} attributable net profit")
            self.close(rounded(income["grossProfit"][i] / income["revenueTotal"][i] * 100), income["grossMarginPct"][i], 0.051, f"{year} gross margin")
            self.close(rounded(income["operatingProfitEBIT"][i] / income["revenueTotal"][i] * 100), income["operatingMarginPct"][i], 0.051, f"{year} EBIT margin")
            components = details["netCashBridgeComponents"]
            current_financial_assets = sum(components[key][i] for key in ("currentFvtplFinancialAssets", "currentFvociFinancialAssets", "currentAmortizedCostFinancialAssets"))
            self.close(current_financial_assets, balance["termDepositsAndShortTermInvestments"][i], 0.11, f"{year} current financial assets sum")
            self.close(components["currentBondsPayable"][i] + components["noncurrentBondsPayable"][i], balance["bondsPayableTotal"][i], 0.11, f"{year} current plus noncurrent bonds")
            self.close(components["currentLeaseLiabilities"][i] + components["noncurrentLeaseLiabilities"][i], balance["leaseLiabilitiesTotal_IFRS16"][i], 0.11, f"{year} current plus noncurrent leases")
            self.close(balance["shortTermLoans"][i] + balance["bondsPayableTotal"][i] + balance["longTermBankLoans"][i], balance["bankBorrowingsTotal"][i], 0.11, f"{year} interest-bearing debt")
            self.close(balance["attributableEquity"][i] + balance["nonControllingInterestsEquity"][i], balance["totalEquity"][i], 0.11, f"{year} equity attribution")
            self.close(balance["totalLiabilities"][i] + balance["totalEquity"][i], balance["totalAssets"][i], 0.11, f"{year} accounting equation")
            self.close(cash["operatingCashFlow_IFRS"][i] - cash["capexPPE"][i], cash["freeCashFlow"][i], 0.11, f"{year} free cash flow")
            net_cash = balance["cashAndEquivalents"][i] + balance["termDepositsAndShortTermInvestments"][i] - balance["bankBorrowingsTotal"][i] - balance["leaseLiabilitiesTotal_IFRS16"][i]
            self.close(net_cash, kpi["netCashTwdMillion"][i], 0.11, f"{year} net cash bridge")
            self.close(rounded(cash["capexPPE"][i] / income["revenueTotal"][i] * 100), kpi["capexToRevenuePct"][i], 0.051, f"{year} CapEx intensity")
            self.close(rounded(income["depreciationAndAmortization"][i] / income["revenueTotal"][i] * 100), kpi["daToRevenuePct"][i], 0.051, f"{year} D&A intensity")
            self.close(rounded(income["researchAndDevelopmentExp"][i] / income["revenueTotal"][i] * 100), kpi["rdToRevenuePct"][i], 0.051, f"{year} R&D intensity")
            self.close(rounded(income["revenueHpc"][i] / income["revenueTotal"][i] * 100), kpi["hpcRevenueSharePct"][i], 0.751, f"{year} HPC official amount-to-rounded-share binding")
            disclosed_customers = customer_details.get(year, {}).get("revenueCustomersAtLeast10Pct", [])
            disclosed_customer_shares = sorted(
                (customer["sharePct"] for customer in disclosed_customers if isinstance(customer, dict) and finite(customer.get("sharePct"))),
                reverse=True,
            ) if isinstance(disclosed_customers, list) else []
            self.check(len(disclosed_customer_shares) >= 2, f"{year} requires at least two disclosed customers with finite shares")
            if disclosed_customer_shares:
                self.close(disclosed_customer_shares[0], kpi["top1CustomerSharePct"][i], 0.001, f"{year} largest customer binding")
            if len(disclosed_customer_shares) >= 2:
                self.close(disclosed_customer_shares[1], kpi["top2CustomerSharePct"][i], 0.001, f"{year} second customer binding")
            self.close(details["waferRevenueShareByNode"]["3nm"][i], kpi["node3nmSharePct"][i], 0.001, f"{year} 3nm binding")
            self.close(details["waferRevenueShareByNode"]["5nm"][i], kpi["node5nmSharePct"][i], 0.001, f"{year} 5nm binding")
            advanced = sum(details["waferRevenueShareByNode"][node][i] for node in ("3nm", "5nm", "7nm"))
            self.close(rounded(advanced), kpi["advancedNodesSharePct"][i], 0.051, f"{year} advanced-node share")
            dio = average(previous_inventory[i], balance["inventoryNet"][i]) / income["costOfSales"][i] * 365
            dso = average(previous_ar[i], balance["tradeReceivables"][i]) / income["revenueTotal"][i] * 365
            dpo = average(previous_ap[i], balance["tradePayables"][i]) / income["costOfSales"][i] * 365
            self.close(rounded(dio), kpi["dioDays"][i], 0.051, f"{year} DIO")
            self.close(rounded(dso), kpi["dsoDays"][i], 0.051, f"{year} DSO")
            self.close(rounded(dpo), kpi["dpoDays"][i], 0.051, f"{year} DPO")
            self.close(rounded(dio + dso - dpo), kpi["cashConversionCycleDays"][i], 0.051, f"{year} cash conversion cycle")
            roe = income["netProfitIFRS"][i] / average(previous_equity[i], balance["attributableEquity"][i]) * 100
            self.close(rounded(roe), kpi["roePct"][i], 0.051, f"{year} average-equity ROE")
            self.check(kpi["adrConversionRatio"][i] == 5, f"{year} ADR conversion ratio must be five ordinary shares per ADR")
            self.check(abs(kpi["ordinaryDilutedSharesMillion"][i] / kpi["adrConversionRatio"][i] - kpi["dilutedSharesMillion"][i]) < 0.5, f"{year} ordinary-to-ADR share conversion must have absolute error <0.5")
            self.close(income["netProfitIFRS"][i] / kpi["ordinaryDilutedSharesMillion"][i], kpi["epsDilutedTwdPerOrdinary"][i], 0.02, f"{year} diluted ordinary EPS")
            eps_adr = kpi["epsDilutedTwdPerOrdinary"][i] * 5 / details["averageUsdTwdExchangeRate"][i]
            self.close(eps_adr, kpi["epsDilutedUsdPerAdr"][i], 0.03, f"{year} diluted USD EPS per ADR")
            for node in ("3nm", "5nm", "7nm", "16nm", "28nm", "mature"):
                self.check(0 <= details["waferRevenueShareByNode"][node][i] <= 100, f"{year} invalid {node} share")
            self.close(rounded(sum(details["waferRevenueShareByNode"][node][i] for node in DETAIL_GROUPS["waferRevenueShareByNode"])), 100.0, 0.051, f"{year} wafer-node shares sum")
            self.close(rounded(sum(details["platformRevenueSharePct"][key][i] for key in DETAIL_GROUPS["platformRevenueSharePct"])), 100.0, 0.051, f"{year} platform shares sum")

        mix = hist.get("revenueMix", [])
        self.check(isinstance(mix, list) and len(mix) == 6, "revenueMix must contain six platform categories")
        self.check([item.get("id") for item in mix] == ["hpc", "smartphone", "iot", "automotive", "dce", "others"], "revenueMix category IDs or order differ")
        self.close(sum(item.get("value", float("nan")) for item in mix), income["revenueTotal"][-1], 0.11, "FY2025 revenueMix sum")
        for index, item in enumerate(mix):
            self.bilingual(item.get("label"), f"revenueMix[{index}].label")
            self.check(finite(item.get("value")) and item["value"] >= 0, f"revenueMix[{index}].value must be non-negative")
        if len(mix) == 6:
            for index, field in enumerate(("revenueHpc", "revenueSmartphone", "revenueIot", "revenueAutomotive")):
                self.close(mix[index].get("value"), income[field][-1], 0.11, f"FY2025 revenueMix {field} binding")
            self.close(mix[4].get("value") + mix[5].get("value"), income["revenueDceAndOther"][-1], 0.11, "FY2025 DCE plus Others binding")
            for index, share_key in ((4, "dce"), (5, "others")):
                self.close(rounded(mix[index]["value"] / income["revenueTotal"][-1] * 100), details["platformRevenueSharePct"][share_key][-1], 0.751, f"FY2025 revenueMix {share_key} official amount-to-rounded-share binding")
        self.close(snapshot["dilutedSharesMillion"], kpi["dilutedSharesMillion"][-1], 0.001, "Snapshot ADR shares binding")
        self.check(abs(kpi["ordinaryDilutedSharesMillion"][-1] / 5 - snapshot["dilutedSharesMillion"]) < 1.0, "ADR snapshot failed mandatory five-for-one guard")
        for key in ("cashAndEquivalents", "termDepositsAndShortTermInvestments", "bankBorrowingsTotal", "leaseLiabilitiesTotal_IFRS16"):
            self.check(len(balance[key]) == 3 and all(finite(x) for x in balance[key]), f"Market-pulse invalid balance field {key}")
        for key in ("revenueTotal", "operatingMarginPct"):
            self.check(len(income[key]) == 3 and all(finite(x) for x in income[key]), f"Market-pulse invalid income field {key}")

        self.validate_forensics(income, balance, cash, kpi)
        self.validate_moat()
        self.validate_dcf(income, kpi, snapshot)
        self.validate_management()
        self.validate_sources()

    def validate_forensics(self, income, balance, cash, kpi):
        checks = self.data.get("forensicChecks", [])
        self.check(isinstance(checks, list) and len(checks) == 6, "forensicChecks must contain exactly six items")
        self.check([item.get("id") for item in checks] == EXPECTED_CHECKS, "forensic check IDs or order differ")
        metric_sources = {
            "capexPPE": cash["capexPPE"], "revenueTotal": income["revenueTotal"],
            "top10CustomersSharePct": kpi["top10CustomersSharePct"],
            "top1CustomerSharePct": kpi["top1CustomerSharePct"],
            "top2CustomerSharePct": kpi["top2CustomerSharePct"],
            "depreciationAndAmortization": income["depreciationAndAmortization"],
            "advancedNodesSharePct": kpi["advancedNodesSharePct"],
            "freeCashFlow": cash["freeCashFlow"], "dividendsPaid": cash["dividendsPaid"],
            "netCashTwdMillion": kpi["netCashTwdMillion"], "attributableEquity": balance["attributableEquity"],
        }
        formulas = {
            "foundry_capex_intensity": lambda m, i: m["capexPPE"][i] / m["revenueTotal"][i] * 100,
            "foundry_customer_concentration": lambda m, i: m["top10CustomersSharePct"][i],
            "foundry_depreciation_wall": lambda m, i: m["depreciationAndAmortization"][i] / m["revenueTotal"][i] * 100,
            "foundry_advanced_node_moat": lambda m, i: m["advancedNodesSharePct"][i],
            "foundry_fcf_dividend_coverage": lambda m, i: m["freeCashFlow"][i] / m["dividendsPaid"][i] * 100,
            "foundry_net_cash_fortress": lambda m, i: m["netCashTwdMillion"][i] / m["attributableEquity"][i] * 100,
        }
        expected_metrics = {
            "foundry_capex_intensity": {"capexPPE", "revenueTotal"},
            "foundry_customer_concentration": {"top10CustomersSharePct", "top1CustomerSharePct", "top2CustomerSharePct"},
            "foundry_depreciation_wall": {"depreciationAndAmortization", "revenueTotal"},
            "foundry_advanced_node_moat": {"advancedNodesSharePct"},
            "foundry_fcf_dividend_coverage": {"freeCashFlow", "dividendsPaid"},
            "foundry_net_cash_fortress": {"netCashTwdMillion", "attributableEquity"},
        }
        for item in checks:
            cid = item["id"]
            for key in ("name", "calculation", "source"):
                self.bilingual(item.get(key), f"forensicChecks.{cid}.{key}")
            self.validate_executive_sentences(item.get("cpaCommentary"), f"forensicChecks.{cid}.cpaCommentary")
            self.check(item.get("direction") in ("higher", "lower"), f"{cid} invalid direction")
            self.check(item.get("unit") == "pct", f"{cid} unit must be pct")
            metrics = item.get("metrics", {})
            self.check(set(metrics) == expected_metrics[cid], f"{cid} metrics must exactly match the mandated inputs")
            self.series(item.get("valuesByYear"), f"forensicChecks.{cid}.valuesByYear")
            for key, values in metrics.items():
                self.series(values, f"forensicChecks.{cid}.metrics.{key}")
                self.check(key in metric_sources, f"{cid}.{key} lacks an audited source binding")
                if key in metric_sources:
                    self.check(values == metric_sources[key], f"{cid}.{key} differs from its audited series")
            for i, year in enumerate(YEARS):
                value = formulas[cid](metrics, i)
                self.close(item["valuesByYear"][i], rounded(value), 0.051, f"{cid} {year} recomputation")
            self.close(item["latestValue"], item["valuesByYear"][2], 0.0001, f"{cid} latestValue must bind FY2025")
            self.check(item["status"] == traffic_light(item["latestValue"], item["direction"], item["thresholds"]), f"{cid} status mismatch")
            green = item["thresholds"].get("green")
            yellow = item["thresholds"].get("yellow")
            self.check(finite(green) and finite(yellow), f"{cid} thresholds must be finite")
            if item["direction"] == "lower":
                self.check(green < yellow, f"{cid} lower-is-better thresholds must be ascending")
            else:
                self.check(green > yellow, f"{cid} higher-is-better thresholds must be descending")

    def validate_moat(self):
        moat = self.data.get("behavioralMoat", [])
        self.check(isinstance(moat, list) and len(moat) == 3, "behavioralMoat must contain three cards")
        self.check(len({item.get("id") for item in moat}) == 3, "behavioralMoat IDs must be unique")
        for index, item in enumerate(moat):
            for key in ("title", "financialImpact", "source"):
                self.bilingual(item.get(key), f"behavioralMoat[{index}].{key}")
            self.validate_executive_sentences(item.get("psychologyLogic"), f"behavioralMoat[{index}].psychologyLogic")

    def validate_dcf(self, income, kpi, snapshot):
        a = self.data.get("dcfAssumptionsBase", {})
        self.check(a.get("valuationModel") == "fcff", "valuationModel must be fcff")
        self.check(a.get("projectionYears") == 5, "projectionYears must be five")
        ranges = {
            "revenueCagr5YrBasePct": (10.0, 14.0), "grossMarginTargetPct": (54.0, 57.0),
            "ebitMarginTargetPct": (43.0, 48.0), "effectiveTaxRatePct": (15.0, 17.5),
            "capexPctOfRevenue": (26.0, 33.0), "daPctOfRevenue": (18.0, 23.0),
            "nwcChangePctOfRevenueDelta": (2.0, 5.0), "waccBasePct": (9.5, 10.8),
        }
        for key, (low, high) in ranges.items():
            self.check(finite(a.get(key)) and low <= a[key] <= high, f"DCF assumption {key} outside mandate range")
        self.check(a.get("terminalGrowthPct") == 3.5, "terminalGrowthPct must be 3.5")
        self.check(a["waccBasePct"] > a["terminalGrowthPct"], "WACC must exceed terminal growth")
        self.check(a.get("comparableMultiples", {}).get("targetPERange") == [16.0, 22.0], "Target PE range mismatch")
        self.check(a.get("comparableMultiples", {}).get("targetEvEbitdaRange") == [9.0, 13.0], "Target EV/EBITDA range mismatch")
        expected_peers = ["United Microelectronics (UMC.US)", "GlobalFoundries (GFS.US)", "SMIC (0981.HK)", "ASML Holding (ASML.US)"]
        self.check(a.get("comparableMultiples", {}).get("peers") == expected_peers, "Comparable peers or order differ from the mandate")

        n = a["projectionYears"]
        base_revenue = income["revenueTotal"][-1]
        base_margin = income["operatingMarginPct"][-1]
        previous_revenue = base_revenue
        explicit_pv = 0.0
        rows = []
        for year in range(1, n + 1):
            revenue = base_revenue * (1 + a["revenueCagr5YrBasePct"] / 100) ** year
            margin = base_margin + (a["ebitMarginTargetPct"] - base_margin) * year / n
            ebit = revenue * margin / 100
            nopat = ebit * (1 - a["effectiveTaxRatePct"] / 100)
            da = revenue * a["daPctOfRevenue"] / 100
            capex = revenue * a["capexPctOfRevenue"] / 100
            nwc = (revenue - previous_revenue) * a["nwcChangePctOfRevenueDelta"] / 100
            fcff = nopat + da - capex - nwc
            discount_factor = 1 / (1 + a["waccBasePct"] / 100) ** year
            pv = fcff * discount_factor
            rows.append({"fcff": fcff, "discountFactor": discount_factor, "pv": pv})
            explicit_pv += pv
            previous_revenue = revenue
        terminal_value = rows[-1]["fcff"] * (1 + a["terminalGrowthPct"] / 100) / (a["waccBasePct"] / 100 - a["terminalGrowthPct"] / 100)
        pv_terminal = terminal_value * rows[-1]["discountFactor"]
        enterprise_value = explicit_pv + pv_terminal
        net_cash = kpi["netCashTwdMillion"][-1]
        equity_value = enterprise_value + net_cash
        per_share = equity_value / snapshot["dilutedSharesMillion"] * self.data["meta"]["fxRateRmbToHkd"]
        upside = (per_share / snapshot["referenceSharePriceHkd"] - 1) * 100

        base = a.get("baseCaseValuation", {})
        expected = {
            "explicitPeriodPvTwdMillion": explicit_pv, "terminalValueTwdMillion": terminal_value,
            "pvTerminalValueTwdMillion": pv_terminal, "enterpriseValueTwdMillion": enterprise_value,
            "netCashTwdMillion": net_cash, "equityValueTwdMillion": equity_value,
        }
        for key, value in expected.items():
            self.close(base.get(key), rounded(value), 0.051, f"DCF {key}")
        self.close(base.get("perShareUsdAdr"), rounded(per_share, 2), 0.0011, "DCF USD value per ADR")
        self.close(base.get("referenceSharePriceUsdAdr"), snapshot["referenceSharePriceHkd"], 0.0001, "DCF reference ADR close")
        self.close(base.get("upsideDownsidePct"), rounded(upside), 0.051, "DCF upside/downside")
        self.bilingual(a.get("rationale"), "dcfAssumptionsBase.rationale")
        for lang in ("zh", "en"):
            text = a.get("rationale", {}).get(lang, "")
            for value in (explicit_pv, pv_terminal, enterprise_value, net_cash, equity_value):
                self.check(has_number(text, value, 1), f"rationale.{lang} omits valuation number {value:.1f}")
            self.check(f"{per_share:.2f}" in text, f"rationale.{lang} omits USD/ADR value")
            self.check(f"{snapshot['referenceSharePriceHkd']:.2f}" in text, f"rationale.{lang} omits reference close")
            self.check("不构成投资建议" in text if lang == "zh" else "not investment advice" in text.lower(), f"rationale.{lang} lacks research-only disclaimer")

    def validate_management(self):
        management = self.data.get("managementCredibility", {})
        promises = management.get("promises", [])
        self.check(10 <= len(promises) <= 14, "management promises must contain 10-14 items")
        self.check(len({item.get("id") for item in promises}) == len(promises), "management promise IDs must be unique")
        score_map = {"exceeded": 100, "met": 100, "partial": 50, "missed": 0, "delayed": 0}
        scores = []
        for index, item in enumerate(promises):
            for key in ("dateOrReportMade", "executive", "category", "promiseStatement", "targetPeriod", "targetMetric", "actualResult", "sourcePromise", "sourceActual", "verificationNote", "scoringMethod"):
                self.bilingual(item.get(key), f"managementCredibility.promises[{index}].{key}")
            status = item.get("status")
            self.check(status in score_map or status in ("ongoing", "pending"), f"invalid management status {status}")
            self.check(item.get("achievementRatioPct") is None, f"promise {item.get('id')} must keep achievementRatioPct null")
            self.check(item.get("evidenceTier") == "T1", f"promise {item.get('id')} must be Tier-1")
            if status in score_map:
                scores.append(score_map[status])
        self.check(bool(scores), "no scored management promises")
        expected = rounded(sum(scores) / len(scores)) if scores else 0.0
        self.close(management.get("overallScorePct"), expected, 0.051, "management credibility score")
        self.bilingual(management.get("verdict"), "managementCredibility.verdict")
        required_promises = {
            "long_term_gross_margin_floor": "ongoing",
            "fy2023_capex_guidance": "missed",
            "fy2024_capex_guidance": "met",
            "fy2025_capex_guidance": "met",
            "fy2026_capex_guidance": "ongoing",
            "n3e_volume_production_2023h2": "met",
            "n2_volume_production_2025": "met",
            "arizona_fab1_n4_volume_production": "partial",
            "arizona_fab2_3nm_volume_production": "delayed",
            "kumamoto_jasm_fab1_volume_production": "met",
            "ai_accelerator_revenue_cagr_2024_2029": "ongoing",
            "cash_dividend_per_share_2024": "exceeded",
            "cash_dividend_per_share_2026": "ongoing",
            "total_usd_revenue_cagr_2024_2029": "ongoing",
        }
        actual_promises = {item.get("id"): item.get("status") for item in promises}
        self.check(actual_promises == required_promises, "Management commitments must cover the fourteen mandated topics with evidence-based statuses")

    def validate_sources(self):
        baselines = self.data.get("calculationBaselines", {})
        for key, value in baselines.items():
            if key != "FY2022":
                self.bilingual(value, f"calculationBaselines.{key}")
        sources = self.data.get("evidenceSources", [])
        self.check(isinstance(sources, list) and len(sources) >= 8, "evidenceSources must list official reports and market sources")
        urls = []
        for index, item in enumerate(sources):
            self.bilingual(item.get("title"), f"evidenceSources[{index}].title")
            self.bilingual(item.get("scope"), f"evidenceSources[{index}].scope")
            url = item.get("url", "")
            self.check(url.startswith("https://"), f"evidenceSources[{index}] URL must be HTTPS")
            self.check(not re.search(r"[?&](?:utm_|fbclid|gclid)", url, re.I), f"evidenceSources[{index}] tracking URL")
            urls.append(url)
        self.check(len(urls) == len(set(urls)), "evidenceSources URLs must be unique")
        for accession in ("000162828026025362", "000119312525083423", "000119312524099840"):
            self.check(any(accession in url for url in urls), f"SEC archive source {accession} missing")
        for marker in ("4Q24", "4Q25", "1Q26", "2Q26", "3Q26"):
            self.check(any(
                marker in f"{item.get('title', {}).get('en', '')} {item.get('scope', {}).get('en', '')}"
                and "investor.tsmc.com" in item.get("url", "")
                for item in sources
            ), f"Official TSMC earnings evidence {marker} missing")
        self.check(any("investor.tsmc.com" in url for url in urls), "TSMC official investor-relations evidence missing")
        self.check(any("finance.yahoo.com" in url and "TSM" in url for url in urls), "Yahoo TSM market source missing")
        self.check(any("finance.yahoo.com" in url and "TWD=X" in url for url in urls), "Yahoo USD/TWD source missing")


class TsmValidationTest(unittest.TestCase):
    def test_complete_package(self):
        raw = DATA_PATH.read_text(encoding="utf-8")
        data = json.loads(raw, parse_constant=reject_constant)
        validator = Validator(data, raw)
        validator.run()
        if validator.errors:
            self.fail("\n".join(validator.errors))
        print(f"VALIDATION PASS: {validator.count} checks")
        print(f"Bilingual objects: {validator.bilingual_objects}; numeric annual arrays: {validator.numeric_arrays}")
        print("TSM.US Schema v2.0, IFRS statements, net cash, ADR/FX bridge, six forensic checks, FCFF DCF and management scoring all passed.")


if __name__ == "__main__":
    unittest.main(verbosity=2)
