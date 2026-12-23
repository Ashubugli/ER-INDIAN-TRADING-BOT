"""Triple-engine ensemble for Binance Spot and USDⓈ-M Futures.
Signal-only: no account access, leverage changes, or order placement.
"""
import math, os, subprocess
from statistics import mean, pstdev

def ema(values, period):
    if len(values) < period: raise ValueError("insufficient candles for EMA")
    a = 2.0 / (period + 1); v = mean(values[:period])
    for x in values[period:]: v = a * x + (1 - a) * v
    return v

def rsi(values, period=14):
    d = [b-a for a,b in zip(values, values[1:])]
    if len(d) < period: raise ValueError("insufficient candles for RSI")
    g = [max(x,0) for x in d]; l = [max(-x,0) for x in d]
    ag, al = mean(g[:period]), mean(l[:period])
    for x,y in zip(g[period:],l[period:]):
        ag, al = (ag*(period-1)+x)/period, (al*(period-1)+y)/period
    return 100.0 if al == 0 and ag > 0 else 50.0 if al == 0 else 100-100/(1+ag/al)

def technical_engine(c):
    p = [x["close"] for x in c]; last, prev = c[-1], c[-2]
    e20, e50, ep = ema(p,20), ema(p,50), ema(p[:-1],20)
    rv = rsi(p)
    up = e20>e50 and p[-1]>e20 and e20>ep and last["close"]>last["open"] and last["close"]>prev["close"] and 52<=rv<=68
    dn = e20<e50 and p[-1]<e20 and e20<ep and last["close"]<last["open"] and last["close"]<prev["close"] and 32<=rv<=48
    return (1 if up else -1 if dn else 0), {"rsi":rv,"ema20":e20,"ema50":e50}

def quantitative_engine(c):
    p = [x["close"] for x in c]
    rr = [math.log(b/a) for a,b in zip(p[-31:-1],p[-30:])]
    if len(rr)<20: return 0, {"zscore":0.0,"annualized_volatility":0.0}
    mu, sd = mean(rr), pstdev(rr) or 1e-12
    z = (mean(rr[-5:])-mu)/(sd/math.sqrt(5)); vol = sd*math.sqrt(96*365)
    vote = 1 if z>0.8 and vol<2.5 else -1 if z< -0.8 and vol<2.5 else 0
    kernel = os.path.join(os.path.dirname(__file__),"quant_core")
    if os.path.isfile(kernel):
        try:
            raw = subprocess.run([kernel],input=" ".join(map(str,rr)),text=True,capture_output=True,check=True,timeout=2).stdout.split()
            cpp_vote, cpp_z = int(raw[0]), float(raw[1])
            vote, z = (cpp_vote if vol<2.5 else 0), cpp_z
        except (OSError,ValueError,IndexError,subprocess.SubprocessError):
            pass
    return vote, {"zscore":z,"annualized_volatility":vol}

def hybrid_engine(tv,qv,metrics):
    return tv if tv==qv and tv!=0 and 40<metrics["rsi"]<65 else 0

def analyze(c, market="spot"):
    if len(c)<60: raise ValueError("Need at least 60 completed 15m candles")
    mode = market.lower()
    if mode not in ("spot","futures"): raise ValueError("Unsupported market")
    tv, tm = technical_engine(c); qv, qm = quantitative_engine(c)
    hv = hybrid_engine(tv,qv,tm)
    score = tv+qv+hv
    direction = "BUY" if score>=2 else "SELL" if score<=-2 else "WAIT"
    signal = direction if mode=="spot" else ("LONG" if direction=="BUY" else "SHORT" if direction=="SELL" else "WAIT")
    tr = []
    for i in range(1,len(c)):
        x,p = c[i],c[i-1]["close"]
        tr.append(max(x["high"]-x["low"],abs(x["high"]-p),abs(x["low"]-p)))
    atr = mean(tr[-14:]); entry = c[-1]["close"]
    sl = entry-1.5*atr if direction=="BUY" else entry+1.5*atr if direction=="SELL" else None
    risk = abs(entry-sl) if sl is not None else None
    return {
        "signal":signal,"pair":"BTCUSDT",
        "market":"Binance Spot" if mode=="spot" else "Binance USDⓈ-M Futures",
        "execution":"SIGNAL_ONLY_PAPER_MODE","timeframe":"15m completed candles",
        "reference_close":entry,"candle_time":c[-1]["time"],"technical_vote":tv,"quant_vote":qv,"hybrid_vote":hv,
        "ensemble_score":score,"rsi":tm["rsi"],"ema20":tm["ema20"],"ema50":tm["ema50"],
        "quant_zscore":qm["zscore"],"annualized_volatility":qm["annualized_volatility"],
        "atr14":atr,"stop_loss":sl,
        "target_1":entry+risk if direction=="BUY" else entry-risk if direction=="SELL" else None,
        "target_2":entry+2*risk if direction=="BUY" else entry-2*risk if direction=="SELL" else None,
        "warning":"Futures signals are not leverage or liquidation-safe trade instructions; use testnet/paper validation only." if mode=="futures" else "Spot signal only; SELL means exit/avoid, not short."
    }
