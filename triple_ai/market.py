"""Public Binance Spot market data only; no account or order endpoints."""
import requests

SPOT_URL = "https://data-api.binance.vision/api/v3/klines"

def completed_candles(symbol="BTCUSDT"):
    symbol = symbol.upper()
    if symbol != "BTCUSDT":
        raise ValueError("Initial release is locked to BTCUSDT")
    response = requests.get(
        SPOT_URL,
        params={"symbol": symbol, "interval": "15m", "limit": 100},
        headers={"User-Agent": "ER-Indian-Triple-AI/1.2"},
        timeout=15,
    )
    response.raise_for_status()
    rows = response.json()
    if not isinstance(rows, list) or len(rows) < 61:
        raise ValueError("Binance Spot returned insufficient candle data")
    return [
        {"time": int(row[0]) // 1000, "open": float(row[1]),
         "high": float(row[2]), "low": float(row[3]), "close": float(row[4])}
        for row in rows[:-1]
    ]
