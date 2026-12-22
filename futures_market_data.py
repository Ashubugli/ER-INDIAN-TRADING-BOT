"""Binance USDⓈ-M Futures public market data (no API key, no orders)."""
import requests

BASE_URL = "https://fapi.binance.com"
HEADERS = {"Accept": "application/json", "User-Agent": "ER-Indian-Futures-Signal-Bot/1.0"}

def get_futures_candles(symbol="BTCUSDT", interval="15m", limit=250):
    symbol = symbol.upper()
    if not symbol.endswith("USDT"):
        raise ValueError("Only USDT-margined USDⓈ-M Futures symbols are supported.")
    response = requests.get(
        f"{BASE_URL}/fapi/v1/klines",
        params={"symbol": symbol, "interval": interval, "limit": limit},
        headers=HEADERS,
        timeout=20,
    )
    if response.status_code == 451:
        # Preserve the exchange's public explanation for troubleshooting.
        detail = response.text[:500].replace("\\n", " ")
        raise ValueError(f"Binance Futures HTTP 451: {detail}")
    response.raise_for_status()
    rows = response.json()
    if not isinstance(rows, list) or len(rows) < 205:
        raise ValueError("Insufficient Futures candle data")
    rows = rows[:-1]  # Exclude the currently forming candle.
    return [{"time": int(r[0]) // 1000, "open": float(r[1]), "high": float(r[2]),
             "low": float(r[3]), "close": float(r[4]), "volume": float(r[5])} for r in rows]

def get_futures_mark_and_funding(symbol="BTCUSDT"):
    response = requests.get(
        f"{BASE_URL}/fapi/v1/premiumIndex",
        params={"symbol": symbol.upper()}, headers=HEADERS, timeout=20
    )
    response.raise_for_status()
    data = response.json()
    return float(data["markPrice"]), float(data["lastFundingRate"])
