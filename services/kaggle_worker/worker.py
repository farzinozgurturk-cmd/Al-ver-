#!/usr/bin/env python3
"""Kaggle/Colab queue worker for Al ver. Research-only; never places orders."""
# Forex is intentionally blocked until broker candles and a session calendar are integrated.
import os, time, requests, pandas as pd
from datetime import datetime, timezone

API=os.environ["SILO_API_URL"].rstrip("/")
WORKER_TOKEN=os.environ["SILO_WORKER_TOKEN"]
KRONOS_URL=os.environ["KRONOS_ENDPOINT"].rstrip("/")+"/v1/forecast"
KRONOS_KEY=os.environ["KRONOS_API_KEY"]
WORKER_ID=os.environ.get("SILO_WORKER_ID","kaggle-worker-01")
MARKET_CLASS=os.environ.get("ALVER_MARKET_CLASS","crypto").lower()
MARKET_TYPE=os.environ.get("ALVER_MARKET_TYPE","spot").lower()
POLL_SECONDS=int(os.environ.get("SILO_POLL_SECONDS","15"))
HEADERS={"Authorization":"Bearer "+WORKER_TOKEN,"Content-Type":"application/json"}
BINANCE_SPOT="https://api.binance.com/api/v3/klines"
BINANCE_FUTURES="https://fapi.binance.com/fapi/v1/klines"
INTERVALS={"5m":"5m","5":"5m","1h":"1h","60":"1h","4h":"4h","240":"4h"}

def candles(symbol, interval, count=450):
    endpoint=BINANCE_FUTURES if MARKET_TYPE=="perpetual" else BINANCE_SPOT
    response=requests.get(endpoint,params={"symbol":symbol,"interval":interval,"limit":count},timeout=30)
    response.raise_for_status()
    rows=response.json()
    if not isinstance(rows,list) or len(rows)<400: raise RuntimeError("Insufficient Binance candles for "+interval)
    now_ms=int(time.time()*1000)
    # Exclude the currently forming candle.
    rows=[r for r in rows if int(r[6])<now_ms]
    if len(rows)<400: raise RuntimeError("Insufficient completed candles for "+interval)
    out=[]
    for r in rows[-400:]:
        out.append({"time":int(r[0]),"open":float(r[1]),"high":float(r[2]),"low":float(r[3]),"close":float(r[4]),"volume":float(r[5])})
    return out

def run_job(job):
    payload=job["payload"]
    if MARKET_CLASS!="crypto" or MARKET_TYPE not in ("spot","perpetual"):
        raise RuntimeError("This worker currently supports crypto only; configure a broker feed/session calendar for Forex.")
    symbol=str(payload["symbol"]).split(":")[-1].replace("/","").upper()
    if not symbol.endswith(("USDT","USDC","BTC","ETH","BNB")):
        raise RuntimeError("Unsupported or ambiguous Binance symbol: "+symbol)
    frames={tf:candles(symbol,tf) for tf in ("5m","1h","4h")}
    requested=INTERVALS.get(str(payload.get("timeframe","5m")).lower())
    if not requested: raise RuntimeError("Kronos interval must be 5m, 1h or 4h")
    history=frames[requested]
    step={"5m":300000,"1h":3600000,"4h":14400000}[requested]
    future=[history[-1]["time"]+step*i for i in (1,2,3)]
    kreq={"symbol":payload["symbol"],"venue":payload.get("venue","BINANCE"),"marketClass":"crypto","marketType":MARKET_TYPE,
          "interval":requested,"history":history,"historyIsClosed":True,"futureTimestamps":future,"predictionLength":3}
    kr=requests.post(KRONOS_URL,json=kreq,headers={"Authorization":"Bearer "+KRONOS_KEY},timeout=180)
    kr.raise_for_status()
    forecast=kr.json()
    return {"marketClass":"crypto","marketType":MARKET_TYPE,"interval":requested,"marketDataSource":"Binance USD-M perpetual OHLCV" if MARKET_TYPE=="perpetual" else "Binance public spot OHLCV",
            "timeframes":frames,"kronosForecast":forecast,"worker":{"id":WORKER_ID,"completedAt":datetime.now(timezone.utc).isoformat()},
            "researchOnly":True}

def main():
    print("Al ver Kaggle worker started:",WORKER_ID)
    while True:
        try:
            r=requests.post(API+"/v1/jobs/claim",json={"workerId":WORKER_ID},headers=HEADERS,timeout=30)
            if r.status_code==204:
                time.sleep(POLL_SECONDS); continue
            r.raise_for_status()
            job=r.json()["job"]
            try:
                result=run_job(job)
                done=requests.post(API+f"/v1/jobs/{job['id']}/complete",json={"workerId":WORKER_ID,"result":result},headers=HEADERS,timeout=60)
                if done.status_code==422:
                    print("SILO rejected result; job will be retried after lease:",done.text)
                else:
                    done.raise_for_status(); print("Completed job",job["id"],done.json())
            except Exception as exc:
                print("Job",job["id"],"processing failed:",repr(exc))
                # Do not mark as complete; lease expiry returns it to the queue for bounded retry.
                time.sleep(3)
        except Exception as exc:
            print("Queue connection error:",repr(exc)); time.sleep(POLL_SECONDS)

if __name__=="__main__": main()
