import logging
import os
from datetime import datetime, timezone

from market_data import get_market_data, calculate_rsi, calculate_ema
from strategy import trading_signal


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)
log = logging.getLogger("er-indian-signal-bot")


def main():
    symbol = os.getenv("BOT_SYMBOL", "BTCUSDT").upper()
    closes = get_market_data(symbol=symbol, granularity=900)

    rsi = calculate_rsi(closes)
    ema20 = calculate_ema(closes, 20)
    ema50 = calculate_ema(closes, 50)
    last_close = closes[-1]
    signal = trading_signal(rsi, last_close, ema20, ema50)

    print("=" * 52)
    print("ER INDIAN TRADING BOT — SIGNAL ONLY")
    print(f"Signal time (UTC): {datetime.now(timezone.utc).isoformat()}")
    print(f"Requested symbol: {symbol}")
    print("Market data source: Coinbase public BTC-USD")
    print("Timeframe: 15 minutes (completed candles only)")
    print(f"Last completed close: {last_close:.2f} USD")
    print(f"RSI(14): {rsi:.2f}")
    print(f"EMA(20): {ema20:.2f} USD")
    print(f"EMA(50): {ema50:.2f} USD")
    print(f"SIGNAL: {signal}")
    print("Note: BTC-USD is a USD proxy, not exact BTCUSDT pricing.")
    print("No orders have been placed.")
    print("=" * 52)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        log.exception("Signal run failed: %s", exc)
        raise
