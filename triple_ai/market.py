"""Public Binance Spot market data only; no API keys or order endpoints."""
import requests
URL="https://data-api.binance.vision/api/v3/klines"
def completed_candles(symbol="BTCUSDT"):
    if symbol!="BTCUSDT":raise ValueError("Initial release is locked to BTCUSDT Spot")
    r=requests.get(URL,params={"symbol":symbol,"interval":"15m","limit":100},headers={"User-Agent":"ER-Indian-Triple-AI/1.0"},timeout=15)
    r.raise_for_status(); rows=r.json()
    if not isinstance(rows,list) or len(rows)<61:raise ValueError("Binance returned insufficient candle data")
    return [{"time":int(x[0])//1000,"open":float(x[1]),"high":float(x[2]),"low":float(x[3]),"close":float(x[4])} for x in rows[:-1]]
