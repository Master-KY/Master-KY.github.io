#!/usr/bin/env python3
"""Pocket Toolkit 标准库验收：JSON Schema、双语键与独立金融公式参考向量。"""

from __future__ import annotations

import ast
import json
import math
import re
import unittest
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
MARKET_PULSE_PATH = ROOT / "data" / "market-pulse.json"
I18N_PATH = ROOT / "assets" / "js" / "ui" / "i18n.js"
TOOLS_JS_PATH = ROOT / "assets" / "js" / "engines" / "tools.js"
HTML_PATHS = (
    ROOT / "index.html",
    ROOT / "tools" / "index.html",
    ROOT / "workbench" / "index.html",
)

UNIT_MULTIPLIERS = {
    "raw": 1,
    "thousand": 10**3,
    "million": 10**6,
    "yi": 10**8,
    "billion": 10**9,
}
CURRENCIES = ("RMB", "HKD", "USD", "JPY")
COMMON_UNIT_NAMES = {
    "RMB": ("million", "yi"),
    "HKD": ("million", "yi"),
    "USD": ("million", "billion"),
    "JPY": ("million", "yi"),
}
COMMON_UNIT_LABELS = {
    ("RMB", "million"): {"zh": "百万元人民币", "en": "RMB million"},
    ("RMB", "yi"): {"zh": "亿元人民币", "en": "RMB 100 million"},
    ("HKD", "million"): {"zh": "百万港元", "en": "HKD million"},
    ("HKD", "yi"): {"zh": "亿港元", "en": "HKD 100 million"},
    ("USD", "million"): {"zh": "百万美元", "en": "USD million"},
    ("USD", "billion"): {"zh": "十亿美元", "en": "USD billion"},
    ("JPY", "million"): {"zh": "百万日元", "en": "JPY million"},
    ("JPY", "yi"): {"zh": "亿日元", "en": "JPY 100 million"},
}


def _reject_json_constant(value: str) -> None:
    raise ValueError(f"JSON contains non-finite constant: {value}")


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("JSON contains duplicate object keys")
    return result


def load_json_strict(path: Path) -> Any:
    return json.loads(
        path.read_text(encoding="utf-8-sig"),
        parse_constant=_reject_json_constant,
        object_pairs_hook=_reject_duplicate_keys,
    )


def is_finite_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


# 以下参考公式只依赖任务书中的数学定义，不读取或执行 tools.js。
def reference_convert_filing_amount(
    *, amount: float, from_currency: str, from_unit: str, fx_rates_to_usd: dict[str, float]
) -> dict[str, Any]:
    raw_usd = amount * UNIT_MULTIPLIERS[from_unit] / fx_rates_to_usd[from_currency]
    targets = []
    for currency in CURRENCIES:
        raw_value = raw_usd * fx_rates_to_usd[currency]
        common_units = [
            {
                "unit": unit,
                "value": raw_value / UNIT_MULTIPLIERS[unit],
                "label": dict(COMMON_UNIT_LABELS[(currency, unit)]),
            }
            for unit in COMMON_UNIT_NAMES[currency]
        ]
        targets.append({"currency": currency, "rawValue": raw_value, "commonUnits": common_units})
    return {"rawUsd": raw_usd, "targets": targets}


def reference_store_breakeven(
    *,
    monthly_rent: float,
    monthly_labor: float,
    monthly_other_fixed: float = 0,
    avg_order_value: float,
    gross_margin_pct: float,
    operating_days_per_month: float = 30,
    initial_capex: float = 0,
    simulated_daily_orders: float | None = None,
) -> dict[str, Any]:
    fixed_total = monthly_rent + monthly_labor + monthly_other_fixed
    unit_contribution = avg_order_value * gross_margin_pct / 100
    monthly_orders = fixed_total / unit_contribution
    daily_exact = monthly_orders / operating_days_per_month
    result = {
        "fixedTotal": fixed_total,
        "unitContribution": unit_contribution,
        "monthlyBreakevenOrders": monthly_orders,
        "dailyBreakevenOrdersExact": daily_exact,
        "dailyBreakevenOrdersCeil": math.ceil(daily_exact),
        "dailyLandlordOrders": math.ceil(monthly_rent / operating_days_per_month / unit_contribution),
        "monthlyNetProfit": None,
        "paybackMonths": None,
        "canPayback": False,
    }
    if simulated_daily_orders is not None:
        monthly_net_profit = (
            simulated_daily_orders * operating_days_per_month * unit_contribution - fixed_total
        )
        can_payback = initial_capex > 0 and monthly_net_profit > 0
        result.update(
            monthlyNetProfit=monthly_net_profit,
            paybackMonths=initial_capex / monthly_net_profit if can_payback else None,
            canPayback=can_payback,
        )
    return result


