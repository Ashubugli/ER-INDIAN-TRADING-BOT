"""Public Binance USDⓈ-M Futures market data; public endpoints only."""
import requests

FUTURES_URL = "https://fapi.binance.com/fapi/v1/klines"
ALLOWED_INTERVALS = {"5m", "15m", "1h", "4h"}

def completed_candles(symbol="BTCUSDT", interval="15m"):
    symbol = symbol.upper()
    if symbol != "BTCUSDT":
        raise ValueError("Initial release is locked to BTCUSDT")
    if interval not in ALLOWED_INTERVALS:
        raise ValueError("Unsupported timeframe")
    response = requests.get(
        FUTURES_URL,
        params={"symbol": symbol, "interval": interval, "limit": 100},
        headers={"User-Agent": "ER-Indian-Futures-Signals/1.1"},
        timeout=15,
    )
    response.raise_for_status()
    rows = response.json()
    if not isinstance(rows, list) or len(rows) < 61:
        raise ValueError("Binance Futures returned insufficient candle data")
    return [
        {"time": int(row[0]) // 1000, "open": float(row[1]),
         "high": float(row[2]), "low": float(row[3]), "close": float(row[4])}
        for row in rows[:-1]
    ]
