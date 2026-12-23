"""Telegram notifications for Binance Spot signals only; never log credentials."""
import logging
import os
import requests

def _price(value):
    return "—" if value is None else f"{value:,.2f} USDT"

def send_signal(item):
    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.getenv("TELEGRAM_CHAT_ID", "").strip()
    if not token or not chat_id:
        logging.error("Telegram disabled: required environment variables are missing")
        return False
    message = (
        "🤖 ER INDIAN — TRIPLE AI SPOT SIGNALS\n"
        "Market: BINANCE SPOT | Pair: BTCUSDT\n"
        f"Timeframe: 15m completed candle | UTC: {item['checked_at']}\n"
        f"Signal: {item['signal']}\n"
        f"Reference: {_price(item['reference_close'])}\n"
        f"AI votes (Technical / Quant / Hybrid): {item['technical_vote']} / {item['quant_vote']} / {item['hybrid_vote']}\n"
        f"Ensemble score: {item['ensemble_score']}\n"
        f"RSI(14): {item['rsi']:.2f} | EMA20: {_price(item['ema20'])} | EMA50: {_price(item['ema50'])}\n"
        f"Stop loss: {_price(item['stop_loss'])}\n"
        f"Target 1: {_price(item['target_1'])} | Target 2: {_price(item['target_2'])}\n"
        "Mode: SIGNAL ONLY — NO ORDERS\n"
        "SELL means exit/avoid spot holdings; no short selling. Research signal, not guaranteed profit."
    )
    try:
        response = requests.post(
            "https://api.telegram.org/bot" + token + "/sendMessage",
            json={"chat_id": chat_id, "text": message, "disable_web_page_preview": True},
            timeout=15,
        )
        try:
            payload = response.json()
        except ValueError:
            payload = {}
        if response.status_code != 200 or not payload.get("ok"):
            logging.error("Telegram delivery rejected (HTTP %s): %s",
                          response.status_code, payload.get("description", "no Telegram error details"))
            return False
        logging.info("Telegram Binance Spot signal delivered")
        return True
    except requests.RequestException as exc:
        logging.error("Telegram network request failed (%s)", type(exc).__name__)
        return False