def reference_reverse_dcf_multiple(
    growth: float,
    discount_rate: float,
    terminal_growth: float,
    years: int,
    conversion_ratio: float,
) -> float:
    explicit = sum(
        conversion_ratio * (1 + growth) ** year / (1 + discount_rate) ** year
        for year in range(1, years + 1)
    )
    terminal = (
        conversion_ratio
        * (1 + growth) ** years
        * (1 + terminal_growth)
        / ((discount_rate - terminal_growth) * (1 + discount_rate) ** years)
    )
    return explicit + terminal


def reference_expectation_tier(implied_cagr_pct: float) -> str:
    if implied_cagr_pct < 10:
        return "conservative"
    if implied_cagr_pct <= 25:
        return "moderate"
    return "aggressive"


def reference_solve_implied_growth(
    *,
    current_multiple: float,
    discount_rate_pct: float,
    terminal_growth_pct: float = 3.0,
    high_growth_years: int = 5,
    fcf_conversion_ratio: float = 1.0,
) -> dict[str, Any]:
    low, high = -0.90, 5.00
    low_multiple = reference_reverse_dcf_multiple(
        low, discount_rate_pct / 100, terminal_growth_pct / 100, high_growth_years, fcf_conversion_ratio
    )
    high_multiple = reference_reverse_dcf_multiple(
        high, discount_rate_pct / 100, terminal_growth_pct / 100, high_growth_years, fcf_conversion_ratio
    )
    if low_multiple > high_multiple or not low_multiple <= current_multiple <= high_multiple:
        raise ValueError("currentMultiple is outside the bisection bracket")
    for _ in range(70):
        midpoint = (low + high) / 2
        midpoint_multiple = reference_reverse_dcf_multiple(
            midpoint,
            discount_rate_pct / 100,
            terminal_growth_pct / 100,
            high_growth_years,
            fcf_conversion_ratio,
        )
        if midpoint_multiple < current_multiple:
            low = midpoint
        else:
            high = midpoint
    growth = (low + high) / 2
    implied_cagr_pct = growth * 100
    # 与 JS 一致：只把 10/25 边界上 1e-10 个百分点以内的 IEEE-754 噪声归一到边界。
    if abs(implied_cagr_pct - 10) <= 1e-10:
        implied_cagr_pct = 10
    elif abs(implied_cagr_pct - 25) <= 1e-10:
        implied_cagr_pct = 25
    return {
        "impliedCagrPct": implied_cagr_pct,
        "profitMultiplierYearN": (1 + growth) ** high_growth_years,
        "expectationTier": reference_expectation_tier(implied_cagr_pct),
    }


def reference_calculate_cagr(*, start_value: float, end_value: float, years: float) -> dict[str, float]:
    total_multiple = end_value / start_value
    return {
        "cagrPct": (total_multiple ** (1 / years) - 1) * 100,
        "totalMultiple": total_multiple,
    }


def reference_project_cagr(*, start_value: float, cagr_pct: float, years: int) -> list[dict[str, float]]:
    return [
        {"year": year, "value": start_value * (1 + cagr_pct / 100) ** year}
        for year in range(years + 1)
    ]


class MarketPulseSchemaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.data = load_json_strict(MARKET_PULSE_PATH)

    def test_required_root_fields_and_market_status(self) -> None:
        required = {
            "schemaVersion",
            "updatedAtUtc",
            "updatedAtHkt",
            "marketStatus",
            "sourceNote",
            "fxRatesToUsd",
            "macroAnchors",
            "equities",
        }
        self.assertTrue(required <= self.data.keys())
        self.assertEqual(self.data["schemaVersion"], "1.0")
        self.assertIsInstance(self.data["updatedAtUtc"], str)
        self.assertTrue(self.data["updatedAtUtc"].strip())
        self.assertIsInstance(self.data["updatedAtHkt"], str)
        self.assertTrue(self.data["updatedAtHkt"].strip())
        status = self.data["marketStatus"]
        self.assertTrue({"code", "label"} <= status.keys())
        self.assertIsInstance(status["code"], str)
        self.assertTrue(status["code"].strip())

    def test_fx_rates_are_complete_positive_finite_numbers(self) -> None:
        rates = self.data["fxRatesToUsd"]
        self.assertEqual(set(rates), set(CURRENCIES))
        for currency in CURRENCIES:
            with self.subTest(currency=currency):
                self.assertTrue(is_finite_number(rates[currency]))
                self.assertGreater(rates[currency], 0)

    def test_five_macro_anchors_have_complete_schema(self) -> None:
        anchors = self.data["macroAnchors"]
        self.assertIsInstance(anchors, list)
        self.assertEqual(len(anchors), 5)
        self.assertEqual(
            {anchor["id"] for anchor in anchors},
            {"us10y", "hsi", "sp500", "fx_cross", "vix"},
        )
        required = {
            "id",
            "symbol",
            "name",
            "roleNote",
            "value",
            "displayValue",
            "changeAbs",
            "changePct",
            "changeDisplay",
            "direction",
        }
        for anchor in anchors:
            with self.subTest(anchor=anchor.get("id")):
                self.assertTrue(required <= anchor.keys())
                self.assertTrue(is_finite_number(anchor["value"]))
                self.assertTrue(is_finite_number(anchor["changeAbs"]))
                self.assertTrue(anchor["changePct"] is None or is_finite_number(anchor["changePct"]))
                self.assertIn(anchor["direction"], {"up", "down", "flat"})
                for key in ("id", "symbol", "displayValue", "changeDisplay"):
                    self.assertIsInstance(anchor[key], str)
                    self.assertTrue(anchor[key].strip())

    def test_equities_and_pop_mart_are_complete(self) -> None:
        equities = self.data["equities"]
        self.assertIn("9992.HK", equities)
        required = {"ticker", "yfinanceSymbol", "currency", "price", "changePct", "updatedAtHkt"}
        for ticker, equity in equities.items():
            with self.subTest(ticker=ticker):
                self.assertTrue(required <= equity.keys())
                self.assertEqual(equity["ticker"], ticker)
                self.assertTrue(is_finite_number(equity["price"]))
                self.assertGreater(equity["price"], 0)
                self.assertTrue(is_finite_number(equity["changePct"]))
                for key in ("yfinanceSymbol", "currency", "updatedAtHkt"):
                    self.assertIsInstance(equity[key], str)
                    self.assertTrue(equity[key].strip())

    def test_every_bilingual_object_has_two_nonempty_languages(self) -> None:
        checked = 0

        def visit(value: Any, path: str) -> None:
            nonlocal checked
            if isinstance(value, dict):
                if "zh" in value or "en" in value:
                    with self.subTest(bilingual_path=path):
                        self.assertIn("zh", value)
                        self.assertIn("en", value)
                        for language in ("zh", "en"):
                            self.assertIsInstance(value[language], str)
                            self.assertTrue(value[language].strip())
                        checked += 1
                for key, child in value.items():
                    visit(child, f"{path}.{key}")
            elif isinstance(value, list):
                for index, child in enumerate(value):
                    visit(child, f"{path}[{index}]")

        visit(self.data, "$")
        self.assertGreater(checked, 0)


