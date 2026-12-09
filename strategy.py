from config import RSI_BUY, RSI_SELL

def trading_signal(rsi):
    if rsi < RSI_BUY:
        return "BUY"
    if rsi > RSI_SELL:
        return "SELL"
    return "WAIT"
