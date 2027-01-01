"""Multi-timeframe, anti-chop ensemble for BTCUSDT 15m Futures."""
from market_data import calculate_ema, calculate_rsi, calculate_atr, calculate_macd_histogram, average


def analyse(candles, higher_candles):
    if len(candles) < 220 or len(higher_candles) < 205:
        raise ValueError("Insufficient candles for multi-timeframe confirmation")
    closes = [c["close"] for c in candles]
    volumes = [c["volume"] for c in candles]
    htf_closes = [c["close"] for c in higher_candles]
    last, prev = candles[-1], candles[-2]
    price = last["close"]
    ema20, ema50, ema200 = (calculate_ema(closes, p) for p in (20, 50, 200))
    ema20_prev = calculate_ema(closes[:-1], 20)
    ema50_prev = calculate_ema(closes[:-1], 50)
    rsi = calculate_rsi(closes)
    atr = calculate_atr(candles)
    macd_hist = calculate_macd_histogram(closes)
    vol_avg = average(volumes[-21:-1])
    volume_ratio = volumes[-1] / vol_avg if vol_avg > 0 else 0.0
    candle_range = max(last["high"] - last["low"], 1e-9)
    body_ratio = abs(last["close"] - last["open"]) / candle_range
    bullish_candle = last["close"] > last["open"] and last["close"] > prev["high"]
    bearish_candle = last["close"] < last["open"] and last["close"] < prev["low"]

    htf_price = htf_closes[-1]
    htf_ema20, htf_ema50, htf_ema200 = (calculate_ema(htf_closes, p) for p in (20, 50, 200))
    htf_long = htf_price > htf_ema200 and htf_ema20 > htf_ema50 and htf_ema50 > htf_ema200
    htf_short = htf_price < htf_ema200 and htf_ema20 < htf_ema50 and htf_ema50 < htf_ema200

    # Avoid flat/choppy conditions: require directional EMA separation and a real candle body.
    ema_spread = abs(ema20 - ema50) / price
    ema_slope_up = ema20 > ema20_prev and ema50 >= ema50_prev
    ema_slope_down = ema20 < ema20_prev and ema50 <= ema50_prev
    tech = 1 if (price > ema20 > ema50 and ema_slope_up and htf_long
                 and 52 <= rsi <= 68 and macd_hist > 0) else (
        -1 if (price < ema20 < ema50 and ema_slope_down and htf_short
               and 32 <= rsi <= 48 and macd_hist < 0) else 0)

    returns = [(closes[i] / closes[i-1] - 1) for i in range(len(closes)-1)]
    short_momentum, medium_momentum = sum(returns[-4:]), sum(returns[-16:])
    quant = 1 if short_momentum > 0 and medium_momentum > 0 and rsi >= 52 else (
        -1 if short_momentum < 0 and medium_momentum < 0 and rsi <= 48 else 0)

    # Confirmation requires a completed-candle break, meaningful body and above-average activity.
    hybrid = 1 if (tech == 1 and quant == 1 and bullish_candle
                   and volume_ratio >= 1.10 and body_ratio >= 0.50) else (
        -1 if (tech == -1 and quant == -1 and bearish_candle
               and volume_ratio >= 1.10 and body_ratio >= 0.50) else 0)

    # Block entries when the fast/slow EMAs are compressed: typical sideways-market trap.
    no_chop = ema_spread >= 0.0007 and atr / price >= 0.0008
    votes = [tech, quant, hybrid]
    long_votes, short_votes = votes.count(1), votes.count(-1)
    signal = "LONG" if no_chop and long_votes == 3 else "SHORT" if no_chop and short_votes == 3 else "WAIT"
    reasons = []
    if not no_chop:
        reasons.append("EMA/ATR compression: sideways-market filter")
    if not htf_long and not htf_short:
        reasons.append("1H trend is not aligned")
    if signal == "WAIT" and not reasons:
        reasons.append("Three-way confirmation or breakout/volume condition missing")
    return {
        "signal": signal, "price": price, "rsi": rsi, "ema20": ema20,
        "ema50": ema50, "ema200": ema200, "atr": atr,
        "macd_hist": macd_hist, "volume_ratio": volume_ratio,
        "body_ratio": body_ratio, "votes": votes,
        "htf_trend": "BULLISH" if htf_long else "BEARISH" if htf_short else "NEUTRAL",
        "reason": "; ".join(reasons) if reasons else "All filters aligned",
        "candle": "BULLISH" if last["close"] > last["open"] else "BEARISH" if last["close"] < last["open"] else "DOJI",
        "candle_time": last["time"],
    }
