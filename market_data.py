"""Binance Spot BTCUSDT completed-candle data and indicators."""
import time
import requests

# Binance public Spot endpoints. Try independent hosts because some runner IPs
# receive HTTP 451 from one Binance hostname while another remains reachable.
BINANCE_SPOT_KLINES = (
    "https://data-api.binance.vision/api/v3/klines",
    "https://api1.binance.com/api/v3/klines",
    "https://api2.binance.com/api/v3/klines",
    "https://api3.binance.com/api/v3/klines",
)
INTERVALS = {"1h": 3600}


def get_market_data(symbol="BTCUSDT", granularity=3600, limit=300, interval="1h"):
    symbol = symbol.upper()
    if symbol != "BTCUSDT" or interval not in INTERVALS or granularity != INTERVALS[interval]:
        raise ValueError("Only BTCUSDT Binance Spot 1h data is configured")
    params = {"symbol": symbol, "interval": interval, "limit": min(max(limit, 220), 500)}
    headers = {"Accept": "application/json", "User-Agent": "ER-Indian-Spot-Signal/4.0"}
    failures = []
    rows = None
    for endpoint in BINANCE_SPOT_KLINES:
        try:
            response = requests.get(endpoint, params=params, headers=headers, timeout=18)
            response.raise_for_status()
            candidate = response.json()
            if not isinstance(candidate, list):
                raise ValueError(f"Unexpected Binance response: {candidate}")
            rows = candidate
            break
        except (requests.RequestException, ValueError) as exc:
            status = getattr(getattr(exc, "response", None), "status_code", None)
            failures.append(f"{endpoint} [{status or type(exc).__name__}]: {exc}")
    if rows is None:
        raise RuntimeError("All Binance Spot data endpoints failed. " + " | ".join(failures))

    now_ms = int(time.time() * 1000)
    parsed = []
    for row in rows:
        if not isinstance(row, list) or len(row) < 9:
            raise ValueError("Malformed Binance Spot kline row")
        # Exclude the currently-forming candle; only closed candles can signal.
        if int(row[6]) >= now_ms:
            continue
        candle = {"time": int(row[0]) // 1000, "open": float(row[1]),
                  "high": float(row[2]), "low": float(row[3]),
                  "close": float(row[4]), "volume": float(row[5])}
        if min(candle["open"], candle["high"], candle["low"], candle["close"]) <= 0:
            raise ValueError("Binance returned invalid non-positive OHLC values")
        if candle["high"] < max(candle["open"], candle["close"], candle["low"]):
            raise ValueError("Invalid candle high")
        if candle["low"] > min(candle["open"], candle["close"], candle["high"]):
            raise ValueError("Invalid candle low")
        parsed.append(candle)
    parsed.sort(key=lambda x: x["time"])
    minimum, step = 205, INTERVALS[interval]
    if len(parsed) < minimum:
        raise ValueError(f"Insufficient completed {interval} Spot candles: {len(parsed)}")
    if any(b["time"] - a["time"] != step for a, b in zip(parsed[-minimum:], parsed[-minimum+1:])):
        raise ValueError(f"Missing or duplicated {interval} candles; refusing stale signal")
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
    ranges = [max(cur["high"] - cur["low"], abs(cur["high"] - prev["close"]),
                  abs(cur["low"] - prev["close"])) for prev, cur in zip(candles[:-1], candles[1:])]
    if len(ranges) < period:
        raise ValueError("Not enough candles for ATR")
    return sum(ranges[-period:]) / period


def calculate_macd_histogram(closes):
    macd_series = []
    for end in range(35, len(closes) + 1):
        sample = closes[:end]
        macd_series.append(calculate_ema(sample, 12) - calculate_ema(sample, 26))
    signal = calculate_ema(macd_series, 9)
    return macd_series[-1] - signal


def average(values):
    return sum(values) / len(values) if values else 0.0
