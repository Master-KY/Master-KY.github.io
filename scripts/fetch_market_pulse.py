#!/usr/bin/env python3
"""Refresh the Market Pulse snapshot without ever emitting invalid prices."""

from __future__ import annotations

import argparse
import copy
import json
import math
import sys
import urllib.parse
import urllib.request
from datetime import datetime, time, timezone
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

try:
    import yfinance as yf
except ImportError:  # The cached snapshot and Open FX fallback remain usable.
    yf = None


ROOT = Path(__file__).resolve().parents[1]
OUTPUT_PATH = ROOT / "data" / "market-pulse.json"
COMPANIES_PATH = ROOT / "data" / "companies.json"
HKT = ZoneInfo("Asia/Hong_Kong")
FX_SYMBOLS = {"HKD": "HKD=X", "RMB": "CNY=X", "JPY": "JPY=X", "TWD": "TWD=X"}
FX_BOUNDS = {"HKD": (7.0, 8.5), "RMB": (5.5, 9.0), "JPY": (80.0, 240.0), "TWD": (24.0, 42.0)}
TOP_LEVEL_KEYS = {
    "schemaVersion",
    "updatedAtUtc",
    "updatedAtHkt",
    "marketStatus",
    "sourceNote",
    "fxRatesToUsd",
    "macroAnchors",
    "equities",
}


def warn(message: str) -> None:
    print(f"Warning: {message}", file=sys.stderr)


def positive_number(value: Any) -> float | None:
    """Accept only finite, strictly positive numeric prices/rates."""
    if isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return number if math.isfinite(number) and number > 0 else None


def finite_number(value: Any) -> float | None:
    if isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return number if math.isfinite(number) else None


def load_baseline(reference: str) -> dict[str, Any]:
    """Load a JSON baseline from either a local path or an HTTP(S) URL."""
    parsed = urllib.parse.urlparse(reference)
    if parsed.scheme in {"http", "https"}:
        request = urllib.request.Request(
            reference, headers={"User-Agent": "HKYHUGH-Market-Pulse/1.0"}
        )
        with urllib.request.urlopen(request, timeout=20) as response:
            payload = response.read().decode("utf-8")
    else:
        payload = Path(reference).expanduser().read_text(encoding="utf-8")
    baseline = json.loads(payload)
    if not isinstance(baseline, dict) or set(baseline) != TOP_LEVEL_KEYS:
        raise ValueError("Baseline does not match the Market Pulse top-level Schema")
    if baseline.get("schemaVersion") != "1.0":
        raise ValueError("Unsupported Market Pulse schemaVersion")
    return baseline


def _history_closes(ticker: Any) -> list[float]:
    history = ticker.history(period="10d", interval="1d", auto_adjust=False)
    if history is None or history.empty or "Close" not in history:
        return []
    closes = []
    for raw in history["Close"].tolist():
        value = positive_number(raw)
        if value is not None:
            closes.append(value)
    return closes


def fetch_yahoo_quote(symbol: str) -> tuple[float, float] | None:
    """Return (latest, previous close), or None if either is unavailable."""
    if yf is None:
        return None
    try:
        ticker = yf.Ticker(symbol)
        current = None
        previous = None
        try:
            info = ticker.fast_info
            for key in ("last_price", "lastPrice"):
                current = positive_number(info.get(key))
                if current is not None:
                    break
            for key in (
                "previous_close",
                "previousClose",
                "regular_market_previous_close",
            ):
                previous = positive_number(info.get(key))
                if previous is not None:
                    break
        except Exception:
            # Some Yahoo endpoints expose fast_info but reject individual keys.
            pass

        if current is None or previous is None:
            closes = _history_closes(ticker)
            if closes:
                if current is None:
                    current = closes[-1]
                    if previous is None and len(closes) >= 2:
                        previous = closes[-2]
                elif previous is None:
                    # With a live fast_info price, the last daily bar is usually
                    # the previous close; if it equals the live price, step back.
                    if len(closes) >= 2 and math.isclose(
                        current, closes[-1], rel_tol=0, abs_tol=1e-12
                    ):
                        previous = closes[-2]
                    else:
                        previous = closes[-1]

        if current is None or previous is None:
            return None
        return current, previous
    except Exception as error:
        warn(f"{symbol}: Yahoo Finance fetch failed ({error}); using fallback/cache")
        return None


