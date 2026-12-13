import requests


COINBASE_CANDLES_URL = "https://api.exchange.coinbase.com/products/BTC-USD/candles"


def get_market_data(symbol="BTCUSDT", granularity=900):
    """Fetch completed 15-minute BTC-USD candles from Coinbase public API.

    Coinbase reports BTC-USD (USD quote), which is a close market proxy,
    not the exact Binance BTCUSDT price.
    """
    if symbol.upper() not in ("BTCUSDT", "BTC-USD", "BTCUSD"):
        raise ValueError("This signal bot currently supports BTC only")

    response = requests.get(
        COINBASE_CANDLES_URL,
        params={"granularity": granularity},
        headers={"Accept": "application/json", "User-Agent": "ER-Indian-Signal-Bot/1.0"},
        timeout=20,
    )
    response.raise_for_status()
    candles = response.json()

    if not isinstance(candles, list) or len(candles) < 51:
        raise ValueError(f"Coinbase returned insufficient candle data: {len(candles) if isinstance(candles, list) else 'invalid response'}")

    # Coinbase candles: [time, low, high, open, close, volume], newest first.
    candles.sort(key=lambda candle: int(candle[0]))
    # Ignore the currently forming 15-minute candle.
    completed_candles = candles[:-1]
    closes = [float(candle[4]) for candle in completed_candles]

    if len(closes) < 50:
        raise ValueError("Not enough completed 15-minute candles")
    return closes


def calculate_rsi(prices, period=14):
    if len(prices) <= period:
        raise ValueError("Not enough price data")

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