class IndependentFormulaVectorTests(unittest.TestCase):
    def assert_nested_almost_equal(self, actual: Any, expected: Any, places: int = 10) -> None:
        if isinstance(expected, dict):
            self.assertEqual(actual.keys(), expected.keys())
            for key in expected:
                self.assert_nested_almost_equal(actual[key], expected[key], places)
        elif isinstance(expected, list):
            self.assertEqual(len(actual), len(expected))
            for actual_item, expected_item in zip(actual, expected):
                self.assert_nested_almost_equal(actual_item, expected_item, places)
        elif isinstance(expected, (int, float)) and not isinstance(expected, bool):
            self.assertAlmostEqual(actual, expected, places=places)
        else:
            self.assertEqual(actual, expected)

    def test_unit_multipliers(self) -> None:
        # 预期精确值：raw=1、thousand=1,000、million=1,000,000、yi=100,000,000、billion=1,000,000,000。
        self.assertEqual(
            UNIT_MULTIPLIERS,
            {"raw": 1, "thousand": 1_000, "million": 1_000_000, "yi": 100_000_000, "billion": 1_000_000_000},
        )

    def test_filing_conversion_standard_vector(self) -> None:
        # USD 2 billion；USD/HKD=8、USD/RMB=4、USD/JPY=100。
        # 预期精确值：rawUsd=2,000,000,000；RMB=8 billion、HKD=16 billion、JPY=200 billion。
        result = reference_convert_filing_amount(
            amount=2,
            from_currency="USD",
            from_unit="billion",
            fx_rates_to_usd={"RMB": 4, "HKD": 8, "USD": 1, "JPY": 100},
        )
        self.assertEqual(result["rawUsd"], 2_000_000_000)
        self.assertEqual([target["currency"] for target in result["targets"]], list(CURRENCIES))
        expected_raw = {"RMB": 8_000_000_000, "HKD": 16_000_000_000, "USD": 2_000_000_000, "JPY": 200_000_000_000}
        # 常用单位精确值依次为 RMB (8,000m, 80亿)、HKD (16,000m, 160亿)、USD (2,000m, 2bn)、JPY (200,000m, 2,000亿)。
        expected_common = {
            "RMB": (8_000, 80),
            "HKD": (16_000, 160),
            "USD": (2_000, 2),
            "JPY": (200_000, 2_000),
        }
        for target in result["targets"]:
            currency = target["currency"]
            self.assertEqual(target["rawValue"], expected_raw[currency])
            self.assertEqual([item["unit"] for item in target["commonUnits"]], list(COMMON_UNIT_NAMES[currency]))
            self.assertEqual([item["value"] for item in target["commonUnits"]], list(expected_common[currency]))
            for item in target["commonUnits"]:
                self.assertEqual(item["label"].keys(), {"zh", "en"})
                self.assertTrue(item["label"]["zh"] and item["label"]["en"])

    def test_store_breakeven_standard_vector(self) -> None:
        # 固定成本=60,000+40,000+20,000=120,000；单位贡献=100×60%=60。
        # 精确预期：月保本 2,000 单；日保本 66.666…/67 单；房东单量 ceil(2,000/60)=34。
        # 模拟 100 单/日：月净利 60,000；初始投入 300,000 的回本期恰好 5 个月。
        result = reference_store_breakeven(
            monthly_rent=60_000,
            monthly_labor=40_000,
            monthly_other_fixed=20_000,
            avg_order_value=100,
            gross_margin_pct=60,
            operating_days_per_month=30,
            initial_capex=300_000,
            simulated_daily_orders=100,
        )
        self.assertEqual(result["fixedTotal"], 120_000)
        self.assertEqual(result["unitContribution"], 60)
        self.assertEqual(result["monthlyBreakevenOrders"], 2_000)
        self.assertAlmostEqual(result["dailyBreakevenOrdersExact"], 200 / 3)
        self.assertEqual(result["dailyBreakevenOrdersCeil"], 67)
        self.assertEqual(result["dailyLandlordOrders"], 34)
        self.assertEqual(result["monthlyNetProfit"], 60_000)
        self.assertEqual(result["paybackMonths"], 5)
        self.assertIs(result["canPayback"], True)

    def test_store_breakeven_loss_cannot_pay_back(self) -> None:
        # 0 单/日的精确预期：月净亏 120,000；paybackMonths=None、canPayback=False。
        result = reference_store_breakeven(
            monthly_rent=60_000,
            monthly_labor=40_000,
            monthly_other_fixed=20_000,
            avg_order_value=100,
            gross_margin_pct=60,
            initial_capex=300_000,
            simulated_daily_orders=0,
        )
        self.assertEqual(result["monthlyNetProfit"], -120_000)
        self.assertIsNone(result["paybackMonths"])
        self.assertIs(result["canPayback"], False)

    def test_reverse_dcf_standard_vector(self) -> None:
        # r=10%、g_term=3%、N=5、c=1，g=20% 时 M(g)=29.274932430454577。
        # 70 次二分后的精确目标：impliedCagrPct=20%、profitMultiplierYearN=1.2^5=2.48832、moderate。
        result = reference_solve_implied_growth(
            current_multiple=29.274932430454577,
            discount_rate_pct=10,
            terminal_growth_pct=3,
            high_growth_years=5,
            fcf_conversion_ratio=1,
        )
        self.assertAlmostEqual(result["impliedCagrPct"], 20, places=10)
        self.assertAlmostEqual(result["profitMultiplierYearN"], 2.48832, places=10)
        self.assertEqual(result["expectationTier"], "moderate")

    def test_expectation_tier_boundaries(self) -> None:
        # 精确边界：9.999… conservative；10 与 25（含）moderate；25 以上 aggressive。
        self.assertEqual(reference_expectation_tier(9.999999), "conservative")
        self.assertEqual(reference_expectation_tier(10), "moderate")
        self.assertEqual(reference_expectation_tier(25), "moderate")
        self.assertEqual(reference_expectation_tier(25.000001), "aggressive")

    def test_reverse_dcf_exact_tier_boundaries_survive_bisection_rounding(self) -> None:
        # 由精确 g=10% 与 g=25% 构造目标倍数；二分浮点结果仍须归入 inclusive moderate。
        for growth in (0.10, 0.25):
            with self.subTest(growth=growth):
                target = reference_reverse_dcf_multiple(growth, 0.10, 0.03, 5, 1.0)
                result = reference_solve_implied_growth(
                    current_multiple=target,
                    discount_rate_pct=10,
                    terminal_growth_pct=3,
                    high_growth_years=5,
                )
                self.assertAlmostEqual(result["impliedCagrPct"], growth * 100, places=10)
                self.assertEqual(result["expectationTier"], "moderate")

    def test_cagr_standard_vector(self) -> None:
        # 100 以 20% 复合增长 5 年为 248.832；总倍数精确为 2.48832，CAGR 为 20%。
        result = reference_calculate_cagr(start_value=100, end_value=248.832, years=5)
        self.assertAlmostEqual(result["cagrPct"], 20, places=10)
        self.assertEqual(result["totalMultiple"], 2.48832)

    def test_cagr_projection_includes_year_zero(self) -> None:
        # 精确逐年值：100、120、144、172.8、207.36、248.832（year=0…5）。
        result = reference_project_cagr(start_value=100, cagr_pct=20, years=5)
        self.assertEqual([row["year"] for row in result], [0, 1, 2, 3, 4, 5])
        expected_values = [100, 120, 144, 172.8, 207.36, 248.832]
        for row, expected in zip(result, expected_values):
            self.assertAlmostEqual(row["value"], expected, places=10)


