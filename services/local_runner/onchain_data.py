#!/usr/bin/env python3
"""Read-only Bitcoin network context from Bitcoin Core RPC or mempool.space.

Bitcoin Core is preferred when BITCOIN_RPC_URL and credentials are configured.
Only fixed, read-only JSON-RPC methods are called. No wallet/private-key methods,
transaction signing, sending, broadcasting, or RPC write methods are exposed.
"""
from __future__ import annotations
from datetime import datetime, timezone
from urllib.parse import urlparse
import os
import requests

BASE = "https://mempool.space/api"
RPC_METHODS = {"getblockchaininfo", "getmempoolinfo", "getnetworkinfo",
               "estimatesmartfee", "getblockhash", "getblockstats"}

def _rpc_call(session: requests.Session, url: str, auth: tuple[str, str],
              method: str, params: list | None = None, timeout: int = 20):
    if method not in RPC_METHODS:
        raise ValueError("RPC method is not allow-listed")
    response = session.post(url, json={"jsonrpc":"1.0","id":"alver-readonly",
                                       "method":method,"params":params or []},
                            auth=auth, timeout=timeout)
    response.raise_for_status()
    payload = response.json()
    if payload.get("error"):
        raise RuntimeError("Bitcoin Core RPC returned an error")
    return payload["result"]

def _core_context(timeout: int) -> dict:
    url = os.environ["BITCOIN_RPC_URL"].strip()
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise ValueError("BITCOIN_RPC_URL must be an HTTP(S) RPC endpoint")
    user, password = os.environ["BITCOIN_RPC_USER"], os.environ["BITCOIN_RPC_PASSWORD"]
    session = requests.Session()
    session.headers.update({"Content-Type":"application/json","User-Agent":"Al-ver-OnChainResearch/1.0"})
    auth = (user, password)
    chain = _rpc_call(session,url,auth,"getblockchaininfo",timeout=timeout)
    mem = _rpc_call(session,url,auth,"getmempoolinfo",timeout=timeout)
    fee_estimates = {}
    for blocks, label in ((2,"fastest"),(6,"halfHour"),(12,"hour")):
        try:
            estimate = _rpc_call(session,url,auth,"estimatesmartfee",[blocks,"CONSERVATIVE"],timeout)
            rate = estimate.get("feerate")
            fee_estimates[label] = round(float(rate)*100000,2) if rate is not None else None
        except (requests.RequestException, RuntimeError, ValueError, TypeError):
            fee_estimates[label] = None
    tip = int(chain["blocks"])
    blocks = []
    for height in range(max(0,tip-5),tip+1):
        block_hash = _rpc_call(session,url,auth,"getblockhash",[height],timeout)
        stats = _rpc_call(session,url,auth,"getblockstats",[block_hash],timeout)
        blocks.append({
            "height":height, "timestamp":int(stats.get("time",0)),
            "transactionCount":int(stats.get("txs",0)),
            "sizeBytes":int(stats.get("total_size",0)),
            "averageFeeSatVb":float(stats.get("avgfeerate",0) or 0)
        })
    intervals=[blocks[i]["timestamp"]-blocks[i-1]["timestamp"] for i in range(1,len(blocks))]
    available=[v for v in fee_estimates.values() if v is not None]
    return {
        "provider":"Bitcoin Core RPC", "observedAt":datetime.now(timezone.utc).isoformat(),
        "status":"available",
        "mempool":{
            "transactionCount":int(mem.get("size",0)),
            "virtualSize":int(mem.get("bytes",0)),
            "totalFeesBtc":float(mem.get("total_fee",0) or 0),
            "feeHistogramBuckets":0
        },
        "recommendedFeesSatVb":{
            "fastest":fee_estimates["fastest"] or (max(available) if available else 0),
            "halfHour":fee_estimates["halfHour"] or (available[0] if available else 0),
            "hour":fee_estimates["hour"] or (min(available) if available else 0),
            "economy":fee_estimates["hour"] or (min(available) if available else 0)
        },
        "tipHeight":tip,"recentBlocks":blocks,
        "averageRecentBlockIntervalSeconds":(sum(intervals)/len(intervals)) if intervals else None,
        "limitations":[
            "Bitcoin Core provides network and chain state, not exchange wallet labels or attributed exchange flows.",
            "Network congestion is not a standalone bullish or bearish price signal.",
            "Fee estimates may be unavailable when the node lacks sufficient mempool/fee-estimation history."
        ]
    }

def _mempool_context(timeout: int) -> dict:
    session=requests.Session()
    session.headers.update({"User-Agent":"Al-ver-OnChainResearch/1.0"})
    mem=session.get(f"{BASE}/mempool",timeout=timeout); mem.raise_for_status()
    fees=session.get(f"{BASE}/v1/fees/recommended",timeout=timeout); fees.raise_for_status()
    height=session.get(f"{BASE}/blocks/tip/height",timeout=timeout); height.raise_for_status()
    m,f,tip=mem.json(),fees.json(),int(height.text.strip())
    blocks=[]
    for h in range(max(0,tip-5),tip+1):
        response=session.get(f"{BASE}/block-height/{h}",timeout=timeout); response.raise_for_status()
        detail=session.get(f"{BASE}/block/{response.text.strip()}",timeout=timeout); detail.raise_for_status()
        b=detail.json()
        blocks.append({"height":int(b["height"]),"timestamp":int(b["timestamp"]),
                       "transactionCount":int(b["tx_count"]),"sizeBytes":int(b.get("size",0)),
                       "medianFeeSatVb":float(b.get("medianFee",0) or 0)})
    intervals=[blocks[i]["timestamp"]-blocks[i-1]["timestamp"] for i in range(1,len(blocks))]
    return {
        "provider":"mempool.space","observedAt":datetime.now(timezone.utc).isoformat(),"status":"available",
        "mempool":{"transactionCount":int(m.get("count",0)),"virtualSize":int(m.get("vsize",0)),
                   "totalFeesBtc":float(m.get("total_fee",0) or 0),
                   "feeHistogramBuckets":len(m.get("fee_histogram",[]))},
        "recommendedFeesSatVb":{"fastest":float(f.get("fastestFee",0)),
          "halfHour":float(f.get("halfHourFee",0)),"hour":float(f.get("hourFee",0)),
          "economy":float(f.get("economyFee",0))},
        "tipHeight":tip,"recentBlocks":blocks,
        "averageRecentBlockIntervalSeconds":(sum(intervals)/len(intervals)) if intervals else None,
        "limitations":["This public source does not label exchange inflows/outflows or wallet ownership.",
          "Network congestion is not a standalone bullish or bearish price signal."]
    }

def collect_onchain_context(timeout: int = 15) -> dict:
    configured=all(os.environ.get(k) for k in ("BITCOIN_RPC_URL","BITCOIN_RPC_USER","BITCOIN_RPC_PASSWORD"))
    try:
        if configured:
            return _core_context(timeout)
        return _mempool_context(timeout)
    except (requests.RequestException, ValueError, KeyError, RuntimeError, TypeError) as exc:
        return {"provider":"Bitcoin Core RPC" if configured else "mempool.space",
                "observedAt":datetime.now(timezone.utc).isoformat(),"status":"unavailable",
                "mempool":None,"recommendedFeesSatVb":None,"tipHeight":None,
                "recentBlocks":[],"averageRecentBlockIntervalSeconds":None,
                "warnings":[f"On-chain context unavailable: {type(exc).__name__}"]}
