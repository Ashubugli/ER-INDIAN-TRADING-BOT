"""Binance USD-M USDT futures public market data; no orders."""
import math
import time
import requests

BASE_URL = "https://fapi.binance.com"
HEADERS = {"Accept": "application/json", "User-Agent": "ER-Indian-Futures-Signal-Bot/1.0"}

def _get(path, params):
    # Retry transient network/server failures only; never bypass access restrictions.
    for attempt in range(3):
        try:
            response = requests.get(BASE_URL + path, params=params, headers=HEADERS, timeout=15)
            response.raise_for_status()
            return response.json()
        except requests.HTTPError as exc:
            status = exc.response.status_code if exc.response is not None else None
            if status not in (429, 500, 502, 503, 504) or attempt == 2:
                raise
        except (requests.Timeout, requests.ConnectionError):
            if attempt == 2:
                raise
        time.sleep(2 ** attempt)

def get_futures_candles(symbol="BTCUSDT", interval="15m", limit=250):
    symbol = symbol.upper()
    if symbol != "BTCUSDT" or interval != "15m":
        raise ValueError("Only BTCUSDT 15m supported")
    now = int(_get("/fapi/v1/time", {})["serverTime"])
    rows = _get("/fapi/v1/klines", {"symbol": symbol, "interval": interval, "limit": limit})
    if not isinstance(rows, list):
        raise ValueError("Invalid Binance Futures response")
    candles = []
    for r in rows:
        if int(r[6]) >= now:
            continue
        c = {"time": int(r[0]) // 1000, "open": float(r[1]), "high": float(r[2]),
             "low": float(r[3]), "close": float(r[4]), "volume": float(r[5])}
        if not all(math.isfinite(c[k]) and c[k] > 0 for k in ("open","high","low","close")):
            raise ValueError("Invalid candle")
        if c["high"] < max(c["open"], c["close"]) or c["low"] > min(c["open"], c["close"]):
            raise ValueError("Invalid OHLC")
        candles.append(c)
    if len(candles) < 205 or any(b["time"] - a["time"] != 900 for a,b in zip(candles,candles[1:])):
        raise ValueError("Insufficient or discontinuous Binance Futures candles")
    if now - (candles[-1]["time"] * 1000 + 900000) > 1800000:
        raise ValueError("Stale Binance Futures candles")
    return candles

def get_futures_mark_and_funding(symbol="BTCUSDT"):
    data = _get("/fapi/v1/premiumIndex", {"symbol": symbol.upper()})
    return float(data["markPrice"]), float(data["lastFundingRate"])
