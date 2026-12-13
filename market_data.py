import requests


KRAKEN_OHLC_URL = "https://api.kraken.com/0/public/OHLC"
KRAKEN_PAIR = "XBTUSDT"


def get_market_data(symbol="BTCUSDT", granularity=900):
    """Fetch completed 15-minute BTC/USDT candles from Kraken public market data."""
    if symbol.upper() not in ("BTCUSDT", "XBTUSDT"):
        raise ValueError("This signal bot currently supports BTCUSDT only")
    if granularity != 900:
        raise ValueError("This bot is configured for 15-minute candles only")

    response = requests.get(
        KRAKEN_OHLC_URL,
        params={"pair": KRAKEN_PAIR, "interval": 15},
        headers={"Accept": "application/json", "User-Agent": "ER-Indian-Signal-Bot/1.0"},
        timeout=20,
    )
    response.raise_for_status()
    payload = response.json()

    errors = payload.get("error", [])
    if errors:
        raise RuntimeError(f"Kraken market-data API error: {', '.join(errors)}")

    result = payload.get("result", {})
    candle_sets = [
        value for key, value in result.items()
        if key != "last" and isinstance(value, list)
    ]
    if not candle_sets:
        raise ValueError("Kraken returned no BTC/USDT candle data")

    # Kraken rows: [time, open, high, low, close, vwap, volume, count].
    candles = candle_sets[0]
    if len(candles) < 52:
        raise ValueError(f"Kraken returned insufficient candles: {len(candles)}")

    # Kraken includes the currently forming candle as the final row.
    completed = candles[:-1]
    parsed = [
        {
            "time": int(row[0]),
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