def direction_for(change: float) -> str:
    if change > 0:
        return "up"
    if change < 0:
        return "down"
    return "flat"


def anchor_by_id(snapshot: dict[str, Any], anchor_id: str) -> dict[str, Any]:
    for anchor in snapshot["macroAnchors"]:
        if anchor.get("id") == anchor_id:
            return anchor
    raise ValueError(f"Baseline is missing macro anchor: {anchor_id}")


def update_rate_anchor(snapshot: dict[str, Any]) -> bool:
    quote = fetch_yahoo_quote("^TNX")
    if quote is None:
        warn("^TNX: retaining the complete baseline anchor")
        return False
    current, previous = quote
    # Yahoo's legacy ^TNX feed occasionally reports 42.8 instead of 4.28.
    if current > 20:
        current /= 10.0
    if previous > 20:
        previous /= 10.0
    if positive_number(current) is None or positive_number(previous) is None:
        warn("^TNX: invalid adjusted quote; retaining the baseline anchor")
        return False

    change_abs = current - previous
    change_bps = round(change_abs * 100, 1)
    anchor = anchor_by_id(snapshot, "us10y")
    anchor["value"] = round(current, 4)
    anchor["displayValue"] = f"{current:.2f}%"
    anchor["changeAbs"] = round(change_abs, 4)
    anchor["changePct"] = None  # Locked Schema: rates use bps, not percentage change.
    anchor["changeDisplay"] = f"{change_bps:+.1f} bps"
    anchor["direction"] = direction_for(change_bps)
    return True


def update_index_anchor(snapshot: dict[str, Any], anchor_id: str) -> bool:
    anchor = anchor_by_id(snapshot, anchor_id)
    symbol = anchor["symbol"]
    quote = fetch_yahoo_quote(symbol)
    if quote is None:
        warn(f"{symbol}: retaining the complete baseline anchor")
        return False
    current, previous = quote
    change_abs = current - previous
    change_pct = change_abs / previous * 100
    if finite_number(change_abs) is None or finite_number(change_pct) is None:
        warn(f"{symbol}: invalid change; retaining the baseline anchor")
        return False

    anchor["value"] = round(current, 4)
    anchor["displayValue"] = (
        f"{current:.2f}" if anchor_id == "vix" else f"{current:,.1f}"
    )
    anchor["changeAbs"] = round(change_abs, 4)
    anchor["changePct"] = round(change_pct, 4)
    anchor["changeDisplay"] = f"{change_pct:+.2f}%"
    anchor["direction"] = direction_for(change_pct)
    return True


def fetch_open_fx_rates() -> dict[str, float]:
    """Fetch USD-based rates once; callers select only the currencies they need."""
    request = urllib.request.Request(
        "https://open.er-api.com/v6/latest/USD",
        headers={"User-Agent": "HKYHUGH-Market-Pulse/1.0"},
    )
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            payload = json.loads(response.read().decode("utf-8"))
        rates = payload.get("rates", {})
        result: dict[str, float] = {}
        for currency, api_code in (("HKD", "HKD"), ("RMB", "CNY"), ("JPY", "JPY"), ("TWD", "TWD")):
            value = positive_number(rates.get(api_code))
            lo, hi = FX_BOUNDS.get(currency, (0.0, math.inf))
            if value is not None and lo <= value <= hi:
                result[currency] = value
        return result
    except Exception as error:
        warn(f"Open FX fetch failed ({error}); retaining cached FX rates")
        return {}


