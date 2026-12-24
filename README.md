# ER INDIAN TRADING BOT — BTCUSDT Signal Only

This repository runs a **signal-only** BTCUSDT bot using Binance Spot public market data. It does not place trades and does not need Binance API keys.

## What it does
- Reads Binance BTCUSDT Spot 15-minute candles.
- Excludes the currently forming candle and calculates RSI(14), EMA(20), EMA(50), and ATR(14).
- Produces `BUY`, `SELL`, or `WAIT` using the trend, RSI range, and completed-candle confirmation rules in `strategy.py`.
- Sends a Telegram image card and signal report.
- Calculates indicative ATR-based stop-loss and targets for BUY/SELL signals only. These are reference levels, not exchange orders.

## GitHub Actions setup
The workflow is `.github/workflows/python-app.yml`. It runs on a 15-minute schedule and can also be started manually from the Actions tab.

Add these repository Actions secrets:
- `TELEGRAM_BOT_TOKEN`
- `TELEGRAM_CHAT_ID`

The workflow installs `requirements.txt` and runs `python -u bot.py` with Python 3.11. No Binance credentials are required because the bot uses public market data.

## Run locally
```bash
python -m pip install -r requirements.txt
TELEGRAM_BOT_TOKEN=your_token TELEGRAM_CHAT_ID=your_chat_id python bot.py
```

Set `BOT_SYMBOL=BTCUSDT` if you want to make the default symbol explicit. The current implementation intentionally supports BTCUSDT Spot and 15-minute candles only.

## Important
- `BUY`, `SELL`, and `WAIT` are technical indicator outputs, not guaranteed predictions.
- The bot is signal-only: **no automatic orders are placed**.
- Confirm the live price and risk before making any trade. ATR-based levels can become stale if the entry price changes.
