# ER INDIAN — BTCUSDT Binance Spot 1H Signal Bot

## Current configuration
- Market: Binance Spot public market data (BTCUSDT only).
- Timeframe: 1-hour candles only; no Futures endpoints or 15-minute entry data.
- Only fully closed candles are analysed; the currently forming 1H candle is excluded.
- Schedule: GitHub Actions hourly at minute 0 UTC. GitHub may start scheduled jobs a little late.
- Output: BUY / SELL / WAIT to Telegram.
- Execution: signal-only. No Binance trading API keys and no orders are submitted.

## Signal engine
Three explainable rule-based votes are used (not machine-learning models):
1. Technical: 1H EMA20/50/200 trend and slope, RSI and MACD.
2. Quantitative: short and medium 1H price momentum plus RSI regime.
3. Hybrid: directional checks agree, the completed 1H candle breaks the previous candle high/low, has a meaningful body, and volume is at least 1.10x its recent average.

An anti-chop filter blocks signals when 1H EMA20/50 separation or ATR is too small. BUY or SELL is emitted only when all three votes agree and the anti-chop filter passes; otherwise WAIT. This prioritizes confirmation over signal frequency and does not guarantee profitable trades.

## Data reliability
The bot tries multiple Binance public Spot market-data hosts if one host returns an error such as HTTP 451. If all hosts fail, the run reports a clear data-source error and does not send a stale or fabricated signal.

## Telegram setup
Repository Actions secrets required:
- TELEGRAM_BOT_TOKEN
- TELEGRAM_CHAT_ID

Use Actions → ER Indian BTC Spot 1H Signal Bot → Run workflow for a manual test. Check the run log if no Telegram message arrives.

## Risk levels
For BUY, reference SL is 1.5 ATR and targets are 1R and 2R, calculated from the last completed 1H candle close. Recalculate against an actual entry; fees, slippage and spread are not included.

## Safety and limitations
- SELL means exit/reduce an existing Spot BTC holding or avoid a fresh BUY; it does not mean opening a short.
- The bot sends signals only; it never opens, closes or manages a Spot position.
- Never put Binance API keys in GitHub. Public Spot market data needs no exchange key.
- A cron schedule is not a guaranteed exact-second timer.
- No strategy guarantees profitable trades. Backtest and paper-trade before relying on signals.
