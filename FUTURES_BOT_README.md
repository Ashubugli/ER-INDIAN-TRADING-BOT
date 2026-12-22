# ER INDIAN FUTURES SIGNAL BOT

Separate signal-only workflow for Binance USDⓈ-M Futures. Existing Spot files/workflows are not changed.

- Fetches public BTCUSDT USDⓈ-M Futures 15-minute candles.
- Uses completed candles only (the forming candle is excluded).
- Calculates RSI(14), EMA(20/50/200), ATR(14), mark price and funding rate.
- Produces LONG, SHORT or WAIT with completed-candle breakout confirmation.
- Prints indicative ATR-based Entry/SL/Target 1/Target 2 for LONG/SHORT.
- Sends Telegram signal when TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID Actions secrets exist.
- No Binance API key is used and no exchange orders are placed.

## Run
Open Actions → ER Indian Futures Signal Bot → Run workflow.
Scheduled every 15 minutes (GitHub Actions can delay scheduled runs).

## Optional Telegram
Repository Settings → Secrets and variables → Actions:
- TELEGRAM_BOT_TOKEN
- TELEGRAM_CHAT_ID

Without these, signal is still printed in the Actions log.

Educational indicator only; not a profit guarantee. Futures leverage can cause rapid losses.
