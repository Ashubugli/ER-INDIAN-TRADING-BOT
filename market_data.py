from binance.client import Client


def get_market_data(client, symbol="BTCUSDT", interval=Client.KLINE_INTERVAL_15MINUTE):
    """Return closes from completed candles only (ignore the still-open candle)."""
    candles = client.get_klines(symbol=symbol, interval=interval, limit=101)
    completed_candles = candles[:-1]
    closes = [float(candle[4]) for candle in completed_candles]

    if len(closes) < 50:
        raise ValueError("Not enough completed candle data")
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
