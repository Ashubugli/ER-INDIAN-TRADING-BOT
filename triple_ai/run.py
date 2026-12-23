"""Binance Spot-only Triple-AI signal runner. Never places orders."""
import json, logging, os, time
from datetime import datetime, timezone
from market import completed_candles
from engine import analyze
from notifier import send_signal

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
POLL_SECONDS = max(60, int(os.getenv("POLL_SECONDS", "60")))

if __name__ == "__main__":
    logging.info("ER INDIAN Triple AI started | Binance Spot only | signal-only")
    last_notified_candle = None
    while True:
        try:
            candles = completed_candles()
            result = analyze(candles)
            result["checked_at"] = datetime.now(timezone.utc).isoformat()
            logging.info("TRIPLE_AI_SPOT_SIGNAL %s", json.dumps(result, sort_keys=True))
            if result["candle_time"] != last_notified_candle:
                if send_signal(result):
                    last_notified_candle = result["candle_time"]
        except Exception:
            logging.exception("Spot signal cycle failed; will retry next cycle")
        time.sleep(POLL_SECONDS)
