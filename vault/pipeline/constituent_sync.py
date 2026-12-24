#!/usr/bin/env python3
"""Constituent snapshots and declarative universe enrichment for Vault v2."""
from __future__ import annotations

import io
import json
import os
import re
import tempfile
import urllib.request
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
PIPELINE_DIR = ROOT / "vault" / "pipeline"
CACHE_DIR = PIPELINE_DIR / "raw_cache" / "constituents"
SEC_CACHE_DIR = PIPELINE_DIR / "raw_cache" / "sec"
V1_UNIVERSE = PIPELINE_DIR / "universe.json"
V2_UNIVERSE = PIPELINE_DIR / "universe_v2.json"
LIVE_COMPANIES = ROOT / "data" / "companies.json"
SP500_URL = "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies"
HSI_URL = "https://stockbok.com/funds/hang-seng-index/"
HSI_OFFICAL_URL = "https://www.hsi.com.hk/content/dam/wpb/hsil/en_hk/press_releases/content/20261120T174500.pdf"
SEC_TICKERS_URL = "https://www.sec.gov/files/company_tickers.json"
USER_AGENT = "HKYHUGH-Vault/2.0 (research@master-ky.github.io)"
DUAL_CLASS_EXCLUDE = {"GOOG", "FOX", "NWS"}
SYMBOL_RE = re.compile(r"^[A-Z0-9-]{1,12}$")

SECTORS = [
    {"code": "tech_ai", "name": {"zh": "科技與 AI 半導體", "en": "Technology and AI Semiconductors"}},
    {"code": "internet_platform", "name": {"zh": "互聯網與平台生態", "en": "Internet and Platform Ecosystems"}},
    {"code": "consumer_retail", "name": {"zh": "消費零售與餐飲", "en": "Consumer, Retail and Dining"}},
    {"code": "healthcare", "name": {"zh": "醫療製藥與器械", "en": "Healthcare, Pharmaceuticals and MedTech"}},
    {"code": "industrials_moat", "name": {"zh": "工業基建與材料", "en": "Industrials, Infrastructure and Materials"}},
    {"code": "financials_fig", "name": {"zh": "銀行保險與金融基礎設施", "en": "Banks, Insurers and Financial Infrastructure"}},
    {"code": "real_estate_reit", "name": {"zh": "房地產與信託", "en": "Real Estate and REITs"}},
    {"code": "utilities_energy", "name": {"zh": "公用事業與能源", "en": "Utilities and Energy"}},
]

HK_NAMES = {
    "0001": "長江和記實業", "0002": "中電控股", "0003": "香港中華煤氣", "0005": "滙豐控股",
    "0006": "電能實業", "0012": "恒基兆業地產", "0016": "新鴻基地產", "0027": "銀河娛樂",
    "0066": "港鐵公司", "0101": "恒隆地產", "0175": "吉利汽車", "0241": "阿里健康",
    "0267": "中信股份", "0285": "比亞迪電子", "0288": "萬洲國際", "0291": "華潤啤酒",
    "0300": "美的集團", "0316": "東方海外國際", "0322": "康師傅控股", "0386": "中國石油化工",
    "0388": "香港交易所", "0669": "創科實業", "0688": "中國海外發展", "0700": "騰訊控股",
    "0728": "中國電信", "0762": "中國聯通", "0823": "領展房產基金", "0836": "華潤電力",
    "0857": "中國石油股份", "0868": "信義玻璃", "0883": "中國海洋石油", "0939": "中國建設銀行",
    "0941": "中國移動", "0960": "龍湖集團", "0968": "信義光能", "0981": "中芯國際",
    "0992": "聯想集團", "1024": "快手", "1038": "長江基建集團", "1044": "恒安國際",
    "1088": "中國神華", "1093": "石藥集團", "1099": "國藥控股", "1109": "華潤置地",
    "1113": "長實集團", "1177": "中國生物製藥", "1209": "華潤萬象生活", "1211": "比亞迪股份",
    "1299": "友邦保險", "1347": "華虹半導體", "1378": "中國宏橋", "1398": "工商銀行",
    "1519": "極兔速遞", "1801": "信達生物", "1810": "小米集團", "1876": "百威亞太",
    "1928": "金沙中國", "1929": "周大福", "1997": "九龍倉置業", "2015": "理想汽車",
    "2020": "安踏體育", "2057": "中通快遞", "2269": "藥明生物", "2313": "申洲國際",
    "2318": "中國平安", "2319": "蒙牛乳業", "2331": "李寧", "2338": "濰柴動力",
    "2359": "藥明康德", "2382": "舜宇光學科技", "2388": "中銀香港", "2600": "中國鋁業",
    "2618": "京東物流", "2628": "中國人壽", "2688": "新奧能源", "2899": "紫金礦業",
    "3690": "美團", "3692": "翰森製藥", "3750": "寧德時代", "3968": "招商銀行",
    "3988": "中國銀行", "3993": "洛陽鉬業", "6160": "百濟神州", "6181": "老鋪黃金",
    "6618": "京東健康", "6690": "海爾智家", "6862": "海底撈", "9618": "京東集團",
    "9633": "農夫山泉", "9888": "百度", "9901": "新東方", "9961": "攜程集團",
    "9988": "阿里巴巴", "9992": "泡泡瑪特", "9999": "網易",
}

