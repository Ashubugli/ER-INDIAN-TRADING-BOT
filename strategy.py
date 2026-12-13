def trading_signal(rsi, last_close, ema20, ema50):
    """Conservative 15m trend filter. This is an indicator, not a prediction."""
    if ema20 > ema50 and last_close > ema20 and 50 < rsi < 70:
        return "BUY"
    if ema20 < ema50 and last_close < ema20 and 30 < rsi < 50:
        return "SELL"
    return "WAIT"
