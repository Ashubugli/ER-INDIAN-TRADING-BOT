import logging
import os
from datetime import datetime, timezone

import requests

from market_data import get_market_data, calculate_rsi, calculate_ema
from strategy import trading_signal


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)
log = logging.getLogger("er-indian-signal-bot")


def send_telegram_notification(message):
    """Send a signal message using GitHub Actions repository secrets."""
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")

    if not token or not chat_id:
        raise RuntimeError(
            "Missing TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID GitHub Actions secret"
        )

    url = f"https://api.telegram.org/bot{token}/sendMessage"
    response = requests.post(
        url,
        json={"chat_id": chat_id, "text": message},
        timeout=20,
    )
    response.raise_for_status()
    payload = response.json()
    if not payload.get("ok"):
        raise RuntimeError(f"Telegram API rejected the message: {payload.get('description', 'unknown error')}")
    log.info("Telegram notification sent successfully.")


def main():
    symbol = os.getenv("BOT_SYMBOL", "BTCUSDT").upper()
    closes = get_market_data(symbol=symbol, granularity=900)

    rsi = calculate_rsi(closes)
    ema20 = calculate_ema(closes, 20)
    ema50 = calculate_ema(closes, 50)
    last_close = closes[-1]
    signal = trading_signal(rsi, last_close, ema20, ema50)
    signal_time = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    print("=" * 52)
    print("ER INDIAN TRADING BOT — SIGNAL ONLY")
    print(f"Signal time: {signal_time}")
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

    message = (
        "🤖 ER INDIAN TRADING BOT\n"
        f"Signal: {signal}\n"
        f"Pair: BTC/USD (Coinbase public data; USD proxy for BTCUSDT)\n"
        "Timeframe: 15 minutes\n"
        f"Price: \${last_close:,.2f}\n"
        f"RSI(14): {rsi:.2f}\n"
        f"EMA 20: \${ema20:,.2f}\n"
        f"EMA 50: \${ema50:,.2f}\n"
        f"Time: {signal_time}\n"
        "Signal only — no trade was placed. Verify independently before trading."
    )
    send_telegram_notification(message)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        log.exception("Signal run failed: %s", exc)
        raise
