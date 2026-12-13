import requests


BINANCE_KLINES_URL = "https://data-api.binance.vision/api/v3/klines"


def get_market_data(symbol="BTCUSDT", granularity=900):
    """Fetch completed 15-minute BTCUSDT spot candles from Binance public market data."""
    if symbol.upper() != "BTCUSDT":
        raise ValueError("This signal bot currently supports Binance BTCUSDT only")
    if granularity != 900:
        raise ValueError("This bot is configured for 15-minute candles only")

    response = requests.get(
        BINANCE_KLINES_URL,
        params={"symbol": "BTCUSDT", "interval": "15m", "limit": 100},
        headers={"Accept": "application/json", "User-Agent": "ER-Indian-Signal-Bot/1.0"},
        timeout=20,
    )
    response.raise_for_status()
    candles = response.json()

    if not isinstance(candles, list):
        raise ValueError(f"Unexpected Binance market-data response: {candles}")
    if len(candles) < 52:
        raise ValueError(f"Binance returned insufficient BTCUSDT candles: {len(candles)}")

    # Binance returns the currently forming candle as the final row; exclude it.
    completed = candles[:-1]
    parsed = [
        {
            "time": int(row[0]) // 1000,  # Binance timestamps are milliseconds.
            "open": float(row[1]),
            "high": float(row[2]),
            "low": float(row[3]),
            "close": float(row[4]),
        }
        for row in completed
    ]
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
