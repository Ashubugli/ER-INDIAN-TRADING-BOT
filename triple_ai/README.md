# ER Indian Triple AI — Binance Spot only

Coordinated voting engines:
1. Technical: EMA trend, RSI and completed-candle confirmation.
2. Quantitative: short-horizon return z-score and volatility guard.
3. Hybrid: requires technical/quant agreement and an RSI risk filter.

Output is BUY / SELL / WAIT. This is a deterministic research ensemble, not a trained machine-learning model or profit guarantee. Initial scope: BTCUSDT, Binance Spot public market data, completed 15-minute candles.

Safety: signal-only. No exchange credentials, private account endpoints, order placement, futures, leverage, or CoinDCX. Existing root bot.py, main.py and GitHub Actions signal workflow are intentionally untouched.

Run: pip install -r requirements.txt ; cd triple_ai ; python run.py