HK_FINANCIAL = {"0005", "0388", "0939", "1299", "1398", "2318", "2388", "2628", "3968", "3988"}
HK_PROPERTY = {"0012", "0016", "0101", "0688", "0823", "0960", "1109", "1113", "1209", "1997"}
HK_UTILITY = {"0002", "0003", "0006", "0066", "0836", "1038", "2688"}
HK_HEALTH = {"0241", "1093", "1099", "1177", "1801", "2269", "2359", "3692", "6160", "6618"}
HK_INTERNET = {"0241", "0700", "1024", "3690", "6618", "9618", "9888", "9901", "9961", "9988", "9999"}
HK_TECH = {"0285", "0700", "0728", "0762", "0941", "0981", "0992", "1024", "1347", "1810", "2382"}
HK_ENERGY = {"0386", "0857", "0883", "1088"}
HK_USD = {"0005", "0316", "0669", "0981", "0992", "1299", "1876", "1928", "2057", "6160", "9901"}
HK_HKD = {"0001", "0002", "0003", "0006", "0012", "0016", "0027", "0066", "0101", "0267", "0388", "0823", "1038", "1113", "1997", "2388"}


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def atomic_write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as handle:
            json.dump(payload, handle, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    except Exception:
        try:
            os.unlink(temporary)
        except OSError:
            pass
        raise


def fetch_text(url: str, cache_name: str, refresh: bool = False) -> str:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    path = CACHE_DIR / cache_name
    if path.exists() and not refresh:
        return path.read_text(encoding="utf-8")
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "text/html,application/json"})
    with urllib.request.urlopen(request, timeout=60) as response:
        raw = response.read()
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_bytes(raw)
    os.replace(temporary, path)
    return raw.decode("utf-8")


