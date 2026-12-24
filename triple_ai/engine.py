"""Single-engine Binance Spot strategy: EMA trend + confirmed range breakout.
Quant and hybrid engines are intentionally excluded from signal decisions.
"""
from statistics import mean

def ema(values, period):
    if len(values) < period:
        raise ValueError("insufficient candles for EMA")
    alpha = 2.0 / (period + 1)
    value = mean(values[:period])
    for price in values[period:]:
        value = alpha * price + (1 - alpha) * value
    return value

def rsi(values, period=14):
    changes = [b - a for a, b in zip(values, values[1:])]
    if len(changes) < period:
        raise ValueError("insufficient candles for RSI")
    gains = [max(x, 0) for x in changes]
    losses = [max(-x, 0) for x in changes]
    avg_gain, avg_loss = mean(gains[:period]), mean(losses[:period])
    for gain, loss in zip(gains[period:], losses[period:]):
        avg_gain = (avg_gain * (period - 1) + gain) / period
        avg_loss = (avg_loss * (period - 1) + loss) / period
    if avg_loss == 0:
        return 100.0 if avg_gain > 0 else 50.0
    rs = avg_gain / avg_loss
    return 100 - 100 / (1 + rs)

def analyze(c):
    if len(c) < 60:
        raise ValueError("Need at least 60 completed 15m candles")

    closes = [x["close"] for x in c]
    last, prev = c[-1], c[-2]
    ema20 = ema(closes, 20)
    ema50 = ema(closes, 50)
    rsi14 = rsi(closes)

    true_ranges = []
    for i in range(1, len(c)):
        candle, previous_close = c[i], c[i - 1]["close"]
        true_ranges.append(max(
            candle["high"] - candle["low"],
            abs(candle["high"] - previous_close),
            abs(candle["low"] - previous_close),
        ))
    atr14 = mean(true_ranges[-14:])

    # Breakout must be confirmed by a fully closed candle beyond the prior
    # eight-candle range, with aligned EMA trend and directional candle body.
    prior = c[-9:-1]
    prior_high = max(x["high"] for x in prior)
    prior_low = min(x["low"] for x in prior)
    bullish = (
        ema20 > ema50
        and last["close"] > ema20
        and last["close"] > last["open"]
        and last["close"] > prev["high"]
        and last["close"] > prior_high
        and 52 <= rsi14 <= 68
        and (last["close"] - last["open"]) >= 0.25 * atr14
    )
    bearish = (
        ema20 < ema50
        and last["close"] < ema20
        and last["close"] < last["open"]
        and last["close"] < prev["low"]
        and last["close"] < prior_low
        and 32 <= rsi14 <= 48
        and (last["open"] - last["close"]) >= 0.25 * atr14
    )

    vote = 1 if bullish else -1 if bearish else 0
    signal = "LONG" if vote == 1 else "SHORT" if vote == -1 else "WAIT"
    entry = last["close"]
    stop = entry - 1.5 * atr14 if vote == 1 else entry + 1.5 * atr14 if vote == -1 else None
    risk = abs(entry - stop) if stop is not None else None

    return {
        "signal": signal,
        "pair": "BTCUSDT",
        "market": "Binance USDⓈ-M Futures",
        "execution": "SIGNAL_ONLY_NO_ORDERS",
        "timeframe": "15m completed candles",
        "reference_close": entry,
        "candle_time": last["time"],
        "technical_vote": vote,
        "quant_vote": 0,
        "hybrid_vote": 0,
        "ensemble_score": vote,
        "rsi": rsi14,
        "ema20": ema20,
        "ema50": ema50,
        "quant_zscore": 0.0,
        "annualized_volatility": 0.0,
        "atr14": atr14,
        "stop_loss": stop,
        "target_1": entry + risk if vote == 1 else entry - risk if vote == -1 else None,
        "target_2": entry + 2 * risk if vote == 1 else entry - 2 * risk if vote == -1 else None,
        "warning": "Single technical trend-breakout engine for Binance USDⓈ-M Futures. LONG/SHORT are signals only; no orders are placed. Verify leverage, funding and liquidation risk independently."
    }
