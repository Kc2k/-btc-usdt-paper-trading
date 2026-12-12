import json, os, urllib.request, urllib.parse
from datetime import datetime, timezone

BASE = "https://api.binance.com/api/v3"
SYMBOLS = [x.strip().upper() for x in os.getenv("SYMBOLS","BTCUSDT,ETHUSDT,BNBUSDT,SOLUSDT").split(",") if x.strip()]
START_BALANCE = 5000.0
RISK_FRACTION = 0.005
MAX_POSITIONS = 4
STATE_PATH = "data/state.json"

def get_json(path, params):
    url = BASE + path + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent":"Educational-Paper-Trading-Lab/2.0"})
    with urllib.request.urlopen(req, timeout=15) as res:
        return json.loads(res.read().decode())

def ema(values, period):
    k=2/(period+1); out=values[0]
    for v in values[1:]: out=v*k+out*(1-k)
    return out

def rsi(values, period=14):
    gains=[]; losses=[]
    for a,b in zip(values[-period-1:-1],values[-period:]):
        d=b-a; gains.append(max(d,0)); losses.append(max(-d,0))
    ag=sum(gains)/period; al=sum(losses)/period
    return 100 if al==0 else 100-(100/(1+ag/al))

def scan(symbol):
    kl=get_json("/klines",{"symbol":symbol,"interval":"1h","limit":80})
    closes=[float(k[4]) for k in kl]
    highs=[float(k[2]) for k in kl]; lows=[float(k[3]) for k in kl]
    price=closes[-1]; e20=ema(closes[-40:],20); e50=ema(closes[-70:],50); rv=rsi(closes)
    trend="BULLISH" if e20>e50 else "BEARISH"
    score=50
    score += 20 if e20>e50 else -20
    score += 15 if price>e20 else -15
    score += 10 if 50<rv<68 else (-10 if rv<42 or rv>75 else 0)
    signal="LONG" if score>=75 else ("SHORT" if score<=25 else "WAIT")
    ticker=get_json("/ticker/price",{"symbol":symbol})
    live=float(ticker["price"])
    return {"symbol":symbol,"price":live,"trend":trend,"rsi":round(rv,2),"signal":signal,"score":score,
            "high":max(highs[-3:]),"low":min(lows[-3:])}

def load_state():
    try:
        with open(STATE_PATH,encoding="utf-8") as f: return json.load(f)
    except Exception:
        return {"balance":START_BALANCE,"realized_pnl":0.0,"positions":[],"history":[],"markets":[]}

def save_state(s):
    os.makedirs("data",exist_ok=True)
    with open(STATE_PATH,"w",encoding="utf-8") as f: json.dump(s,f,indent=2)

def run():
    state=load_state()
    markets=[]
    for sym in SYMBOLS:
        try: markets.append(scan(sym))
        except Exception as e: print("Scan failed",sym,str(e))
    now=datetime.now(timezone.utc).isoformat(timespec="seconds")
    bysym={m["symbol"]:m for m in markets}
    # Update open positions using latest price. Candle extremes from the most recent closed hourly candles.
    remaining=[]
    for pos in state.get("positions",[]):
        m=bysym.get(pos["symbol"])
        if not m:
            remaining.append(pos); continue
        px=m["price"]; reason=None; exit_px=None
        if pos["side"]=="LONG":
            if px<=pos["stop"]: reason="STOP"; exit_px=pos["stop"]
            elif px>=pos["target"]: reason="TARGET"; exit_px=pos["target"]
        else:
            if px>=pos["stop"]: reason="STOP"; exit_px=pos["stop"]
            elif px<=pos["target"]: reason="TARGET"; exit_px=pos["target"]
        if reason:
            gross=(exit_px-pos["entry"])*pos["qty"]*(1 if pos["side"]=="LONG" else -1)
            fees=(pos["entry"]+exit_px)*pos["qty"]*0.0004
            net=gross-fees
            state["balance"]+=net; state["realized_pnl"]+=net
            state.setdefault("history",[]).append({"symbol":pos["symbol"],"side":pos["side"],"entry":pos["entry"],
                "exit":exit_px,"qty":pos["qty"],"pnl":round(net,4),"reason":reason,"closed_at":now})
        else:
            pos["unrealized_pnl"]=round((px-pos["entry"])*pos["qty"]*(1 if pos["side"]=="LONG" else -1),4)
            remaining.append(pos)
    state["positions"]=remaining
    # Open virtual positions only; no exchange order endpoints are called.
    for m in markets:
        if len(state["positions"])>=MAX_POSITIONS: break
        if m["signal"] not in ("LONG","SHORT"): continue
        if any(p["symbol"]==m["symbol"] for p in state["positions"]): continue
        entry=m["price"]; side=m["signal"]
        stop_dist=entry*0.01
        risk_cash=max(0,state["balance"])*RISK_FRACTION
        qty=risk_cash/stop_dist if stop_dist else 0
        if qty<=0: continue
        stop=entry-stop_dist if side=="LONG" else entry+stop_dist
        target=entry+2*stop_dist if side=="LONG" else entry-2*stop_dist
        state["positions"].append({"symbol":m["symbol"],"side":side,"entry":entry,"stop":stop,
            "target":target,"qty":qty,"opened_at":now,"unrealized_pnl":0.0})
    for m in markets: m["updated"]=now
    state["markets"]=markets
    state["updated_at"]=now
    state["mode"]="PAPER ONLY — NO REAL ORDERS"
    state["history"]=state.get("history",[])[-100:]
    save_state(state)
    print("Updated paper state at",now,"markets",len(markets),"positions",len(state["positions"]))

if __name__=="__main__": run()