class I18nAttributeParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.keys: set[str] = set()
        self.empty_attributes: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        for name, value in attrs:
            if name in {"data-i18n", "data-i18n-html"}:
                if value and value.strip():
                    self.keys.add(value.strip())
                else:
                    self.empty_attributes.append(f"<{tag}> {name}")


def extract_javascript_block(source: str, language: str) -> str:
    match = re.search(rf"(?m)^[ \t]{{2}}{re.escape(language)}[ \t]*:[ \t]*\{{", source)
    if not match:
        raise AssertionError(f"Cannot locate messages.{language} block")
    opening = source.find("{", match.start())
    depth = 0
    quote: str | None = None
    escaped = False
    line_comment = False
    block_comment = False
    index = opening
    while index < len(source):
        char = source[index]
        next_char = source[index + 1] if index + 1 < len(source) else ""
        if line_comment:
            if char == "\n":
                line_comment = False
        elif block_comment:
            if char == "*" and next_char == "/":
                block_comment = False
                index += 1
        elif quote:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == quote:
                quote = None
        elif char == "/" and next_char == "/":
            line_comment = True
            index += 1
        elif char == "/" and next_char == "*":
            block_comment = True
            index += 1
        elif char in {'"', "'", "`"}:
            quote = char
        elif char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return source[opening + 1 : index]
        index += 1
    raise AssertionError(f"Unclosed messages.{language} block")


