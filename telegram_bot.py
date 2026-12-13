"""Telegram command listener for ER INDIAN TRADING BOT.

Signal-only: reads public Binance spot candles and never places orders.
Run as a long-lived Render Background Worker.
"""
import logging
import os
import time
from datetime import datetime, timezone

import requests

from market_data import (
    get_market_data,
    calculate_rsi,
    calculate_ema,
    calculate_atr,
)
from strategy import trading_signal

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)
log = logging.getLogger("er-indian-telegram-bot")

TELEGRAM_API = "https://api.telegram.org"
POLL_TIMEOUT = 25


def telegram_call(token, method, *, params=None, json_body=None, timeout=35):
    url = f"{TELEGRAM_API}/bot{token}/{method}"
    response = requests.post(url, params=params, json=json_body, timeout=timeout)
    response.raise_for_status()
    payload = response.json()
    if not payload.get("ok"):
        raise RuntimeError(payload.get("description", "Telegram API error"))
    return payload["result"]


def build_signal_message():
    candles = get_market_data(symbol="BTCUSDT", granularity=900)
    closes = [candle["close"] for candle in candles]

    rsi = calculate_rsi(closes)
    ema20 = calculate_ema(closes, 20)
    ema50 = calculate_ema(closes, 50)
    ema20_previous = calculate_ema(closes[:-1], 20)
    atr = calculate_atr(candles, 14)

    last_candle = candles[-1]
    price = last_candle["close"]
    previous_candle = candles[-2]
    signal = trading_signal(
        rsi, price, ema20, ema50, ema20_previous, last_candle, previous_candle
    )
    candle_time = datetime.fromtimestamp(
        last_candle["time"], timezone.utc
    ).strftime("%Y-%m-%d %H:%M UTC")

    lines = [
        "🤖 ER INDIAN TRADING BOT",
        f"Signal: {signal}",
        "Pair: BTCUSDT (Binance Spot public data)",
        "Timeframe: 15 minutes — completed candle",
        f"Reference close: {price:,.2f} USDT",
        f"RSI(14): {rsi:.2f}",
        f"EMA 20: {ema20:,.2f} USDT",
        f"EMA 50: {ema50:,.2f} USDT",
        f"ATR(14): {atr:,.2f} USDT",
        "Last candle: " + ("BULLISH" if last_candle["close"] > last_candle["open"] else "BEARISH" if last_candle["close"] < last_candle["open"] else "DOJI"),
        f"Candle time: {candle_time}",
    ]

    if signal == "BUY":
        stop = price - 1.5 * atr
        risk = price - stop
        lines.extend([
            f"Reference entry: {price:,.2f} USDT",
            f"Indicative stop loss: {stop:,.2f} USDT",
            f"Target 1 (1R): {price + risk:,.2f} USDT",
            f"Target 2 (2R): {price + 2 * risk:,.2f} USDT",
        ])
    elif signal == "SELL":
        stop = price + 1.5 * atr
        risk = stop - price
        lines.extend([
            f"Reference entry: {price:,.2f} USDT",
            f"Indicative stop loss: {stop:,.2f} USDT",
            f"Target 1 (1R): {price - risk:,.2f} USDT",
            f"Target 2 (2R): {price - 2 * risk:,.2f} USDT",
        ])

    lines.extend([
        "Signal only — no trade was placed.",
        "BUY/SELL require trend, RSI range and candle confirmation; otherwise WAIT.",
        "This is an educational indicator, not a profit guarantee.",
        "Check the live price and reassess before making any trade.",
    ])
    return "\n".join(lines)


def send_message(token, chat_id, text):
    telegram_call(
        token,
        "sendMessage",
        json_body={"chat_id": chat_id, "text": text},
        timeout=20,
    )


def handle_update(token, update):
    message = update.get("message") or update.get("edited_message")
    if not message or not message.get("text"):
        return

    chat_id = message["chat"]["id"]
    command = message["text"].strip().split()[0].split("@")[0].lower()

    if command in ("/start", "/help"):
        send_message(
            token,
            chat_id,
            "नमस्ते! ER INDIAN TRADING BOT चालू है.\n"
            "/signal भेजें और BTCUSDT का 15-minute BUY / SELL / WAIT signal पाएँ.\n"
            "यह केवल signal देता है — कोई trade या order नहीं लगाता.",
        )
    elif command == "/signal":
        send_message(token, chat_id, "BTCUSDT 15m data चेक कर रहा हूँ…")
        try:
            report = build_signal_message()
        except Exception:
            log.exception("Could not calculate signal")
            report = (
                "अभी signal नहीं मिल पाया। Market-data service में समस्या है। "
                "थोड़ी देर बाद /signal फिर भेजें।"
            )
        send_message(token, chat_id, report)


def main():
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    if not token:
        raise RuntimeError("Render environment variable TELEGRAM_BOT_TOKEN is required")

    # Long polling requires any previous webhook to be removed.
    telegram_call(token, "deleteWebhook", json_body={"drop_pending_updates": False})
    log.info("Telegram signal bot is running. No trading/order functions are used.")

    offset = None
    while True:
        try:
            params = {"timeout": POLL_TIMEOUT}
            if offset is not None:
                params["offset"] = offset
            updates = telegram_call(
                token,
                "getUpdates",
                params=params,
                timeout=POLL_TIMEOUT + 10,
            )
            for update in updates:
                offset = update["update_id"] + 1
                try:
                    handle_update(token, update)
                except Exception:
                    log.exception("Failed to handle Telegram update")
        except requests.RequestException:
            log.exception("Telegram network error; retrying in 5 seconds")
            time.sleep(5)
        except Exception:
            log.exception("Telegram polling error; retrying in 5 seconds")
            time.sleep(5)


if __name__ == "__main__":
    main()
