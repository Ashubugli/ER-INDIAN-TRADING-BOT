"""Optional Telegram channel notifications for the dual-market signal bot."""
import logging
import os
import requests

def _price(value):
    return "—" if value is None else f"{value:,.2f} USDT"

def _market_block(title, item):
    return (
        f"{title}\n"
        f"Signal: {item['signal']}\n"
        f"Reference: {_price(item['reference_close'])}\n"
        f"AI votes (Technical / Quant / Hybrid): {item['technical_vote']} / {item['quant_vote']} / {item['hybrid_vote']}\n"
        f"RSI(14): {item['rsi']:.2f} | EMA20: {_price(item['ema20'])} | EMA50: {_price(item['ema50'])}\n"
        f"Stop loss: {_price(item['stop_loss'])}\n"
        f"Target 1: {_price(item['target_1'])} | Target 2: {_price(item['target_2'])}"
    )

def send_combined_signal(results):
    token = os.getenv("TRIPLE_AI_TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.getenv("TRIPLE_AI_TELEGRAM_CHAT_ID", "").strip()
    if not token or not chat_id:
        logging.info("Telegram disabled: configure TRIPLE_AI_TELEGRAM_BOT_TOKEN and TRIPLE_AI_TELEGRAM_CHAT_ID")
        return False
    if set(results) != {"spot", "futures"}:
        logging.warning("Telegram skipped: both Spot and Futures results are required")
        return False
    spot, futures = results["spot"], results["futures"]
    if spot["candle_time"] != futures["candle_time"]:
        logging.warning("Telegram skipped: Spot/Futures candle timestamps do not match")
        return False
    message = (
        "🤖 ER INDIAN — TRIPLE AI SIGNALS\n"
        f"Pair: BTCUSDT | Timeframe: 15m completed candle\n"
        f"Candle (UTC): {spot['checked_at']}\n"
        "Mode: SIGNAL ONLY — NO ORDERS\n\n"
        + _market_block("🟢 BINANCE SPOT", spot)
        + "\n\n"
        + _market_block("🔵 BINANCE USDⓈ-M FUTURES", futures)
        + "\n\nRisk note: Futures signal is not leverage or liquidation-safe trade advice. Validate in paper/testnet mode."
    )
    response = requests.post(
        f"https://api.telegram.org/bot{token}/sendMessage",
        json={"chat_id": chat_id, "text": message, "disable_web_page_preview": True},
        timeout=15,
    )
    response.raise_for_status()
    payload = response.json()
    if not payload.get("ok"):
        raise RuntimeError("Telegram API rejected the notification")
    logging.info("Telegram combined Spot + Futures signal delivered")
    return True