def parse_i18n_keys(block: str) -> tuple[list[str], list[str]]:
    entry_pattern = re.compile(
        r"(?m)^[ \t]*([A-Za-z_$][A-Za-z0-9_$]*|\"(?:\\.|[^\"\\])*\"|'(?:\\.|[^'\\])*')[ \t]*:[ \t]*([^\n]*)$"
    )
    keys: list[str] = []
    empty_values: list[str] = []
    for match in entry_pattern.finditer(block):
        raw_key, raw_value = match.groups()
        key = ast.literal_eval(raw_key) if raw_key[0] in {'"', "'"} else raw_key
        keys.append(key)
        if re.fullmatch(r"(['\"])\1,?", raw_value.strip()):
            empty_values.append(key)
    return keys, empty_values


class I18nStaticScanTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        source = I18N_PATH.read_text(encoding="utf-8-sig")
        cls.dictionaries = {}
        for language in ("zh", "en"):
            keys, empty_values = parse_i18n_keys(extract_javascript_block(source, language))
            cls.dictionaries[language] = {"keys": keys, "empty_values": empty_values}

    def test_dictionary_keys_are_symmetric_unique_and_nonempty(self) -> None:
        zh = self.dictionaries["zh"]
        en = self.dictionaries["en"]
        self.assertEqual(len(zh["keys"]), len(set(zh["keys"])), "Duplicate zh dictionary keys")
        self.assertEqual(len(en["keys"]), len(set(en["keys"])), "Duplicate en dictionary keys")
        self.assertEqual(zh["empty_values"], [], "Empty zh translations")
        self.assertEqual(en["empty_values"], [], "Empty en translations")
        self.assertEqual(set(zh["keys"]) - set(en["keys"]), set(), "Keys missing from en")
        self.assertEqual(set(en["keys"]) - set(zh["keys"]), set(), "Keys missing from zh")

    def test_all_three_html_pages_reference_existing_bilingual_keys(self) -> None:
        zh_keys = set(self.dictionaries["zh"]["keys"])
        en_keys = set(self.dictionaries["en"]["keys"])
        for path in HTML_PATHS:
            with self.subTest(page=path.relative_to(ROOT).as_posix()):
                self.assertTrue(path.is_file(), f"Missing HTML file: {path}")
                if not path.is_file():
                    continue
                parser = I18nAttributeParser()
                parser.feed(path.read_text(encoding="utf-8-sig"))
                parser.close()
                self.assertEqual(parser.empty_attributes, [])
                self.assertEqual(parser.keys - zh_keys, set(), "HTML keys missing from zh")
                self.assertEqual(parser.keys - en_keys, set(), "HTML keys missing from en")


class ToolsSourceContractTests(unittest.TestCase):
    def test_required_exports_and_zero_dom_dependencies(self) -> None:
        source = TOOLS_JS_PATH.read_text(encoding="utf-8-sig")
        self.assertRegex(source, r"export\s+const\s+UNIT_MULTIPLIERS\b")
        for function_name in (
            "convertFilingAmount",
            "calculateStoreBreakeven",
            "solveImpliedGrowth",
            "calculateCagr",
            "projectCagr",
        ):
            with self.subTest(export=function_name):
                self.assertRegex(source, rf"export\s+function\s+{function_name}\s*\(")
        for forbidden_global in ("document", "window", "localStorage"):
            with self.subTest(forbidden_global=forbidden_global):
                self.assertIsNone(re.search(rf"\b{forbidden_global}\b", source))


if __name__ == "__main__":
    print("Pocket Toolkit / 口袋算账工具箱：标准库自动化体检")
    unittest.main(verbosity=2)
