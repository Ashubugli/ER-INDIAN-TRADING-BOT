"""Public Binance Spot and USDⓈ-M Futures market data only.
No API keys, account endpoints, leverage settings, or order endpoints are used.
"""
import requests

SPOT_URL = "https://data-api.binance.vision/api/v3/klines"
FUTURES_URL = "https://fapi.binance.com/fapi/v1/klines"

def completed_candles(symbol="BTCUSDT", market="spot"):
    symbol = symbol.upper()
    if symbol != "BTCUSDT":
        raise ValueError("Initial release is locked to BTCUSDT")
    mode = market.lower()
    if mode == "spot":
        url = SPOT_URL
        label = "Binance Spot"
    elif mode in ("futures", "usdt-m", "usdt_m"):
        url = FUTURES_URL
        label = "Binance USDⓈ-M Futures"
    else:
        raise ValueError("market must be 'spot' or 'futures'")
    response = requests.get(
        url,
        params={"symbol": symbol, "interval": "15m", "limit": 100},
        headers={"User-Agent": "ER-Indian-Triple-AI/1.1"},
        timeout=15,
    )
    response.raise_for_status()
    rows = response.json()
    if not isinstance(rows, list) or len(rows) < 61:
        raise ValueError(f"{label} returned insufficient candle data")
    # Binance includes the still-forming candle as the last row.
    return [
        {
            "time": int(row[0]) // 1000,
            "open": float(row[1]),
            "high": float(row[2]),
            "low": float(row[3]),
            "close": float(row[4]),
        }
        for row in rows[:-1]
    ]
