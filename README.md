# ER Indian Trading Bot — Binance Spot Testnet

Starter RSI bot for BTC/USDT. **Locked to Binance Spot Testnet; it will not connect to live trading.**

## Safety
- DRY_RUN=true by default: decisions are logged, no orders are sent.
- Testnet only. Never put API keys in GitHub.
- API key should have Spot trading only, no withdrawal permission.

## Setup
1. Create Spot Test Network API keys at https://testnet.binance.vision/
2. Install Python 3.10+ and run: `pip install -r requirements.txt`
3. Set environment variables `BINANCE_API_KEY` and `BINANCE_API_SECRET` locally.
4. Run: `python main.py`

Keep DRY_RUN=true for initial checks. Only after validating on testnet, set DRY_RUN=false locally to allow testnet orders.

RSI below 30 buys if no BTC is held; RSI above 70 sells held BTC; otherwise waits. Checks once per minute. This is educational software, not a profit guarantee. It has no guaranteed stop-loss/take-profit. Do not use live funds.
