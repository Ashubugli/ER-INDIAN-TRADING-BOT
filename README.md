# ER INDIAN — BTCUSDT Binance USDⓈ-M Futures Signal Bot

## Current configuration
- Market: Binance USDⓈ-M Futures public market data (BTCUSDT).
- Entry timeframe: 15-minute candles; trend confirmation: 1-hour candles.
- Both timeframes use completed candles only; the currently forming candle is excluded.
- Schedule: GitHub Actions cron every 15 minutes (UTC: :00, :15, :30, :45). GitHub may start scheduled jobs a little late.
- Output: LONG / SHORT / WAIT to Telegram.
- Execution: signal-only. No API trading keys and no orders are submitted.

## Signal engine
Three explainable rule-based votes are used (not machine-learning models):
1. Technical: 15m EMA trend and slope, RSI and MACD, with aligned 1h EMA20/50/200 trend.
2. Quantitative: short and medium price momentum plus RSI regime.
3. Hybrid: all directional checks agree, the completed 15m candle breaks the previous candle high/low, has a meaningful body, and volume is at least 1.10x its recent average.

Additional anti-chop filter blocks signals when 15m EMA20/50 separation or ATR is too small. LONG or SHORT is emitted only when all three votes agree and the anti-chop filter passes; otherwise WAIT. This deliberately prioritizes confirmation over signal frequency and does not guarantee profitable trades.

## Telegram setup
Add repository Actions secrets:
- TELEGRAM_BOT_TOKEN
- TELEGRAM_CHAT_ID

The workflow is `.github/workflows/python-app.yml`. Use Actions → ER Indian BTC Futures Signal Bot → Run workflow for a manual test. Check the run log if the Telegram message does not arrive.

## Risk levels
For LONG/SHORT, reference SL is 1.5 ATR and targets are 1R and 2R. They are calculated from the last completed 15m candle close, not an actual fill. Recalculate against the actual entry; fees, slippage, spread, leverage and funding are not included.

## Safety and limitations
- This repository sends signals only; it never opens, closes or manages a Futures position.
- Never put Binance API keys in GitHub. Public market data needs no exchange key.
- A cron schedule is not a guaranteed exact-second timer. GitHub Actions can delay scheduled starts.
- No strategy guarantees profitable trades. Backtest and paper-trade before relying on signals.
