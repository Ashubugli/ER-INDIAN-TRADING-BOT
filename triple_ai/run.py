"""Binance Futures-only Triple-AI runner plus read-only live dashboard."""
import json, logging, os, threading, time
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer\nfrom urllib.parse import urlparse, parse_qs
from market import completed_candles
from engine import analyze
from notifier import send_signal

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
POLL_SECONDS = max(60, int(os.getenv("POLL_SECONDS", "60")))
LATEST_SIGNAL = None
LATEST_HISTORY = []
LAST_ERROR = None
LAST_CHECKED_AT = None
SIGNAL_LOCK = threading.Lock()

DASHBOARD = r"""<!doctype html>
<html lang="hi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="theme-color" content="#080d18"><title>ER INDIAN | Triple AI Futures Signals</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#080d18;color:#edf3ff;font-family:system-ui,-apple-system,Segoe UI,sans-serif}
main{max-width:920px;margin:auto;padding:22px 16px 40px}.top{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap}
.brand{font-size:14px;letter-spacing:2px;color:#9db4d8}.live{font-size:12px;color:#75e0a1;border:1px solid #285b48;padding:7px 11px;border-radius:30px}.live.stale{color:#f4c66b;border-color:#705a2b}.live.down{color:#ff7f87;border-color:#713b45}
h1{font-size:clamp(24px,5vw,38px);margin:18px 0 5px}.sub{color:#9aa9c2;font-size:14px}
.card{margin-top:22px;padding:22px;border:1px solid #26344b;border-radius:20px;background:linear-gradient(145deg,#111d31,#0d1524)}
.label{font-size:12px;color:#9aa9c2;letter-spacing:1.5px}.signal{font-size:clamp(42px,10vw,68px);font-weight:850;line-height:1.2;margin:10px 0}
.wait{color:#f4c66b}.long{color:#5ee0a0}.short{color:#ff7f87}.price{font-size:25px;font-weight:700}.muted{color:#9aa9c2;font-size:13px}
.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;margin-top:14px}
.metric{padding:15px;background:#111b2c;border:1px solid #223149;border-radius:14px}.metric b{display:block;font-size:18px;margin-top:7px;overflow-wrap:anywhere}
.notice{margin-top:16px;padding:14px;border-radius:12px;background:#172337;color:#bdcbe0;font-size:13px;line-height:1.6}
footer{margin-top:18px;color:#71829d;font-size:12px;line-height:1.7}
@media(min-width:650px){.grid{grid-template-columns:repeat(4,minmax(0,1fr))}.card{padding:28px}}
</style></head><body><main>
<div class="top"><div class="brand">ER INDIAN · TRIPLE AI</div><div id="live" class="live">● CONNECTING</div></div>
<h1>Binance Futures Signal Board</h1><div class="sub">BTCUSDT Perpetual · Technical Trend + Breakout</div>\n<div style="display:flex;gap:10px;flex-wrap:wrap;margin-top:16px;align-items:center"><label for="tf" class="muted">Timeframe</label><select id="tf" style="padding:11px 14px;border-radius:10px;background:#111b2c;color:#edf3ff;border:1px solid #34445f"><option>5m</option><option selected>15m</option><option>1h</option><option>4h</option></select><a href="https://github.com/Ashubugli/ER-INDIAN-TRADING-BOT/actions/workflows/bot.yml" target="_blank" style="padding:11px 14px;border-radius:10px;background:#245c92;color:white;text-decoration:none;font-weight:700">▶ RUN WORKFLOW</a></div>
<section class="card"><div class="label">LATEST SIGNAL</div><div id="signal" class="signal wait">लोड हो रहा है…</div>
<div class="muted">Reference price</div><div id="price" class="price">—</div><div id="updated" class="muted" style="margin-top:8px">डेटा प्राप्त हो रहा है</div>
<div class="grid">
<div class="metric"><span class="label">STOP LOSS</span><b id="sl">—</b></div>
<div class="metric"><span class="label">TARGET 1</span><b id="t1">—</b></div>
<div class="metric"><span class="label">TARGET 2</span><b id="t2">—</b></div>
<div class="metric"><span class="label">ENSEMBLE SCORE</span><b id="score">—</b></div>
<div class="metric"><span class="label">RSI (14)</span><b id="rsi">—</b></div>
<div class="metric"><span class="label">EMA 20</span><b id="ema20">—</b></div>
<div class="metric"><span class="label">EMA 50</span><b id="ema50">—</b></div>
<div class="metric"><span class="label">ENGINE</span><b id="votes">—</b></div>
</div><div class="notice">सिर्फ Binance Futures रिसर्च सिग्नल। कोई ऑटो ऑर्डर नहीं। LONG का मतलब संभावित खरीद दिशा और SHORT का मतलब संभावित गिरावट दिशा है। WAIT का मतलब अभी ट्रेड नहीं। मुनाफे की गारंटी नहीं।</div></section>
<section class="card"><div class="label">RECENT SIGNAL HISTORY</div><div id="history" class="muted" style="margin-top:12px">अभी कोई इतिहास उपलब्ध नहीं</div></section>
<footer>यह पेज हर 10 सेकंड में नवीनतम उपलब्ध विश्लेषण चेक करता है। विश्लेषण 15-मिनट की पूरी हुई कैंडल पर अपडेट होता है।<br>Last refresh: <span id="refresh">—</span></footer>
</main><script>
const el=id=>document.getElementById(id);
const money=v=>v==null?'—':Number(v).toLocaleString('en-US',{maximumFractionDigits:2})+' USDT';
const num=v=>v==null?'—':Number(v).toFixed(2);
async function load(){try{const [r,sr,hr]=await Promise.all([fetch('/api/signal?interval='+encodeURIComponent(el('tf').value),{cache:'no-store'}),fetch('/api/status?interval='+encodeURIComponent(el('tf').value),{cache:'no-store'}),fetch('/api/history?interval='+encodeURIComponent(el('tf').value),{cache:'no-store'})]);if(!r.ok||!sr.ok)throw Error('HTTP '+r.status+'/'+sr.status);const d=await r.json(),st=await sr.json(),hist=await hr.json();const live=el('live');if(live){live.className='live '+(st.stale?'stale':'');live.textContent=st.stale?'● DATA STALE':'● LIVE · BINANCE FUTURES';}
if(!d.signal){el('signal').textContent='डेटा का इंतजार';el('updated').textContent='पहला Binance विश्लेषण आते ही सिग्नल दिखेगा';return}
el('signal').textContent=d.signal;el('signal').className='signal '+d.signal.toLowerCase();
el('price').textContent=money(d.reference_close);el('sl').textContent=money(d.stop_loss);el('t1').textContent=money(d.target_1);el('t2').textContent=money(d.target_2);
el('score').textContent=d.ensemble_score;el('rsi').textContent=num(d.rsi);el('ema20').textContent=money(d.ema20);el('ema50').textContent=money(d.ema50);
el('votes').textContent=[d.technical_vote].join(' / ');
el('updated').textContent='Timeframe: '+d.timeframe+' · Signal time (UTC): '+(d.checked_at||'—');el('refresh').textContent=new Date().toLocaleTimeString();const box=el('history');if(box){box.textContent='';if(!hist.length){box.textContent='अभी कोई इतिहास उपलब्ध नहीं';}else{hist.slice(0,10).forEach(x=>{const row=document.createElement('div');row.style.cssText='display:flex;justify-content:space-between;gap:12px;padding:9px 0;border-bottom:1px solid #223149';const left=document.createElement('span');left.textContent=(x.signal||'—')+' · '+new Date((x.candle_time||0)*1000).toLocaleString();const right=document.createElement('b');right.textContent=money(x.reference_close);row.append(left,right);box.append(row);});}}
}catch(e){el('signal').textContent='कनेक्शन की प्रतीक्षा';el('updated').textContent='Dashboard server से डेटा नहीं मिला';const live=el('live');if(live){live.className='live down';live.textContent='● SERVER CHECK FAILED';}}
el('tf').addEventListener('change',load);load();setInterval(load,10000);
</script></body></html>"""

class DashboardHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/health":
            body = b"ok"
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
        elif self.path == "/api/signal":
            with SIGNAL_LOCK:
                body = json.dumps(LATEST_SIGNAL or {"signal": None}, separators=(",", ":")).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
        elif self.path == "/api/history":
            with SIGNAL_LOCK:
                body = json.dumps(LATEST_HISTORY[-50:][::-1], separators=(",", ":")).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
        elif self.path == "/api/status":
            with SIGNAL_LOCK:
                checked = LAST_CHECKED_AT
                age = max(0, int(time.time() - checked)) if checked else None
                payload = {"ok": True, "market": "Binance USDⓈ-M Futures", "pair": "BTCUSDT",
                           "stale": age is None or age > 1500, "last_checked_epoch": checked,
                           "age_seconds": age, "last_error": LAST_ERROR}
                body = json.dumps(payload, separators=(",", ":")).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
        elif parsed.path == "/":
            body = DASHBOARD.encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
        else:
            body = b"Not found"
            self.send_response(404)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):
        logging.info("Dashboard HTTP " + fmt, *args)

def start_dashboard():
    port = int(os.getenv("PORT", "8080"))
    server = ThreadingHTTPServer(("0.0.0.0", port), DashboardHandler)
    threading.Thread(target=server.serve_forever, daemon=True, name="dashboard-http").start()
    logging.info("Live signal dashboard listening on port %s", port)

if __name__ == "__main__":
    start_dashboard()
    logging.info("ER INDIAN started | Binance USD-M Futures | LONG/SHORT/WAIT | signal-only")
    last_notified_candle = None
    while True:
        try:
            candles = completed_candles()
            result = analyze(candles)
            result["checked_at"] = datetime.now(timezone.utc).isoformat()
            with SIGNAL_LOCK:
                LATEST_SIGNAL = result
                LAST_CHECKED_AT = time.time()
                LAST_ERROR = None
                if not LATEST_HISTORY or LATEST_HISTORY[-1].get("candle_time") != result.get("candle_time"):
                    LATEST_HISTORY.append(result.copy())
                    del LATEST_HISTORY[:-100]
            logging.info("BINANCE_FUTURES_SIGNAL %s", json.dumps(result, sort_keys=True))
            if result["candle_time"] != last_notified_candle:
                if send_signal(result):
                    last_notified_candle = result["candle_time"]
        except Exception as exc:
            with SIGNAL_LOCK:
                LAST_ERROR = type(exc).__name__
            logging.exception("Futures signal cycle failed; will retry next cycle")
        time.sleep(POLL_SECONDS)
