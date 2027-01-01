import logging
import os
from datetime import datetime, timezone
import requests

from market_data import get_market_data
from strategy import analyse
from signal_card import create_signal_card

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("er-indian-futures")


def send_telegram(message, signal):
    token, chat_id = os.getenv("TELEGRAM_BOT_TOKEN"), os.getenv("TELEGRAM_CHAT_ID")
    if not token or not chat_id:
        raise RuntimeError("Missing TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID GitHub Actions secrets")
    response = requests.post(
        f"https://api.telegram.org/bot{token}/sendPhoto",
        data={"chat_id": chat_id, "caption": message},
        files={"photo": ("er-futures-signal.png", create_signal_card(signal), "image/png")},
        timeout=30,
    )
    response.raise_for_status()
    payload = response.json()
    if not payload.get("ok"):
        raise RuntimeError(f"Telegram rejected message: {payload.get('description', 'unknown error')}")


def main():
    candles = get_market_data("BTCUSDT", 900, 300)
    result = analyse(candles)
    signal, price, atr = result["signal"], result["price"], result["atr"]
    # Reference levels only; actual fill, fees, funding and slippage differ.
    if signal == "LONG":
        stop, target1, target2 = price - 1.5 * atr, price + 1.5 * atr, price + 3.0 * atr
    elif signal == "SHORT":
        stop, target1, target2 = price + 1.5 * atr, price - 1.5 * atr, price - 3.0 * atr
    else:
        stop = target1 = target2 = None

    candle_time = datetime.fromtimestamp(result["candle_time"], timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    votes = result["votes"]
    lines = [
        "🤖 ER INDIAN — TRIPLE CHECK FUTURES SIGNAL",
        f"🔴 SIGNAL: {signal}",
        "Market: Binance USDⓈ-M Futures | BTCUSDT",
        "Timeframe: 15 minutes | Completed candle only",
        f"Reference close: {price:,.2f} USDT",
        f"RSI(14): {result['rsi']:.2f}",
        f"EMA 20 / 50 / 200: {result['ema20']:,.2f} / {result['ema50']:,.2f} / {result['ema200']:,.2f}",
        f"MACD histogram: {result['macd_hist']:.4f}",
        f"ATR(14): {atr:,.2f} | Volume vs 20-candle avg: {result['volume_ratio']:.2f}x",
        f"Votes (Technical / Quant / Hybrid): {votes[0]:+d} / {votes[1]:+d} / {votes[2]:+d}",
        f"Last candle: {result['candle']} | Candle close: {candle_time}",
    ]
    if stop is not None:
        lines += [
            f"Reference entry: {price:,.2f} USDT",
            f"Indicative SL (1.5 ATR): {stop:,.2f} USDT",
            f"Target 1 (1R): {target1:,.2f} USDT",
            f"Target 2 (2R): {target2:,.2f} USDT",
        ]
    else:
        lines.append("No entry setup: ensemble votes did not fully agree.")
    lines += [
        "MODE: SIGNAL ONLY — NO ORDERS PLACED",
        "Levels are estimates from the completed candle, not exchange orders.",
        "Check live price, spread, fees and funding before any decision.",
    ]
    message = "\n".join(lines)
    print(message)
    send_telegram(message, signal)
    log.info("Signal sent successfully")


if __name__ == "__main__":
    main()
