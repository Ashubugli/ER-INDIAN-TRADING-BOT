"""Public Binance USDⓈ-M Futures market data; no account or order endpoints."""
import requests

FUTURES_URL = "https://fapi.binance.com/fapi/v1/klines"

def completed_candles(symbol="BTCUSDT"):
    symbol = symbol.upper()
    if symbol != "BTCUSDT":
        raise ValueError("Initial release is locked to BTCUSDT")
    response = requests.get(
        FUTURES_URL,
        params={"symbol": symbol, "interval": "15m", "limit": 100},
        headers={"User-Agent": "ER-Indian-Futures-Signals/1.0"},
        timeout=15,
    )
    response.raise_for_status()
    rows = response.json()
    if not isinstance(rows, list) or len(rows) < 61:
        raise ValueError("Binance Futures returned insufficient candle data")
    # Drop the still-forming candle; decisions use completed 15m candles only.
    return [
        {"time": int(row[0]) // 1000, "open": float(row[1]),
         "high": float(row[2]), "low": float(row[3]), "close": float(row[4])}
        for row in rows[:-1]
    ]
