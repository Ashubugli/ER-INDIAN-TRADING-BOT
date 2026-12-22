"""Conservative Futures direction filter. Signal-only; never places orders."""
def signal_for_futures(rsi, close, ema20, ema50, ema200, ema20_prev,
                       ema50_prev, candle, previous_candle):
    up = close > ema200 and ema20 > ema50 and ema20 > ema20_prev and ema50 >= ema50_prev
    down = close < ema200 and ema20 < ema50 and ema20 < ema20_prev and ema50 <= ema50_prev
    bull = candle["close"] > candle["open"] and candle["close"] > previous_candle["high"]
    bear = candle["close"] < candle["open"] and candle["close"] < previous_candle["low"]
    if up and 52 <= rsi <= 68 and bull:
        return "LONG"
    if down and 32 <= rsi <= 48 and bear:
        return "SHORT"
    return "WAIT"
