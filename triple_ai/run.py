"""Binance USD-M Futures signal service with selectable timeframes."""
import json
import logging
import os
import threading
import time
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

from market import completed_candles, ALLOWED_INTERVALS
from engine import analyze
from notifier import send_signal

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
POLL_SECONDS = max(60, int(os.getenv("POLL_SECONDS", "60")))
TIMEFRAMES = ("5m", "15m", "1h", "4h")
LATEST = {}
HISTORY = []
LAST_ERROR = {}
LAST_CHECKED = {}
LOCK = threading.Lock()

HTML = """<!doctype html>
<html lang="hi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="theme-color" content="#080d18"><title>ER INDIAN Futures Signals</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#080d18;color:#edf3ff;font-family:system-ui,sans-serif}
main{max-width:920px;margin:auto;padding:22px 16px 40px}.top{display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap}
.brand{font-size:14px;letter-spacing:2px;color:#9db4d8}.live{font-size:12px;color:#75e0a1;border:1px solid #285b48;padding:7px 11px;border-radius:30px}
h1{font-size:clamp(24px,5vw,38px);margin:18px 0 5px}.muted{color:#9aa9c2;font-size:13px}
.card{margin-top:20px;padding:22px;border:1px solid #26344b;border-radius:20px;background:#101a2b}
.signal{font-size:clamp(42px,10vw,68px);font-weight:850;margin:10px 0}.wait{color:#ff4d4f}.long{color:#ff4d4f}.short{color:#ff4d4f}
.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;margin-top:14px}
.metric{padding:15px;background:#111b2c;border:1px solid #223149;border-radius:14px}.metric b{display:block;font-size:18px;margin-top:7px;overflow-wrap:anywhere}
select,.run{padding:11px 14px;border-radius:10px;background:#111b2c;color:#edf3ff;border:1px solid #34445f;font-weight:700}
.run{background:#245c92;text-decoration:none;display:inline-block}
.notice{margin-top:16px;padding:14px;border-radius:12px;background:#172337;color:#bdcbe0;font-size:13px;line-height:1.6}
@media(min-width:650px){.grid{grid-template-columns:repeat(4,minmax(0,1fr))}.card{padding:28px}}
</style></head><body><main>
<div class="top"><div class="brand">ER INDIAN · BINANCE FUTURES</div><div id="live" class="live">● CONNECTING</div></div>
<h1>BTCUSDT Perpetual Signal Board</h1><div class="muted">Technical Trend + Breakout · Completed candles only</div>
<div style="display:flex;gap:10px;flex-wrap:wrap;margin-top:16px;align-items:center">
<label class="muted" for="tf">Timeframe</label>
<select id="tf"><option>5m</option><option selected>15m</option><option>1h</option><option>4h</option></select>
<a class="run" href="https://github.com/Ashubugli/ER-INDIAN-TRADING-BOT/actions/workflows/main.yml" target="_blank" rel="noopener">▶ RUN WORKFLOW</a>
</div>
<section class="card"><div class="muted">LATEST SIGNAL</div><div id="signal" class="signal wait">लोड हो रहा है…</div>
<div class="muted">Reference price</div><div id="price" style="font-size:25px;font-weight:700">—</div><div id="updated" class="muted">डेटा प्राप्त हो रहा है</div>
<div class="grid">
<div class="metric"><span class="muted">STOP LOSS</span><b id="sl">—</b></div>
<div class="metric"><span class="muted">TARGET 1</span><b id="t1">—</b></div>
<div class="metric"><span class="muted">TARGET 2</span><b id="t2">—</b></div>
<div class="metric"><span class="muted">RSI (14)</span><b id="rsi">—</b></div>
<div class="metric"><span class="muted">EMA 20</span><b id="ema20">—</b></div>
<div class="metric"><span class="muted">EMA 50</span><b id="ema50">—</b></div>
</div><div class="notice">Telegram पर चुने गए सभी टाइमफ्रेम के LONG / SHORT / WAIT सिग्नल भेजे जाते हैं। कोई ऑटो ऑर्डर नहीं। Futures में लीवरेज और लिक्विडेशन का जोखिम है; लाभ की गारंटी नहीं।</div></section>
<section class="card"><div class="muted">RECENT SIGNAL HISTORY</div><div id="history" class="muted" style="margin-top:12px">अभी कोई इतिहास उपलब्ध नहीं</div></section>
<div class="muted" style="margin-top:16px">Dashboard refresh: 10 seconds · Signal updates on completed candle</div>
</main><script>
const el=id=>document.getElementById(id), money=v=>v==null?'—':Number(v).toLocaleString('en-US',{maximumFractionDigits:2})+' USDT';
async function load(){const tf=el('tf').value;try{
const [a,b,c]=await Promise.all([fetch('/api/signal?interval='+tf,{cache:'no-store'}),fetch('/api/status?interval='+tf,{cache:'no-store'}),fetch('/api/history?interval='+tf,{cache:'no-store'})]);
if(!a.ok||!b.ok||!c.ok)throw Error('API error');const d=await a.json(),s=await b.json(),h=await c.json();
el('live').textContent=s.stale?'● DATA STALE':'● LIVE · BINANCE FUTURES';
if(!d.signal){el('signal').textContent='डेटा का इंतजार';el('updated').textContent='पहला विश्लेषण अभी उपलब्ध नहीं';return}
el('signal').textContent=d.signal;el('signal').className='signal '+d.signal.toLowerCase();
el('price').textContent=money(d.reference_close);el('sl').textContent=money(d.stop_loss);el('t1').textContent=money(d.target_1);el('t2').textContent=money(d.target_2);
el('rsi').textContent=Number(d.rsi).toFixed(2);el('ema20').textContent=money(d.ema20);el('ema50').textContent=money(d.ema50);
el('updated').textContent='Timeframe: '+tf+' · UTC: '+(d.checked_at||'—');
const box=el('history');box.textContent='';if(!h.length)box.textContent='अभी कोई इतिहास उपलब्ध नहीं';h.slice(0,10).forEach(x=>{const row=document.createElement('div');row.style.cssText='padding:8px 0;border-bottom:1px solid #223149';row.textContent=x.signal+' · '+new Date(x.candle_time*1000).toLocaleString()+' · '+money(x.reference_close);box.append(row)});
}catch(e){el('live').textContent='● SERVER CHECK FAILED';el('updated').textContent='डेटा उपलब्ध नहीं'}}
el('tf').addEventListener('change',load);load();setInterval(load,10000);
</script></body></html>"""

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed = urlparse(self.path)
        interval = parse_qs(parsed.query).get("interval", ["15m"])[0]
        if interval not in TIMEFRAMES:
            interval = "15m"
        if parsed.path == "/health":
            body, content_type = b"ok", "text/plain"
        elif parsed.path == "/":
            body, content_type = HTML.encode(), "text/html; charset=utf-8"
        elif parsed.path == "/api/signal":
            with LOCK:
                body = json.dumps(LATEST.get(interval, {"signal": None, "timeframe": interval})).encode()
            content_type = "application/json"
        elif parsed.path == "/api/history":
            with LOCK:
                rows = [x for x in HISTORY if x.get("timeframe") == interval][-50:][::-1]
                body = json.dumps(rows).encode()
            content_type = "application/json"
        elif parsed.path == "/api/status":
            with LOCK:
                checked = LAST_CHECKED.get(interval)
                age = max(0, int(time.time()-checked)) if checked else None
                body = json.dumps({"ok": True, "market": "Binance USDⓈ-M Futures",
                    "pair": "BTCUSDT", "timeframe": interval, "stale": age is None or age > 1500,
                    "age_seconds": age, "last_error": LAST_ERROR.get(interval)}).encode()
            content_type = "application/json"
        else:
            body, content_type = b"Not found", "text/plain"
            self.send_response(404)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):
        logging.info("Dashboard HTTP " + fmt, *args)

if __name__ == "__main__":
    port = int(os.getenv("PORT", "8080"))
    server = ThreadingHTTPServer(("0.0.0.0", port), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    logging.info("ER INDIAN Futures signal service started; timeframes=%s", TIMEFRAMES)
    notified = {}
    while True:
        for interval in TIMEFRAMES:
            try:
                result = analyze(completed_candles(interval=interval))
                result["timeframe"] = interval
                result["checked_at"] = datetime.now(timezone.utc).isoformat()
                with LOCK:
                    LATEST[interval] = result
                    LAST_CHECKED[interval] = time.time()
                    LAST_ERROR[interval] = None
                    if not any(x.get("timeframe")==interval and x.get("candle_time")==result.get("candle_time") for x in HISTORY):
                        HISTORY.append(result.copy())
                        del HISTORY[:-400]
                logging.info("BINANCE_FUTURES_SIGNAL %s", json.dumps(result, sort_keys=True))
                if notified.get(interval) != result["candle_time"]:
                    if send_signal(result):
                        notified[interval] = result["candle_time"]
            except Exception as exc:
                with LOCK:
                    LAST_ERROR[interval] = type(exc).__name__
                logging.exception("Signal cycle failed for %s", interval)
        time.sleep(POLL_SECONDS)
