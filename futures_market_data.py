"""CoinDCX USD-M perpetual public market data. No orders or API keys."""
import math
import time
import requests

BASE = "https://public.coindcx.com"
PAIR = "B-BTC_USDT"

def _get(path, params=None):
    for attempt in range(3):
        try:
            r = requests.get(BASE + path, params=params, timeout=25)
            r.raise_for_status()
            return r.json()
        except requests.HTTPError as exc:
            if exc.response is None or exc.response.status_code not in (429, 500, 502, 503, 504) or attempt == 2:
                raise
        except (requests.Timeout, requests.ConnectionError):
            if attempt == 2:
                raise
        time.sleep(2 ** attempt)

def get_futures_candles(symbol="BTCUSDT", interval="15m", limit=250):
    if symbol.upper() != "BTCUSDT" or interval != "15m":
        raise ValueError("Only BTCUSDT 15m supported")
    # CoinDCX documents 5-minute futures REST candles. Aggregate three
    # completed bars into each UTC-aligned 15-minute candle.
    now = int(time.time())
    end = (now // 900) * 900
    start = end - (limit + 1) * 900
    data = _get("/market_data/candlesticks", {
        "pair": PAIR, "from": start, "to": end - 1,
        "resolution": "5", "pcode": "f"})
    if not isinstance(data, dict) or data.get("s") != "ok" or not isinstance(data.get("data"), list):
        raise ValueError("Invalid CoinDCX futures candle response")
    bars = {}
    for r in data["data"]:
        t = int(r["time"]) // 1000
        if t < start or t + 300 > end:
            continue
        if t % 300 or t in bars:
            raise ValueError("Invalid or duplicate CoinDCX candle time")
        c = {k: float(r[k]) for k in ("open", "high", "low", "close", "volume")}
        if not all(math.isfinite(c[k]) and c[k] > 0 for k in ("open", "high", "low", "close")) or not math.isfinite(c["volume"]) or c["volume"] < 0:
            raise ValueError("Invalid CoinDCX OHLCV")
        if c["high"] < max(c["open"], c["close"]) or c["low"] > min(c["open"], c["close"]):
            raise ValueError("Invalid CoinDCX OHLC")
        bars[t] = c
    candles = []
    for t in range(start, end, 900):
        if not all(t + i in bars for i in (0, 300, 600)):
            candles = []
            continue
        a, b, c = (bars[t+i] for i in (0, 300, 600))
        candles.append({"time": t, "open": a["open"], "high": max(a["high"], b["high"], c["high"]),
                        "low": min(a["low"], b["low"], c["low"]), "close": c["close"],
                        "volume": a["volume"] + b["volume"] + c["volume"]})
    if len(candles) < 205 or candles[-1]["time"] != end - 900:
        raise ValueError("Insufficient, missing or stale CoinDCX futures candles")
    return candles[-limit:]

def get_futures_mark_and_funding(symbol="BTCUSDT"):
    if symbol.upper() != "BTCUSDT":
        raise ValueError("Unsupported symbol")
    data = _get("/market_data/v3/current_prices/futures/rt")["prices"][PAIR]
    mark, funding = float(data["mp"]), float(data["fr"])
    if not math.isfinite(mark) or mark <= 0 or not math.isfinite(funding):
        raise ValueError("Invalid CoinDCX mark or funding")
    return mark, funding