def load_sec_ticker_map(refresh: bool = False) -> dict[str, str]:
    SEC_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    path = SEC_CACHE_DIR / "company_tickers.json"
    if path.exists() and not refresh:
        payload = read_json(path)
    else:
        import urllib.error
        try:
            request = urllib.request.Request(SEC_TICKERS_URL, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
            with urllib.request.urlopen(request, timeout=60) as response:
                raw = response.read()
        except (urllib.error.URLError, TimeoutError, OSError):
            return {"TSM": "0001046179", "ASML": "0000937966", "SPOT": "0001639920"}
        temporary = path.with_suffix(".tmp")
        temporary.write_bytes(raw)
        os.replace(temporary, path)
        payload = json.loads(raw)
    result: dict[str, str] = {}
    for item in payload.values():
        ticker = str(item.get("ticker", "")).upper().replace(".", "-")
        cik = int(item.get("cik_str", 0))
        if ticker and cik and SYMBOL_RE.fullmatch(ticker):
            result[ticker] = f"{cik:010d}"
    return result


def read_tables(html: str) -> list[Any]:
    try:
        import pandas as pd
    except ImportError as exc:
        raise RuntimeError("pandas is required only for constituent-table synchronization") from exc
    return pd.read_html(io.StringIO(html))


def fetch_sp500(refresh: bool = False) -> list[dict[str, Any]]:
    tables = read_tables(fetch_text(SP500_URL, "sp500.html", refresh))
    table = next((frame for frame in tables if {"Symbol", "Security", "GICS Sector", "GICS Sub-Industry", "CIK"}.issubset(frame.columns)), None)
    if table is None:
        raise ValueError("S&P 500 constituent table was not found")
    records = []
    for row in table.to_dict("records"):
        symbol = str(row["Symbol"]).strip().upper().replace(".", "-")
        if symbol in DUAL_CLASS_EXCLUDE:
            continue
        if not SYMBOL_RE.fullmatch(symbol):
            raise ValueError(f"Unsafe S&P 500 symbol: {symbol!r}")
        records.append({
            "symbol": symbol,
            "nameEn": str(row["Security"]).strip(),
            "gicsSector": str(row["GICS Sector"]).strip(),
            "subsectorEn": str(row["GICS Sub-Industry"]).strip(),
            "secCik": f"{int(row['CIK']):010d}",
        })
    if len(records) != 500:
        raise ValueError(f"Expected 500 issuers after share-class deduplication, got {len(records)}")
    return records


def fetch_hsi(refresh: bool = False) -> list[dict[str, str]]:
    official_pdf = CACHE_DIR / "hsi_review_20261120.pdf"
    records: list[dict[str, str]] = []
    if official_pdf.exists():
        try:
            from pypdf import PdfReader
            reader = PdfReader(official_pdf)
            text = "\n".join((page.extract_text() or "") for page in reader.pages[3:5])
            for line in text.splitlines():
                match = re.match(r"^(\d{1,4})\s+(.+?)\s+\d+\s+#?\s*[\d.]+\s+[\d.]+\s*$", line.strip())
                if match:
                    records.append({"code": match.group(1).zfill(4), "nameEn": match.group(2).strip()})
        except (ImportError, ValueError, OSError):
            records = []
    if len({item["code"] for item in records}) != 95:
        tables = read_tables(fetch_text(HSI_URL, "hsi.html", refresh))
        table = next((frame for frame in tables if len(frame) == 95 and len(frame.columns) == 2), None)
        if table is None:
            raise ValueError("Current 95-member HSI table was not found")
        records = []
        for row in table.to_dict("records"):
            values = list(row.values())
            name, code = str(values[0]).strip(), re.sub(r"\D", "", str(values[1])).zfill(4)
            records.append({"code": code, "nameEn": name})
    if len(records) != 95 or len({item["code"] for item in records}) != 95:
        raise ValueError("HSI constituent codes are incomplete or not unique")
    return records


def us_profile(gics_sector: str, subsector: str) -> tuple[str, str, str, str]:
    sector_map = {
        "Information Technology": "tech_ai", "Communication Services": "internet_platform",
        "Consumer Discretionary": "consumer_retail", "Consumer Staples": "consumer_retail",
        "Health Care": "healthcare", "Financials": "financials_fig",
        "Real Estate": "real_estate_reit", "Utilities": "utilities_energy",
        "Energy": "utilities_energy", "Industrials": "industrials_moat", "Materials": "industrials_moat",
    }
    sector = sector_map.get(gics_sector, "industrials_moat")
    lowered = subsector.lower()
    if gics_sector == "Financials":
        track = "FINANCIAL"
        if "bank" in lowered:
            regime = "BANK"
        elif "insurance" in lowered or "reinsurance" in lowered:
            regime = "INSURER"
        elif "exchange" in lowered:
            regime = "EXCHANGE"
        else:
            regime = "FINANCIAL_OTHER"
    elif gics_sector == "Real Estate" and "reit" in lowered:
        track, regime = "REIT", "REIT"
    elif gics_sector == "Utilities":
        track, regime = "UTILITY", "REGULATED_UTILITY"
    else:
        track, regime = "GENERAL", "PROPERTY" if gics_sector == "Real Estate" else "NON_FIN"
    return sector, track, regime, subsector


def hk_profile(code: str) -> tuple[str, str, str, str, str]:
    if code in HK_FINANCIAL:
        regime = "EXCHANGE" if code == "0388" else "INSURER" if code in {"1299", "2318", "2628"} else "BANK"
        return "financials_fig", "FINANCIAL", regime, "銀行保險與金融基礎設施", "Banks, Insurers and Financial Infrastructure"
    if code in HK_PROPERTY:
        track = "REIT" if code == "0823" else "GENERAL"
        regime = "REIT" if code == "0823" else "PROPERTY"
        return "real_estate_reit", track, regime, "房地產與信託", "Real Estate and REITs"
    if code in HK_UTILITY:
        return "utilities_energy", "UTILITY", "REGULATED_INFRA" if code == "0066" else "REGULATED_UTILITY", "公用事業與受監管基建", "Utilities and Regulated Infrastructure"
    if code in HK_ENERGY:
        return "utilities_energy", "GENERAL", "NON_FIN", "能源與資源", "Energy and Resources"
    if code in HK_HEALTH:
        return "healthcare", "GENERAL", "NON_FIN", "醫療製藥與器械", "Healthcare and Pharmaceuticals"
    if code in HK_INTERNET:
        return "internet_platform", "GENERAL", "NON_FIN", "互聯網與平台生態", "Internet and Platform Ecosystems"
    if code in HK_TECH:
        return "tech_ai", "GENERAL", "NON_FIN", "科技硬件與半導體", "Technology Hardware and Semiconductors"
    if code in {"0001", "0066", "0175", "0267", "0300", "0316", "0669", "0868", "0968", "1211", "1347", "1378", "1519", "2015", "2057", "2338", "2600", "2899", "3750", "3993"}:
        return "industrials_moat", "GENERAL", "NON_FIN", "工業製造與運輸", "Industrial Manufacturing and Transportation"
    return "consumer_retail", "GENERAL", "NON_FIN", "消費品牌與零售", "Consumer Brands and Retail"


def curated_company(company: dict[str, Any], live: set[str]) -> dict[str, Any]:
    regime = company.get("accountingRegime", "NON_FIN")
    track = "FINANCIAL" if regime in {"BANK", "INSURER"} else "GENERAL"
    if company["ticker"] == "0823.HK":
        track, regime = "REIT", "REIT"
    elif company["ticker"] == "0388.HK":
        track, regime = "FINANCIAL", "EXCHANGE"
    elif company["ticker"] in {"0002.HK", "0003.HK", "0006.HK", "0066.HK", "0836.HK", "1038.HK", "2688.HK"}:
        track = "UTILITY"
    tier = "TIER1" if company["ticker"] in live else "TIER2"
    return {
        "ticker": company["ticker"], "yfinanceSymbol": company["yfinanceSymbol"],
        "secCik": company.get("secCik"), "name": company["name"], "market": company["market"],
        "indices": ["CURATED"], "indexStatus": "ACTIVE", "sectorCode": company["sectorCode"],
        "subsector": company["subsector"], "track": track, "subRegime": regime,
        "trustTier": tier, "accountingStd": company["accountingStd"],
        "reportingCurrency": company["reportingCurrency"], "tradingCurrency": company["tradingCurrency"],
        "hasDeepDive": tier == "TIER1", "deepDiveUrl": company.get("deepDiveUrl") if tier == "TIER1" else None,
        "batchTier": company.get("batchTier", 1), "preferredSource": "AUDITED_WORKBENCH" if tier == "TIER1" else "YFINANCE",
    }


def build_universe(refresh: bool = False) -> dict[str, Any]:
    v1 = read_json(V1_UNIVERSE)
    live_doc = read_json(LIVE_COMPANIES)
    live_items = live_doc.get("companies", live_doc) if isinstance(live_doc, dict) else live_doc
    live = {item["ticker"] for item in live_items if item.get("status") == "live"}
    sec_map = load_sec_ticker_map(refresh)
    companies: dict[str, dict[str, Any]] = {}
    for old in v1["companies"]:
        item = curated_company(old, live)
        if item["market"] == "US":
            item["secCik"] = sec_map.get(item["yfinanceSymbol"].upper().replace(".", "-"))
        companies[item["ticker"]] = item

    for record in fetch_sp500(refresh):
        ticker = f"{record['symbol']}.US"
        sector, track, regime, subsector_en = us_profile(record["gicsSector"], record["subsectorEn"])
        if ticker in companies:
            item = companies[ticker]
            item["indices"] = sorted(set(item["indices"] + ["SP500"]))
            item["secCik"] = record["secCik"]
            item["indexStatus"] = "ACTIVE"
            continue
        subsector_zh = {
            "tech_ai": "科技與半導體", "internet_platform": "互聯網與通訊平台", "consumer_retail": "消費與零售",
            "healthcare": "醫療健康", "industrials_moat": "工業與材料", "financials_fig": "金融服務",
            "real_estate_reit": "房地產與信託", "utilities_energy": "公用事業與能源",
        }[sector]
        companies[ticker] = {
            "ticker": ticker, "yfinanceSymbol": record["symbol"], "secCik": record["secCik"],
            "name": {"zh": f"{record['nameEn']}｜{subsector_zh}", "en": record["nameEn"]},
            "market": "US", "indices": ["SP500"], "indexStatus": "ACTIVE", "sectorCode": sector,
            "subsector": {"zh": subsector_zh, "en": subsector_en}, "track": track, "subRegime": regime,
            "trustTier": "TIER2", "accountingStd": "US GAAP", "reportingCurrency": "USD", "tradingCurrency": "USD",
            "hasDeepDive": False, "deepDiveUrl": None, "batchTier": 2, "preferredSource": "SEC_EDGAR_XBRL",
        }

    for record in fetch_hsi(refresh):
        code = record["code"]
        ticker = f"{code}.HK"
        sector, track, regime, subsector_zh, subsector_en = hk_profile(code)
        if ticker in companies:
            item = companies[ticker]
            item["indices"] = sorted(set(item["indices"] + ["HSI"]))
            item["indexStatus"] = "ACTIVE"
            continue
        reporting = "USD" if code in HK_USD else "HKD" if code in HK_HKD else "RMB"
        name_zh = HK_NAMES.get(code, f"{record['nameEn']}｜{subsector_zh}")
        companies[ticker] = {
            "ticker": ticker, "yfinanceSymbol": f"{code}.HK", "secCik": None,
            "name": {"zh": name_zh, "en": record["nameEn"]}, "market": "HKEX", "indices": ["HSI"],
            "indexStatus": "ACTIVE", "sectorCode": sector,
            "subsector": {"zh": subsector_zh, "en": subsector_en}, "track": track, "subRegime": regime,
            "trustTier": "TIER2", "accountingStd": "IFRS", "reportingCurrency": reporting, "tradingCurrency": "HKD",
            "hasDeepDive": False, "deepDiveUrl": None, "batchTier": 2, "preferredSource": "YFINANCE",
        }

    ordered = sorted(companies.values(), key=lambda item: (item["market"], item["ticker"]))
    active_sp = sum("SP500" in item["indices"] and item["indexStatus"] == "ACTIVE" for item in ordered)
    active_hsi = sum("HSI" in item["indices"] and item["indexStatus"] == "ACTIVE" for item in ordered)
    if active_sp != 500 or active_hsi != 95:
        raise ValueError(f"Constituent union failed: SP500={active_sp}, HSI={active_hsi}")
    counts = Counter(item["market"] for item in ordered)
    return {
        "schemaVersion": "2.0", "generatedAtUtc": utc_now(),
        "constituentSources": {
            "SP500": {"url": SP500_URL, "issuersAfterShareClassDedup": active_sp},
            "HSI": {"url": HSI_URL, "officialReviewUrl": HSI_OFFICAL_URL, "effectiveDate": "2026-12-07", "constituents": active_hsi},
            "CURATED": {"path": "vault/pipeline/universe.json", "companies": len(v1["companies"])},
        },
        "sectors": SECTORS,
        "summaryCounts": {
            "total": len(ordered), "US": counts["US"], "HKEX": counts["HKEX"],
            "SP500": active_sp, "HSI": active_hsi, "CURATED": len(v1["companies"]),
            "TIER1": sum(item["trustTier"] == "TIER1" for item in ordered),
        },
        "companies": ordered,
    }


def sync_universe(refresh: bool = False) -> dict[str, Any]:
    current = build_universe(refresh)
    if V2_UNIVERSE.exists():
        previous = read_json(V2_UNIVERSE)
        current_by_ticker = {item["ticker"]: item for item in current["companies"]}
        active_curated = {item["ticker"] for item in current["companies"] if "CURATED" in item["indices"]}
        for old in previous.get("companies", []):
            ticker = old.get("ticker")
            if ticker in current_by_ticker or ticker in active_curated:
                continue
            old["indexStatus"] = "REMOVED"
            current["companies"].append(old)
        current["companies"].sort(key=lambda item: (item["market"], item["ticker"]))
        current["summaryCounts"]["total"] = len(current["companies"])
        counts = Counter(item["market"] for item in current["companies"])
        current["summaryCounts"]["US"] = counts["US"]
        current["summaryCounts"]["HKEX"] = counts["HKEX"]
    atomic_write_json(V2_UNIVERSE, current)
    atomic_write_json(CACHE_DIR / "latest_universe_snapshot.json", current)
    return current


if __name__ == "__main__":
    result = sync_universe(refresh=True)
    print(json.dumps(result["summaryCounts"], ensure_ascii=False, indent=2))
