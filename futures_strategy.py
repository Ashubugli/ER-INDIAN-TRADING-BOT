"""Spot-equivalent signal rules for Binance Futures; signal only."""
def signal_for_futures(rsi, close, ema20, ema50, ema200, ema20_prev,
                       ema50_prev, candle, previous_candle):
    # Same trend, RSI and candle confirmation as the spot strategy.
    bullish_trend = ema20 > ema50 and close > ema20 and ema20 > ema20_prev
    bearish_trend = ema20 < ema50 and close < ema20 and ema20 < ema20_prev
    bullish_candle = (candle["close"] > candle["open"]
                      and candle["close"] > previous_candle["close"])
    bearish_candle = (candle["close"] < candle["open"]
                      and candle["close"] < previous_candle["close"])
    if bullish_trend and 52 <= rsi <= 65 and bullish_candle:
        return "LONG"
    if bearish_trend and 35 <= rsi <= 48 and bearish_candle:
        return "SHORT"
    return "WAIT"
