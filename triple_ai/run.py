"""Dual-market Triple-AI signal runner. No orders are ever submitted."""
import json, logging, os, time
from datetime import datetime, timezone
from market import completed_candles
from engine import analyze
from notifier import send_combined_signal

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
POLL_SECONDS = max(60, int(os.getenv("POLL_SECONDS", "60")))

def once(market):
    candles = completed_candles(market=market)
    result = analyze(candles, market=market)
    result["checked_at"] = datetime.now(timezone.utc).isoformat()
    logging.info("TRIPLE_AI_SIGNAL %s", json.dumps(result, sort_keys=True))
    return result

if __name__ == "__main__":
    logging.info("ER INDIAN Triple AI started | Spot + USDⓈ-M Futures | signal-only")
    last_notified_candle = None
    while True:
        cycle = {}
        for market in ("spot", "futures"):
            try:
                cycle[market] = once(market)
            except Exception:
                logging.exception("%s signal cycle failed; will retry next cycle", market)
        if set(cycle) == {"spot", "futures"}:
            candle_key = (cycle["spot"]["candle_time"], cycle["futures"]["candle_time"])
            if candle_key != last_notified_candle:
                try:
                    if send_combined_signal(cycle):
                        last_notified_candle = candle_key
                except Exception:
                    logging.exception("Telegram notification failed; will retry next cycle")
        time.sleep(POLL_SECONDS)
