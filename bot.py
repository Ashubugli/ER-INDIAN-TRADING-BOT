import logging
import os

from binance.client import Client

from market_data import get_market_data, calculate_rsi, calculate_ema
from strategy import trading_signal


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)
log = logging.getLogger("er-indian-signal-bot")


def main():
    symbol = os.getenv("BOT_SYMBOL", "BTCUSDT").upper()

    # Public market data only. No API key, account access, or order permissions.
    client = Client()
    closes = get_market_data(
        client,
        symbol=symbol,
        interval=Client.KLINE_INTERVAL_15MINUTE,
    )

    rsi = calculate_rsi(closes)
    ema20 = calculate_ema(closes, 20)
    ema50 = calculate_ema(closes, 50)
    last_close = closes[-1]

    signal = trading_signal(rsi, last_close, ema20, ema50)

    print("=" * 48)
    print("ER INDIAN TRADING BOT — SIGNAL ONLY")
    print(f"Symbol: {symbol}")
    print("Timeframe: 15 minutes (completed candles)")
    print(f"Last completed close: {last_close:.2f} USDT")
    print(f"RSI(14): {rsi:.2f}")
    print(f"EMA(20): {ema20:.2f}")
    print(f"EMA(50): {ema50:.2f}")
    print(f"SIGNAL: {signal}")
    print("No orders have been placed.")
    print("=" * 48)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        log.exception("Signal run failed: %s", exc)
        raise
