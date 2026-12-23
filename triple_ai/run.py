"""Signal-only runner. Does not submit orders."""
import json,logging,os,time
from datetime import datetime,timezone
from market import completed_candles
from engine import analyze
logging.basicConfig(level=logging.INFO,format="%(asctime)s %(levelname)s %(message)s")
def once():
    x=analyze(completed_candles());x["checked_at"]=datetime.now(timezone.utc).isoformat()
    logging.info("TRIPLE_AI_SIGNAL %s",json.dumps(x,sort_keys=True));return x
if __name__=="__main__":
    while True:
        try:once()
        except Exception:logging.exception("Signal cycle failed; retrying")
        time.sleep(int(os.getenv("POLL_SECONDS","60")))