def update_fx(snapshot: dict[str, Any]) -> int:
    rates = snapshot["fxRatesToUsd"]
    rates["USD"] = 1.0
    previous_hkd = None
    missing = []
    refreshed = 0

    for currency, symbol in FX_SYMBOLS.items():
        quote = fetch_yahoo_quote(symbol)
        if quote is None:
            missing.append(currency)
            continue
        current, previous = quote
        lo, hi = FX_BOUNDS.get(currency, (0.0, math.inf))
        if not (lo <= current <= hi):
            warn(f"{symbol}: FX quote {current} outside plausible band [{lo}, {hi}]; falling back")
            missing.append(currency)
            continue
        rates[currency] = current
        refreshed += 1
        if currency == "HKD":
            previous_hkd = previous

    if missing:
        fallback_rates = fetch_open_fx_rates()
        for currency in missing:
            if currency in fallback_rates:
                rates[currency] = fallback_rates[currency]
                refreshed += 1
            else:
                warn(f"{currency}: retaining its baseline FX rate")

    # The cross-rate secondary value is HKD per RMB (1 RMB in HKD).
    hkd = positive_number(rates.get("HKD"))
    rmb = positive_number(rates.get("RMB"))
    if hkd is not None and rmb is not None:
        anchor = anchor_by_id(snapshot, "fx_cross")
        anchor["value"] = round(hkd, 6)
        anchor["secondaryValue"] = round(hkd / rmb, 6)
        anchor["displayValue"] = f"{hkd:.2f} / {hkd / rmb:.3f}"
        if previous_hkd is not None:
            change_abs = hkd - previous_hkd
            change_pct = change_abs / previous_hkd * 100
            anchor["changeAbs"] = round(change_abs, 6)
            anchor["changePct"] = round(change_pct, 4)
            anchor["changeDisplay"] = f"{change_pct:+.2f}%"
            anchor["direction"] = direction_for(change_pct)
    return refreshed


def yfinance_symbol(ticker: str) -> str:
    return ticker[:-3] if ticker.upper().endswith(".US") else ticker


def equity_currency(ticker: str, cached: dict[str, Any]) -> str:
    if ticker.upper().endswith(".HK"):
        return "HKD"
    if ticker.upper().endswith(".US"):
        return "USD"
    return cached.get("currency", "USD")


def registered_tickers(snapshot: dict[str, Any]) -> list[str]:
    try:
        registry = json.loads(COMPANIES_PATH.read_text(encoding="utf-8"))
        tickers = []
        for company in registry.get("companies", []):
            ticker = company.get("ticker")
            if isinstance(ticker, str) and ticker.strip():
                tickers.append(ticker.strip())
        if tickers:
            return tickers
        raise ValueError("companies.json contains no tickers")
    except Exception as error:
        warn(f"Could not scan companies.json ({error}); using cached equity list")
        return list(snapshot["equities"])


def update_equities(snapshot: dict[str, Any], timestamp_hkt: str) -> int:
    cached_equities = snapshot["equities"]
    updated_equities = {}
    refreshed = 0
    for ticker in registered_tickers(snapshot):
        cached = cached_equities.get(ticker, {})
        symbol = yfinance_symbol(ticker)
        currency = equity_currency(ticker, cached)
        quote = fetch_yahoo_quote(symbol)
        if quote is not None:
            current, previous = quote
            daily_move = abs((current - previous) / previous) if previous > 0 else math.inf
            if daily_move <= 0.65:
                updated_equities[ticker] = {
                    "ticker": ticker,
                    "yfinanceSymbol": symbol,
                    "currency": currency,
                    "price": round(current, 4),
                    "changePct": round((current - previous) / previous * 100, 4),
                    "updatedAtHkt": timestamp_hkt,
                }
                refreshed += 1
                continue
            warn(f"{symbol}: single-day jump {daily_move:.1%} exceeds 65% sanity guard; retaining baseline")

        cached_price = positive_number(cached.get("price"))
        cached_change = finite_number(cached.get("changePct"))
        if cached_price is not None and cached_change is not None:
            # Preserve the old price, change and observation time as one item.
            updated_equities[ticker] = {
                "ticker": ticker,
                "yfinanceSymbol": symbol,
                "currency": currency,
                "price": cached_price,
                "changePct": cached_change,
                "updatedAtHkt": cached.get("updatedAtHkt", snapshot["updatedAtHkt"]),
            }
            warn(f"{symbol}: retaining the baseline equity quote")
        else:
            # A brand-new company with no valid quote is omitted, never zeroed.
            warn(f"{symbol}: no valid quote or baseline; omitting this equity")
    snapshot["equities"] = updated_equities
    return refreshed


def update_market_status(snapshot: dict[str, Any], now_hkt: datetime) -> None:
    weekday = now_hkt.weekday()
    clock = now_hkt.time()
    hk_open = weekday < 5 and time(9, 30) <= clock <= time(16, 0)
    us_open = (weekday < 5 and clock >= time(21, 30)) or (
        1 <= weekday <= 5 and clock <= time(4, 0)
    )
    is_open = hk_open or us_open
    snapshot["marketStatus"] = {
        "code": "open" if is_open else "closed",
        "label": {
            "zh": "港/美股交易中 · 延迟行情快照" if is_open else "休市快照 · 最近收盘数据",
            "en": "HK/US Session · Delayed Snapshot" if is_open else "Market Closed · Latest Close",
        },
    }


