# ER INDIAN — BTCUSDT Binance USDⓈ-M Futures Signal Bot

## Current configuration
- Market: Binance USDⓈ-M Futures public market data (BTCUSDT).
- Timeframe: 15-minute candles; the currently forming candle is excluded.
- Schedule: GitHub Actions cron every 15 minutes (UTC: :00, :15, :30, :45). GitHub may start scheduled jobs a little late.
- Output: LONG / SHORT / WAIT to Telegram.
- Execution: signal-only. No API trading keys and no orders are submitted.

## Signal engine
Three explainable rule-based votes are used (not machine-learning models):
1. Technical: EMA 20/50/200 trend, RSI and MACD histogram.
2. Quantitative: short and medium price momentum plus RSI regime.
3. Hybrid: both votes agree, completed candle breaks prior high/low, candle body confirmation and volume filter.

LONG or SHORT is emitted only when all three votes agree; otherwise WAIT. This is designed to filter weak setups, not to maximize signal count or guarantee profit.

## Telegram setup
Add repository Actions secrets:
- TELEGRAM_BOT_TOKEN
- TELEGRAM_CHAT_ID

The workflow is `.github/workflows/python-app.yml`. Use Actions → ER Indian BTC Futures Signal Bot → Run workflow for a manual test. Check the run log if the Telegram message does not arrive.

## Risk levels
For LONG/SHORT, reference SL is 1.5 ATR and targets are 1R and 2R. They are calculated from the last completed candle close, not an actual fill. Recalculate against the actual entry; fees, slippage, spread, leverage and funding are not included.

## Safety and limitations
- This repository sends signals only; it never opens, closes or manages a Futures position.
- Never put Binance API keys in GitHub. Public market data needs no exchange key.
- A cron schedule is not a guaranteed exact-second timer. GitHub Actions can delay scheduled starts.
- No strategy guarantees profitable trades. Backtest and paper-trade before relying on signals.
