#!/usr/bin/env python3
"""Best-effort Binance order-flow snapshot. Public market data only; no trading."""
from __future__ import annotations
from datetime import datetime, timezone
import os, time
import requests

SPOT = "https://api.binance.com"
FUTURES = "https://fapi.binance.com"

def _get(session, base, path, params=None, timeout=12):
    r=session.get(base+path,params=params or {},timeout=timeout)
    r.raise_for_status()
    return r.json()

def collect_orderflow(symbol: str, market_type: str = "spot", timeout: int = 12) -> dict:
    symbol=symbol.upper().replace("/","")
    if not symbol.isalnum(): raise ValueError("Invalid Binance symbol")
    futures=market_type=="perpetual"
    if market_type not in ("spot","perpetual"): raise ValueError("market_type must be spot or perpetual")
    base=FUTURES if futures else SPOT
    session=requests.Session()
    session.headers.update({"User-Agent":"Al-ver-OrderFlow/1.0"})
    observed=datetime.now(timezone.utc).isoformat()
    result={"provider":"Binance public market data","symbol":symbol,"marketType":market_type,
            "observedAt":observed,"status":"partial","cvd":None,"orderBook":None,
            "funding":None,"openInterest":None,"liquidations":None,"limitations":[],"warnings":[]}
    try:
        trades=_get(session,base,("/fapi/v1/aggTrades" if futures else "/api/v3/aggTrades"),
                    {"symbol":symbol,"limit":1000},timeout)
        buy_quote=sell_quote=0.0
        for t in trades:
            quote=float(t["p"])*float(t["q"])
            # m=true means buyer was maker, so aggressor was seller.
            if t.get("m",False): sell_quote+=quote
            else: buy_quote+=quote
        total=buy_quote+sell_quote
        result["cvd"]={"windowTrades":len(trades),"takerBuyQuote":buy_quote,"takerSellQuote":sell_quote,
                       "deltaQuote":buy_quote-sell_quote,"deltaPercent":((buy_quote-sell_quote)/total*100) if total else 0,
                       "method":"sum(aggressive buy quote - aggressive sell quote) over latest 1000 aggregate trades"}
        result["status"]="available"
    except (requests.RequestException,KeyError,ValueError,TypeError) as e:
        result["warnings"].append("CVD unavailable: "+type(e).__name__)
    try:
        depth=_get(session,base,("/fapi/v1/depth" if futures else "/api/v3/depth"),
                   {"symbol":symbol,"limit":100},timeout)
        bids=sum(float(p)*float(q) for p,q in depth.get("bids",[]))
        asks=sum(float(p)*float(q) for p,q in depth.get("asks",[]))
        total=bids+asks
        result["orderBook"]={"bidNotional":bids,"askNotional":asks,
          "imbalancePercent":((bids-asks)/total*100) if total else 0,
          "levels":min(len(depth.get("bids",[])),len(depth.get("asks",[])))}
    except (requests.RequestException,KeyError,ValueError,TypeError) as e:
        result["warnings"].append("Order book unavailable: "+type(e).__name__)
    if futures:
        try:
            rows=_get(session,FUTURES,"/fapi/v1/fundingRate",{"symbol":symbol,"limit":1},timeout)
            if rows: result["funding"]={"rate":float(rows[-1]["fundingRate"]),"fundingTime":int(rows[-1]["fundingTime"])}
        except (requests.RequestException,KeyError,ValueError,TypeError) as e:
            result["warnings"].append("Funding unavailable: "+type(e).__name__)
        try:
            oi=_get(session,FUTURES,"/fapi/v1/openInterest",{"symbol":symbol},timeout)
            result["openInterest"]={"contracts":float(oi["openInterest"]),"time":int(oi["time"])}
        except (requests.RequestException,KeyError,ValueError,TypeError) as e:
            result["warnings"].append("Open interest unavailable: "+type(e).__name__)
        try:
            orders=_get(session,FUTURES,"/fapi/v1/forceOrders",{"symbol":symbol,"limit":100},timeout)
            buy=sum(float(x.get("avgPrice",0))*float(x.get("executedQty",0)) for x in orders if x.get("side")=="BUY")
            sell=sum(float(x.get("avgPrice",0))*float(x.get("executedQty",0)) for x in orders if x.get("side")=="SELL")
            result["liquidations"]={"buySideNotional":buy,"sellSideNotional":sell,"records":len(orders)}
        except (requests.RequestException,KeyError,ValueError,TypeError) as e:
            result["warnings"].append("Liquidation snapshot unavailable: "+type(e).__name__)
    result["limitations"]=[
      "CVD is a rolling 1000-aggregate-trade snapshot, not exchange-wide cumulative volume.",
      "Order-book depth is a point-in-time snapshot and can change or be spoofed.",
      "Funding, open interest and force-order history are futures-only and may be unavailable due to venue limits.",
      "This feed is Binance-only; it does not represent the entire crypto market."
    ]
    if result["cvd"] is None and result["orderBook"] is None: result["status"]="unavailable"
    return result
