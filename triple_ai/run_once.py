"""One-shot Binance USD-M Futures signal for GitHub Actions manual runs."""
import os
from datetime import datetime, timezone
from market import completed_candles, ALLOWED_INTERVALS
from engine import analyze
from notifier import send_signal

interval = os.getenv("SIGNAL_TIMEFRAME", "15m")
if interval not in ALLOWED_INTERVALS:
    raise SystemExit("Unsupported SIGNAL_TIMEFRAME")
result = analyze(completed_candles(interval=interval))
result["timeframe"] = interval
result["checked_at"] = datetime.now(timezone.utc).isoformat()
print(f"ER FUTURES {interval}: {result['signal']} @ {result['reference_close']}")
if not send_signal(result):
    raise SystemExit("Telegram delivery failed")
