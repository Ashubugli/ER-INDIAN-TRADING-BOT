import time

import requests


BINANCE_KLINES_URL = "https://data-api.binance.vision/api/v3/klines"


def get_market_data(symbol="BTCUSDT", granularity=900):
    """Fetch completed 15-minute BTCUSDT spot candles from Binance public market data."""
    normalized_symbol = symbol.upper()
    if normalized_symbol != "BTCUSDT":
        raise ValueError("This signal bot currently supports Binance BTCUSDT only")
    if granularity != 900:
        raise ValueError("This bot is configured for 15-minute candles only")

    response = requests.get(
        BINANCE_KLINES_URL,
        params={"symbol": normalized_symbol, "interval": "15m", "limit": 100},
        headers={"Accept": "application/json", "User-Agent": "ER-Indian-Signal-Bot/1.0"},
        timeout=20,
    )
    response.raise_for_status()
    candles = response.json()

    if not isinstance(candles, list):
        raise ValueError(f"Unexpected Binance market-data response: {candles}")

    # Binance kline field 6 is the candle close time in milliseconds.
    # Do not blindly discard the final row: it may already be fully closed
    # when the workflow starts exactly on a 15-minute boundary.
    now_ms = int(time.time() * 1000)
    completed_rows = [
        row for row in candles
        if isinstance(row, list) and len(row) >= 7 and int(row[6]) < now_ms
    ]
    if len(completed_rows) < 52:
        raise ValueError(
            "Binance returned insufficient completed BTCUSDT candles: "
            f"{len(completed_rows)}"
        )

    parsed = []
    for row in completed_rows:
        candle = {
            "time": int(row[0]) // 1000,  # Binance timestamps are milliseconds.
            "open": float(row[1]),
            "high": float(row[2]),
            "low": float(row[3]),
            "close": float(row[4]),
        }
        if not all(
            value > 0
            for value in (candle["open"], candle["high"], candle["low"], candle["close"])
        ):
            raise ValueError("Binance returned a candle with a non-positive OHLC price")
        if candle["high"] < max(candle["open"], candle["close"], candle["low"]):
            raise ValueError("Binance returned an invalid candle high")
        if candle["low"] > min(candle["open"], candle["close"], candle["high"]):
            raise ValueError("Binance returned an invalid candle low")
        parsed.append(candle)

    parsed.sort(key=lambda candle: candle["time"])
    return parsed


def calculate_rsi(prices, period=14):
    if len(prices) <= period:
        raise ValueError("Not enough price data for RSI")

    gains, losses = [], []
    for i in range(1, len(prices)):
        change = prices[i] - prices[i - 1]
        gains.append(max(change, 0.0))
        losses.append(max(-change, 0.0))

    avg_gain = sum(gains[:period]) / period
    avg_loss = sum(losses[:period]) / period

    for i in range(period, len(gains)):
        avg_gain = (avg_gain * (period - 1) + gains[i]) / period
        avg_loss = (avg_loss * (period - 1) + losses[i]) / period

    if avg_loss == 0:
        return 100.0 if avg_gain > 0 else 50.0

    rs = avg_gain / avg_loss
    return 100.0 - (100.0 / (1.0 + rs))


def calculate_ema(prices, period):
    if len(prices) < period:
        raise ValueError(f"Need at least {period} prices for EMA")
    multiplier = 2.0 / (period + 1)
    ema = sum(prices[:period]) / period
    for price in prices[period:]:
        ema = (price - ema) * multiplier + ema
    return ema


def calculate_atr(candles, period=14):
    if len(candles) <= period:
        raise ValueError("Not enough candle data for ATR")

    true_ranges = []
    for index in range(1, len(candles)):
        current = candles[index]
        previous_close = candles[index - 1]["close"]
        true_range = max(
            current["high"] - current["low"],
            abs(current["high"] - previous_close),
            abs(current["low"] - previous_close),
        )
        true_ranges.append(true_range)

    return sum(true_ranges[-period:]) / period
