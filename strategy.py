"""Three-vote, explainable ensemble for BTCUSDT 15m Futures signals."""
from market_data import calculate_ema, calculate_rsi, calculate_atr, calculate_macd_histogram, average


def analyse(candles):
    closes = [c["close"] for c in candles]
    volumes = [c["volume"] for c in candles]
    last, prev = candles[-1], candles[-2]
    price = last["close"]
    ema20, ema50, ema200 = (calculate_ema(closes, p) for p in (20, 50, 200))
    ema20_prev = calculate_ema(closes[:-1], 20)
    rsi = calculate_rsi(closes)
    atr = calculate_atr(candles)
    macd_hist = calculate_macd_histogram(closes)
    vol_avg = average(volumes[-21:-1])
    volume_ratio = volumes[-1] / vol_avg if vol_avg > 0 else 0.0
    candle_range = max(last["high"] - last["low"], 1e-9)
    body_ratio = abs(last["close"] - last["open"]) / candle_range
    bullish_candle = last["close"] > last["open"] and last["close"] > prev["high"]
    bearish_candle = last["close"] < last["open"] and last["close"] < prev["low"]

    # Independent, transparent rule sets: trend/momentum, statistical momentum,
    # and a hybrid confirmation layer. These are not machine-learning models.
    tech = 1 if price > ema20 > ema50 > ema200 and rsi >= 52 and macd_hist > 0 else (
        -1 if price < ema20 < ema50 < ema200 and rsi <= 48 and macd_hist < 0 else 0)
    returns = [(closes[i] / closes[i-1] - 1) for i in range(len(closes)-1)]
    short_momentum = sum(returns[-4:])
    medium_momentum = sum(returns[-16:])
    quant = 1 if short_momentum > 0 and medium_momentum > 0 and rsi >= 50 else (
        -1 if short_momentum < 0 and medium_momentum < 0 and rsi <= 50 else 0)
    hybrid = 1 if tech == 1 and quant == 1 and bullish_candle and volume_ratio >= 0.85 and body_ratio >= 0.35 else (
        -1 if tech == -1 and quant == -1 and bearish_candle and volume_ratio >= 0.85 and body_ratio >= 0.35 else 0)

    votes = [tech, quant, hybrid]
    long_votes, short_votes = votes.count(1), votes.count(-1)
    # Require full three-way directional agreement to avoid noisy overtrading.
    signal = "LONG" if long_votes == 3 else "SHORT" if short_votes == 3 else "WAIT"
    return {
        "signal": signal, "price": price, "rsi": rsi, "ema20": ema20,
        "ema50": ema50, "ema200": ema200, "atr": atr,
        "macd_hist": macd_hist, "volume_ratio": volume_ratio,
        "body_ratio": body_ratio, "votes": votes,
        "candle": "BULLISH" if last["close"] > last["open"] else "BEARISH" if last["close"] < last["open"] else "DOJI",
        "candle_time": last["time"],
    }
