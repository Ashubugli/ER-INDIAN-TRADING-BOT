def trading_signal(
    rsi,
    last_close,
    ema20,
    ema50,
    ema20_previous,
    last_candle=None,
    previous_candle=None,
):
    """Conservative 15m trend, momentum and candle-confirmation filter.

    Returns BUY, SELL or WAIT. This is an educational filter, not a prediction.
    """
    bullish_trend = (
        ema20 > ema50
        and last_close > ema20
        and ema20 > ema20_previous
    )
    bearish_trend = (
        ema20 < ema50
        and last_close < ema20
        and ema20 < ema20_previous
    )

    # Require a completed candle in the signal direction and progress
    # beyond the previous completed candle's close.
    bullish_candle = False
    bearish_candle = False
    if last_candle is not None and previous_candle is not None:
        bullish_candle = (
            last_candle["close"] > last_candle["open"]
            and last_candle["close"] > previous_candle["close"]
        )
        bearish_candle = (
            last_candle["close"] < last_candle["open"]
            and last_candle["close"] < previous_candle["close"]
        )

    if bullish_trend and 52 <= rsi <= 65 and bullish_candle:
        return "BUY"
    if bearish_trend and 35 <= rsi <= 48 and bearish_candle:
        return "SELL"
    return "WAIT"
