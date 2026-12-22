"""Bybit USDT linear perpetual public market data; no orders."""
import math
import time
import requests

BASE_URL = "https://api.bybit.com"
INTERVALS = {"1m":"1","3m":"3","5m":"5","15m":"15","30m":"30",
             "1h":"60","2h":"120","4h":"240","6h":"360","12h":"720",
             "1d":"D","1w":"W"}

def _get(path, params):
    response = requests.get(BASE_URL + path, params=params, timeout=20)
    response.raise_for_status()
    data = response.json()
    if data.get("retCode") != 0:
        raise ValueError("Bybit API error: " + str(data.get("retMsg", "unknown")))
    return data

def get_futures_candles(symbol="BTCUSDT", interval="15m", limit=250):
    symbol = symbol.upper()
    if not symbol.endswith("USDT") or interval not in INTERVALS:
        raise ValueError("Unsupported USDT symbol or interval")
    data = _get("/v5/market/kline", {"category":"linear", "symbol":symbol,
                "interval":INTERVALS[interval], "limit":limit})
    result = data["result"]
    if result.get("symbol") != symbol or result.get("category") != "linear":
        raise ValueError("Unexpected Bybit market")
    # Bybit returns newest first. Use exchange server time to exclude open candles.
    now = int(data["time"])
    minutes = {"D":1440,"W":10080}.get(INTERVALS[interval])
    if minutes is None:
        minutes = int(INTERVALS[interval])
    duration = minutes * 60000
    rows = sorted(result["list"], key=lambda r: int(r[0]))
    candles = []
    for r in rows:
        start = int(r[0])
        if start + duration > now:
            continue
        c = {"time":start // 1000, "open":float(r[1]), "high":float(r[2]),
             "low":float(r[3]), "close":float(r[4]), "volume":float(r[5])}
        if not all(math.isfinite(c[k]) and c[k] > 0 for k in ("open","high","low","close")):
            raise ValueError("Invalid Bybit candle")
        if c["high"] < max(c["open"],c["close"]) or c["low"] > min(c["open"],c["close"]):
            raise ValueError("Invalid Bybit OHLC")
        candles.append(c)
    if len(candles) < 205:
        raise ValueError("Insufficient completed Bybit candles")
    if len({c["time"] for c in candles}) != len(candles):
        raise ValueError("Duplicate Bybit candles")
    if now - (candles[-1]["time"] * 1000 + duration) > duration * 2:
        raise ValueError("Stale Bybit candles")
    return candles

def get_futures_mark_and_funding(symbol="BTCUSDT"):
    data = _get("/v5/market/tickers", {"category":"linear", "symbol":symbol.upper()})
    rows = data["result"]["list"]
    if not rows or rows[0]["symbol"] != symbol.upper():
        raise ValueError("Bybit ticker unavailable")
    mark, funding = float(rows[0]["markPrice"]), float(rows[0]["fundingRate"])
    if not math.isfinite(mark) or mark <= 0 or not math.isfinite(funding):
        raise ValueError("Invalid Bybit ticker")
    return mark, funding
