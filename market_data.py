"""Binance USD-M Futures public candle data and indicators for ER INDIAN."""
import time
import requests

BINANCE_FUTURES_KLINES = "https://fapi.binance.com/fapi/v1/klines"
INTERVAL_SECONDS = {"15m": 900}


def get_market_data(symbol="BTCUSDT", granularity=900, limit=300):
    symbol = symbol.upper()
    if symbol != "BTCUSDT" or granularity != 900:
        raise ValueError("Only BTCUSDT Binance USD-M Futures 15m is configured")
    response = requests.get(
        BINANCE_FUTURES_KLINES,
        params={"symbol": symbol, "interval": "15m", "limit": min(max(limit, 220), 500)},
        headers={"Accept": "application/json", "User-Agent": "ER-Indian-Futures-Signal/2.0"},
        timeout=25,
    )
    response.raise_for_status()
    rows = response.json()
    if not isinstance(rows, list):
        raise ValueError(f"Unexpected Binance Futures response: {rows}")
    now_ms = int(time.time() * 1000)
    parsed = []
    for row in rows:
        if not isinstance(row, list) or len(row) < 9 or int(row[6]) >= now_ms:
            continue
        candle = {
            "time": int(row[0]) // 1000,
            "open": float(row[1]), "high": float(row[2]),
            "low": float(row[3]), "close": float(row[4]),
            "volume": float(row[5]),
        }
        if min(candle["open"], candle["high"], candle["low"], candle["close"]) <= 0:
            raise ValueError("Binance returned invalid non-positive OHLC values")
        if candle["high"] < max(candle["open"], candle["close"], candle["low"]):
            raise ValueError("Invalid candle high")
        if candle["low"] > min(candle["open"], candle["close"], candle["high"]):
            raise ValueError("Invalid candle low")
        parsed.append(candle)
    parsed.sort(key=lambda x: x["time"])
    if len(parsed) < 210:
        raise ValueError(f"Insufficient completed futures candles: {len(parsed)}")
    if any(b["time"] - a["time"] != 900 for a, b in zip(parsed[-210:], parsed[-209:])):
        raise ValueError("Missing or duplicated 15m candles; refusing stale signal")
    return parsed


def calculate_ema(values, period):
    if len(values) < period:
        raise ValueError(f"Need at least {period} values for EMA")
    alpha = 2.0 / (period + 1)
    result = sum(values[:period]) / period
    for value in values[period:]:
        result += alpha * (value - result)
    return result


def calculate_rsi(values, period=14):
    if len(values) <= period:
        raise ValueError("Not enough values for RSI")
    changes = [b - a for a, b in zip(values[:-1], values[1:])]
    gain = sum(max(x, 0) for x in changes[:period]) / period
    loss = sum(max(-x, 0) for x in changes[:period]) / period
    for change in changes[period:]:
        gain = (gain * (period - 1) + max(change, 0)) / period
        loss = (loss * (period - 1) + max(-change, 0)) / period
    if loss == 0:
        return 100.0 if gain else 50.0
    return 100.0 - 100.0 / (1.0 + gain / loss)


def calculate_atr(candles, period=14):
    ranges = []
    for prev, cur in zip(candles[:-1], candles[1:]):
        ranges.append(max(cur["high"] - cur["low"],
                          abs(cur["high"] - prev["close"]),
                          abs(cur["low"] - prev["close"])))
    if len(ranges) < period:
        raise ValueError("Not enough candles for ATR")
    return sum(ranges[-period:]) / period


def calculate_macd_histogram(closes):
    fast = calculate_ema(closes, 12)
    slow = calculate_ema(closes, 26)
    macd_series = []
    for end in range(35, len(closes) + 1):
        sample = closes[:end]
        macd_series.append(calculate_ema(sample, 12) - calculate_ema(sample, 26))
    signal = calculate_ema(macd_series, 9)
    return macd_series[-1] - signal


def average(values):
    return sum(values) / len(values) if values else 0.0
