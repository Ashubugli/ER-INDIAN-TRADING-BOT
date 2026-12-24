import logging
import os
from datetime import datetime, timezone

import requests

from signal_card import create_signal_card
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
log = logging.getLogger("er-indian-signal-bot")


def send_telegram_notification(message):
    """Send a red signal image card and the full report to Telegram."""
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")

    if not token or not chat_id:
        raise RuntimeError(
            "Missing TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID GitHub Actions secret"
        )

    signal = next(
        (word for word in ("BUY", "SELL", "WAIT") if f"SIGNAL: {word}" in message),
        "WAIT",
    )
    card = create_signal_card(signal)
    url = f"https://api.telegram.org/bot{token}/sendPhoto"
    response = requests.post(
        url,
        data={"chat_id": chat_id, "caption": message},
        files={"photo": ("er-signal.png", card, "image/png")},
        timeout=30,
    )
    response.raise_for_status()
    payload = response.json()
    if not payload.get("ok"):
        raise RuntimeError(
            f"Telegram API rejected the message: {payload.get('description', 'unknown error')}"
        )
    log.info("Telegram red signal card sent successfully.")


def main():
    symbol = os.getenv("BOT_SYMBOL", "BTCUSDT").upper()
    candles = get_market_data(symbol=symbol, granularity=900)
    closes = [candle["close"] for candle in candles]

    rsi = calculate_rsi(closes)
    ema20 = calculate_ema(closes, 20)
    ema50 = calculate_ema(closes, 50)
    ema20_previous = calculate_ema(closes[:-1], 20)
    atr = calculate_atr(candles, 14)

    last_candle = candles[-1]
    previous_candle = candles[-2]
    reference_price = last_candle["close"]
    signal = trading_signal(
        rsi,
        reference_price,
        ema20,
        ema50,
        ema20_previous,
        last_candle,
        previous_candle,
    )
    candle_time = datetime.fromtimestamp(
        last_candle["time"], timezone.utc
    ).strftime("%Y-%m-%d %H:%M UTC")

    entry = stop_loss = target1 = target2 = None
    if signal == "BUY":
        entry = reference_price
        stop_loss = entry - (1.5 * atr)
        risk = entry - stop_loss
        target1 = entry + risk
        target2 = entry + (2.0 * risk)
    elif signal == "SELL":
        entry = reference_price
        stop_loss = entry + (1.5 * atr)
        risk = stop_loss - entry
        target1 = entry - risk
        target2 = entry - (2.0 * risk)

    print("=" * 56)
    print("ER INDIAN TRADING BOT — SIGNAL ONLY")
    print("Data source: Binance BTCUSDT Spot public market data")
    print("Pair: BTCUSDT (Binance Spot)")
    print("Timeframe: 15 minutes — completed candles only")
    print(f"Reference candle close: {reference_price:.2f} USDT")
    print(f"RSI(14): {rsi:.2f}")
    print(f"EMA(20): {ema20:.2f} USDT")
    print(f"EMA(50): {ema50:.2f} USDT")
    print(f"ATR(14): {atr:.2f} USDT")
    print(
        "Last candle: "
        + ("BULLISH" if last_candle["close"] > last_candle["open"]
           else "BEARISH" if last_candle["close"] < last_candle["open"]
           else "DOJI")
    )
    print(f"SIGNAL: {signal}")
    if entry is not None:
        print(f"Reference entry (last completed candle close): {entry:.2f} USDT")
        print(f"Indicative stop loss: {stop_loss:.2f} USDT")
        print(f"Target 1 (1R): {target1:.2f} USDT")
        print(f"Target 2 (2R): {target2:.2f} USDT")
    print("No orders have been placed.")
    print("=" * 56)

    message_lines = [
        "🤖 ER INDIAN TRADING BOT",
        f"🔴 SIGNAL: {signal} 🔴",
        "Pair: BTCUSDT (Binance Spot public market data)",
        "Timeframe: 15 minutes — completed candle",
        f"Reference close: {reference_price:,.2f} USDT",
        f"RSI(14): {rsi:.2f}",
        f"EMA 20: {ema20:,.2f} USDT",
        f"EMA 50: {ema50:,.2f} USDT",
        f"ATR(14): {atr:,.2f} USDT",
        "Last candle: "
        + ("BULLISH" if last_candle["close"] > last_candle["open"]
           else "BEARISH" if last_candle["close"] < last_candle["open"]
           else "DOJI"),
        f"Candle time: {candle_time}",
    ]
    if entry is not None:
        message_lines.extend([
            f"Entry (last completed candle close): {entry:,.2f} USDT",
            f"Stop Loss: {stop_loss:,.2f} USDT",
            f"Target 1 (1R): {target1:,.2f} USDT",
            f"Target 2 (2R): {target2:,.2f} USDT",
        ])
    message_lines.extend([
        "Signal only — no trade was placed.",
        "BUY/SELL require trend, RSI range and candle confirmation; otherwise WAIT.",
        "Educational indicator only, not a profit guarantee. Check live price before any decision.",
        "SL and targets are indicative ATR-based levels; recalculate if entry price differs.",
    ])
    send_telegram_notification("\n".join(message_lines))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        log.exception("Signal run failed: %s", exc)
        raise
