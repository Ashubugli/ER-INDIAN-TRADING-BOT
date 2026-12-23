"""Dual-market Triple-AI signal runner. No orders are ever submitted."""
import json, logging, os, time
from datetime import datetime, timezone
from market import completed_candles
from engine import analyze

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
POLL_SECONDS = max(60, int(os.getenv("POLL_SECONDS", "60")))

def once(market):
    result = analyze(completed_candles(market=market), market=market)
    result["checked_at"] = datetime.now(timezone.utc).isoformat()
    logging.info("TRIPLE_AI_SIGNAL %s", json.dumps(result, sort_keys=True))
    return result

if __name__ == "__main__":
    logging.info("ER INDIAN Triple AI started | Spot + USDⓈ-M Futures | signal-only")
    while True:
        for market in ("spot", "futures"):
            try:
                once(market)
            except Exception:
                logging.exception("%s signal cycle failed; will retry next cycle", market)
        time.sleep(POLL_SECONDS)
