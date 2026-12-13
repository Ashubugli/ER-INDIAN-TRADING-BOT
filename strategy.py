def trading_signal(rsi, last_close, ema20, ema50, ema20_previous):
    """15m trend/momentum filter. Signals are educational indicators, not predictions."""
    bullish_trend = ema20 > ema50 and last_close > ema20 and ema20 > ema20_previous
    bearish_trend = ema20 < ema50 and last_close < ema20 and ema20 < ema20_previous

    # Avoid chasing stretched momentum; neutral conditions return WAIT.
    if bullish_trend and 50 <= rsi <= 65:
        return "BUY"
    if bearish_trend and 35 <= rsi <= 50:
        return "SELL"
    return "WAIT"
