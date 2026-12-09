import os

# Locked to Binance Spot Testnet.
TESTNET = True
SYMBOL = os.getenv("BOT_SYMBOL", "BTCUSDT")
RSI_BUY = float(os.getenv("RSI_BUY", "30"))
RSI_SELL = float(os.getenv("RSI_SELL", "70"))
MAX_QUOTE_PER_TRADE = float(os.getenv("MAX_QUOTE_PER_TRADE", "20"))
DRY_RUN = os.getenv("DRY_RUN", "true").strip().lower() == "true"
API_KEY = os.getenv("BINANCE_API_KEY", "")
API_SECRET = os.getenv("BINANCE_API_SECRET", "")
