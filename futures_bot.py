"""ER INDIAN FUTURES SIGNAL BOT — Binance USDⓈ-M public data only."""
import logging
import os
from datetime import datetime, timezone
import requests
from futures_market_data import get_futures_candles, get_futures_mark_and_funding
from market_data import calculate_rsi, calculate_ema, calculate_atr
from futures_strategy import signal_for_futures

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("er-indian-futures-bot")

def notify_telegram(message):
    token, chat_id = os.getenv("TELEGRAM_BOT_TOKEN"), os.getenv("TELEGRAM_CHAT_ID")
    if not token or not chat_id:
        log.warning("Telegram secrets missing; signal is available in Actions logs.")
        return
    response = requests.post(
        f"https://api.telegram.org/bot{token}/sendMessage",
        json={"chat_id": chat_id, "text": message}, timeout=20
    )
    response.raise_for_status()
    if not response.json().get("ok"):
        raise RuntimeError("Telegram rejected notification")

def main():
    symbol = os.getenv("FUTURES_SYMBOL", "BTCUSDT").upper()
    interval = os.getenv("FUTURES_INTERVAL", "15m")
    try:
        candles = get_futures_candles(symbol, interval, 250)
    except (requests.RequestException, ValueError, KeyError, TypeError, IndexError) as exc:
        status = getattr(getattr(exc, "response", None), "status_code", None)
        if status == 451:
            reason = "Binance Futures data access denied (HTTP 451). Check Binance availability and permissions for this environment."
        elif isinstance(exc, ValueError) and str(exc).startswith("Binance Futures HTTP 451:"):
            reason = str(exc)[:550]
        elif status == 429:
            reason = "Binance Futures rate limit (HTTP 429). Try again later."
        else:
            reason = f"Binance Futures candle data unavailable or invalid ({type(exc).__name__}, HTTP {status or 'unknown'}). Check GitHub Actions logs."
        log.error("Futures candle fetch failed: %s", exc)
        message = ("🤖 ER INDIAN FUTURES SIGNAL BOT\n"
                   f"Signal: NO TRADE — DATA UNAVAILABLE\nPair: {symbol}\n"
                   f"Reason: {reason}\nNo signal or order was generated.")
        print(message, flush=True)
        notify_telegram(message)
        raise SystemExit(1)
    closes = [c["close"] for c in candles]
    rsi = calculate_rsi(closes)
    ema20, ema50, ema200 = (calculate_ema(closes, p) for p in (20, 50, 200))
    ema20_prev, ema50_prev = calculate_ema(closes[:-1], 20), calculate_ema(closes[:-1], 50)
    atr = calculate_atr(candles, 14)
    last, prev = candles[-1], candles[-2]
    price = last["close"]
    signal = signal_for_futures(rsi, price, ema20, ema50, ema200,
                                 ema20_prev, ema50_prev, last, prev)
    entry = sl = t1 = t2 = None
    if signal == "LONG":
        entry, sl = price, price - 1.5 * atr
        t1, t2 = entry + (entry - sl), entry + 2 * (entry - sl)
    elif signal == "SHORT":
        entry, sl = price, price + 1.5 * atr
        t1, t2 = entry - (sl - entry), entry - 2 * (sl - entry)
    try:
        mark, funding = get_futures_mark_and_funding(symbol)
    except (requests.RequestException, ValueError, KeyError, TypeError) as exc:
        log.warning("Mark/funding unavailable: %s", exc)
        mark, funding = None, None
    candle_time = datetime.fromtimestamp(last["time"], timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    candle_type = "BULLISH" if last["close"] > last["open"] else "BEARISH" if last["close"] < last["open"] else "DOJI"
    lines = [
        "🤖 ER INDIAN FUTURES SIGNAL BOT",
        f"Signal: {signal}",
        f"Pair: {symbol} (Binance USDⓈ-M Futures public market data)",
        f"Timeframe: {interval} — completed candle",
        f"Reference close: {price:,.2f} USDT",
        f"Mark Price: {mark:,.2f} USDT" if mark is not None else "Mark Price: unavailable",
        f"RSI(14): {rsi:.2f}", f"EMA 20: {ema20:,.2f} USDT",
        f"EMA 50: {ema50:,.2f} USDT", f"EMA 200: {ema200:,.2f} USDT",
        f"ATR(14): {atr:,.2f} USDT",
        f"Funding Rate: {funding:.6%}" if funding is not None else "Funding Rate: unavailable",
        f"Last candle: {candle_type}", f"Candle time: {candle_time}",
    ]
    if entry is not None:
        lines += [f"Entry (last completed candle close): {entry:,.2f} USDT",
                  f"Stop Loss: {sl:,.2f} USDT", f"Target 1 (1R): {t1:,.2f} USDT",
                  f"Target 2 (2R): {t2:,.2f} USDT"]
    lines += ["Signal only — no Futures order was placed.",
              "LONG/SHORT require trend, RSI range and candle breakout confirmation; otherwise WAIT.",
              "Educational indicator only, not a profit guarantee. Check live mark price before any decision.",
              "SL and targets are indicative ATR-based levels; recalculate if entry price differs."]
    message = "\n".join(lines)
    print("=" * 58 + "\n" + message + "\n" + "=" * 58)
    notify_telegram(message)

if __name__ == "__main__":
    main()
