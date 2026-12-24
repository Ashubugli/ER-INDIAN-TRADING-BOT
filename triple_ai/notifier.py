"""Telegram notifications for Binance USDⓈ-M Futures signals only."""
import logging
import os
import requests

from signal_card import create_signal_card

def _price(value):
    return "—" if value is None else f"{value:,.2f} USDT"

def send_signal(item):
    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.getenv("TELEGRAM_CHAT_ID", "").strip()
    if not token or not chat_id:
        logging.error("Telegram disabled: required environment variables are missing")
        return False
    timeframe = item.get("timeframe", "15m")
    message = (
        "🤖 ER INDIAN — BINANCE FUTURES SIGNALS\n"
        "Market: BINANCE USDⓈ-M FUTURES | Pair: BTCUSDT PERPETUAL\n"
        f"Timeframe: {timeframe} completed candle | UTC: {item['checked_at']}\n"
        f"🔴 𝗦𝗜𝗚𝗡𝗔𝗟: {item['signal']} 🔴\n"
        f"Reference: {_price(item['reference_close'])}\n"
        f"Stop loss: {_price(item['stop_loss'])}\n"
        f"Target 1: {_price(item['target_1'])} | Target 2: {_price(item['target_2'])}\n"
        f"RSI(14): {item['rsi']:.2f} | EMA20: {_price(item['ema20'])} | EMA50: {_price(item['ema50'])}\n"
        "Mode: SIGNAL ONLY — NO ORDERS\n"
        "Futures are high risk. LONG/SHORT are research signals, not guaranteed profit."
    )
    try:
        card = create_signal_card(item.get("signal", "WAIT"))
        response = requests.post(
            "https://api.telegram.org/bot" + token + "/sendPhoto",
            data={"chat_id": chat_id, "caption": message},
            files={"photo": ("er-futures-signal.png", card, "image/png")},
            timeout=30,
        )
        try:
            payload = response.json()
        except ValueError:
            payload = {}
        if response.status_code != 200 or not payload.get("ok"):
            logging.error("Telegram delivery rejected (HTTP %s): %s",
                          response.status_code, payload.get("description", "no Telegram error details"))
            return False
        logging.info("Telegram Binance Futures signal delivered (%s)", timeframe)
        return True
    except requests.RequestException as exc:
        logging.error("Telegram network request failed (%s)", type(exc).__name__)
        return False
