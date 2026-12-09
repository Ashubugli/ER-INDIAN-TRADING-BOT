 binance.client import Client

def get_market_data(client, symbol="BTCUSDT", interval=Client.KLINE_INTERVAL_1MINUTE):
    candles = client.get_klines(symbol=symbol, interval=interval, limit=100)
    closfromes = [float(c[4]) for c in candles]
    if len(closes) < 15:
        raise ValueError("Not enough candle data")
    return closes

def calculate_rsi(prices, period=14):
    if len(prices) <= period:
        raise ValueError("Not enough price data")
    gains, losses = [], []
    for i in range(1, len(prices)):
        change = prices[i] - prices[i-1]
        gains.append(max(change, 0))
        losses.append(max(-change, 0))
    avg_gain = sum(gains[:period]) / period
    avg_loss = sum(losses[:period]) / period
    for i in range(period, len(gains)):
        avg_gain = (avg_gain*(period-1)+gains[i]) / period
        avg_loss = (avg_loss*(period-1)+losses[i]) / period
    if avg_loss == 0:
        return 100.0
    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))