def validate_snapshot(snapshot: dict[str, Any]) -> None:
    """Final guard against null prices, non-finite values and Schema drift."""
    if set(snapshot) != TOP_LEVEL_KEYS or snapshot["schemaVersion"] != "1.0":
        raise ValueError("Output top-level Schema mismatch")
    for currency in ("USD", "HKD", "RMB", "JPY"):
        val = positive_number(snapshot["fxRatesToUsd"].get(currency))
        if val is None:
            raise ValueError(f"Invalid FX rate: {currency}")
        if currency in FX_BOUNDS:
            lo, hi = FX_BOUNDS[currency]
            if not (lo <= val <= hi):
                raise ValueError(f"FX rate {currency}={val} outside plausible bounds [{lo}, {hi}]")
    if "TWD" in snapshot["fxRatesToUsd"]:
        twd_val = positive_number(snapshot["fxRatesToUsd"].get("TWD"))
        lo, hi = FX_BOUNDS["TWD"]
        if twd_val is None or not (lo <= twd_val <= hi):
            raise ValueError(f"Invalid TWD FX rate: {twd_val}")
    if len(snapshot["macroAnchors"]) != 5:
        raise ValueError("Output must contain exactly five macro anchors")
    for anchor in snapshot["macroAnchors"]:
        if positive_number(anchor.get("value")) is None:
            raise ValueError(f"Invalid anchor value: {anchor.get('id')}")
        if finite_number(anchor.get("changeAbs")) is None:
            raise ValueError(f"Invalid anchor changeAbs: {anchor.get('id')}")
        if anchor.get("id") != "us10y" and finite_number(anchor.get("changePct")) is None:
            raise ValueError(f"Invalid anchor changePct: {anchor.get('id')}")
    for ticker, equity in snapshot["equities"].items():
        if positive_number(equity.get("price")) is None:
            raise ValueError(f"Invalid equity price: {ticker}")
        if finite_number(equity.get("changePct")) is None:
            raise ValueError(f"Invalid equity changePct: {ticker}")
    # allow_nan=False also rejects NaN and +/-Infinity anywhere else in the tree.
    json.dumps(snapshot, ensure_ascii=False, allow_nan=False)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--baseline",
        default=str(OUTPUT_PATH),
        help="Baseline JSON local path or HTTP(S) URL (default: data/market-pulse.json)",
    )
    args = parser.parse_args()

    try:
        snapshot = copy.deepcopy(load_baseline(args.baseline))
    except Exception as error:
        print(f"Error: could not load baseline: {error}", file=sys.stderr)
        return 1

    if yf is None:
        warn("yfinance is unavailable; using Open FX and cached market quotes")

    now_utc = datetime.now(timezone.utc).replace(microsecond=0)
    now_hkt = now_utc.astimezone(HKT)
    timestamp_hkt = now_hkt.strftime("%Y-%m-%d %H:%M HKT")

    refreshed_count = 0
    if update_rate_anchor(snapshot):
        refreshed_count += 1
    for anchor_id in ("hsi", "sp500", "vix"):
        if update_index_anchor(snapshot, anchor_id):
            refreshed_count += 1
    refreshed_count += update_fx(snapshot)
    refreshed_count += update_equities(snapshot, timestamp_hkt)

    if refreshed_count > 0:
        snapshot["updatedAtUtc"] = now_utc.isoformat().replace("+00:00", "Z")
        snapshot["updatedAtHkt"] = timestamp_hkt
        update_market_status(snapshot, now_hkt)
    else:
        warn("All live market feeds failed; preserving baseline timestamps honestly")

    try:
        validate_snapshot(snapshot)
        OUTPUT_PATH.write_text(
            json.dumps(snapshot, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
            encoding="utf-8",
        )
    except Exception as error:
        print(f"Error: refusing to write invalid snapshot: {error}", file=sys.stderr)
        return 1

    print(f"Market Pulse updated: {OUTPUT_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
