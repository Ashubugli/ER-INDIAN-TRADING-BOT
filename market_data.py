
import requests

def get_market_data():
    url = "https://api.binance.com/api/v3/klines"

    params = {
        "symbol": "BTCUSDT",
        "interval": "1m",
        "limit": 100
    }

    response = requests.get(url, params=params, timeout=15)
    response.raise_for_status()

    candles = response.json()

    closing_prices = [
        float(candle[4]) for candle in candles
    ]

    return closing_prices


def calculate_rsi(prices, period=14):
    if len(prices) <= period:
        raise ValueError("Not enough price data")

    gains = []
    losses = []

    for i in range(1, len(prices)):
        change = prices[i] - prices[i - 1]
        gains.append(max(change, 0))
        losses.append(max(-change, 0))

    avg_gain = sum(gains[:period]) / period
    avg_loss = sum(losses[:period]) / period

    for i in range(period, len(gains)):
        avg_gain = (
            avg_gain * (period - 1) + gains[i]
        ) / period

        avg_loss = (
            avg_loss * (period - 1) + losses[i]
        ) / period

    if avg_loss == 0:
        return 100.0

    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))
