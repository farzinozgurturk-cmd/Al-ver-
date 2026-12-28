#!/usr/bin/env python3
"""Read-only Bitcoin network context from mempool.space public API.

This is network activity context, not exchange-flow data and not a price oracle.
All requests are public GETs; no wallet, private key, transaction broadcast or RPC write.
"""
from __future__ import annotations
from datetime import datetime, timezone
import requests

BASE = "https://mempool.space/api"

def collect_onchain_context(timeout: int = 15) -> dict:
    session = requests.Session()
    session.headers.update({"User-Agent": "Al-ver-OnChainResearch/1.0"})
    observed_at = datetime.now(timezone.utc).isoformat()
    try:
        mempool = session.get(f"{BASE}/mempool", timeout=timeout)
        mempool.raise_for_status()
        fees = session.get(f"{BASE}/v1/fees/recommended", timeout=timeout)
        fees.raise_for_status()
        height = session.get(f"{BASE}/blocks/tip/height", timeout=timeout)
        height.raise_for_status()
        mem, fee, tip = mempool.json(), fees.json(), int(height.text.strip())
        blocks = []
        for h in range(max(0, tip - 5), tip + 1):
            response = session.get(f"{BASE}/block-height/{h}", timeout=timeout)
            response.raise_for_status()
            block_id = response.text.strip()
            detail = session.get(f"{BASE}/block/{block_id}", timeout=timeout)
            detail.raise_for_status()
            b = detail.json()
            blocks.append({
                "height": int(b["height"]), "timestamp": int(b["timestamp"]),
                "transactionCount": int(b["tx_count"]),
                "sizeBytes": int(b.get("size", 0)),
                "medianFeeSatVb": float(b.get("medianFee", 0) or 0)
            })
        intervals = [blocks[i]["timestamp"] - blocks[i-1]["timestamp"] for i in range(1, len(blocks))]
        return {
            "provider": "mempool.space", "observedAt": observed_at, "status": "available",
            "mempool": {
                "transactionCount": int(mem.get("count", 0)),
                "virtualSize": int(mem.get("vsize", 0)),
                "totalFeeRateSatVb": float(mem.get("total_fee", 0) or 0),
                "feeHistogramBuckets": len(mem.get("fee_histogram", []))
            },
            "recommendedFeesSatVb": {
                "fastest": float(fee.get("fastestFee", 0)),
                "halfHour": float(fee.get("halfHourFee", 0)),
                "hour": float(fee.get("hourFee", 0)),
                "economy": float(fee.get("economyFee", 0))
            },
            "tipHeight": tip, "recentBlocks": blocks,
            "averageRecentBlockIntervalSeconds": (sum(intervals) / len(intervals)) if intervals else None,
            "limitations": [
                "Network congestion is not a bullish or bearish price signal by itself.",
                "This source does not label exchange inflows/outflows or wallet ownership.",
                "Use as contextual evidence only; do not infer price direction from mempool activity."
            ]
        }
    except (requests.RequestException, ValueError, KeyError, TypeError) as exc:
        return {
            "provider": "mempool.space", "observedAt": observed_at, "status": "unavailable",
            "mempool": None, "recommendedFeesSatVb": None, "tipHeight": None,
            "recentBlocks": [], "averageRecentBlockIntervalSeconds": None,
            "warnings": [f"On-chain context unavailable: {type(exc).__name__}"]
        }
