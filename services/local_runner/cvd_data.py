#!/usr/bin/env python3
"""Free rolling CVD from Binance public aggregate trades; no API key or paid feed."""
from __future__ import annotations
from datetime import datetime, timezone
import requests

SPOT = "https://api.binance.com"
FUTURES = "https://fapi.binance.com"

def collect_cvd(symbol: str, market_type: str = "spot", limit: int = 1000, timeout: int = 15) -> dict:
    symbol = symbol.upper().replace("/", "")
    if not symbol.isalnum():
        raise ValueError("Invalid Binance symbol")
    if market_type not in ("spot", "perpetual"):
        raise ValueError("market_type must be spot or perpetual")
    if not 1 <= limit <= 1000:
        raise ValueError("limit must be between 1 and 1000")
    base = FUTURES if market_type == "perpetual" else SPOT
    path = "/fapi/v1/aggTrades" if market_type == "perpetual" else "/api/v3/aggTrades"
    response = requests.get(base + path, params={"symbol": symbol, "limit": limit},
                            headers={"User-Agent": "Al-ver-Free-CVD/1.0"}, timeout=timeout)
    response.raise_for_status()
    trades = response.json()
    buy_quote = sell_quote = 0.0
    for trade in trades:
        quote = float(trade["p"]) * float(trade["q"])
        # Binance m=True: buyer was maker, therefore seller was taker/aggressor.
        if trade.get("m", False):
            sell_quote += quote
        else:
            buy_quote += quote
    total = buy_quote + sell_quote
    delta = buy_quote - sell_quote
    delta_pct = (delta / total * 100.0) if total else 0.0
    signal = "BUY_PRESSURE" if delta_pct >= 5 else "SELL_PRESSURE" if delta_pct <= -5 else "BALANCED"
    return {
        "provider": "Binance public aggregate trades",
        "symbol": symbol,
        "marketType": market_type,
        "status": "available" if trades else "unavailable",
        "observedAt": datetime.now(timezone.utc).isoformat(),
        "windowStart": min((int(t["T"]) for t in trades), default=None),
        "windowEnd": max((int(t["T"]) for t in trades), default=None),
        "windowTrades": len(trades),
        "takerBuyQuote": buy_quote,
        "takerSellQuote": sell_quote,
        "deltaQuote": delta,
        "deltaPercent": delta_pct,
        "signal": signal,
        "method": "rolling sum of aggressive-buy quote minus aggressive-sell quote over latest aggregate trades",
        "limitations": [
            "Rolling snapshot of at most 1000 aggregate trades, not lifetime or exchange-wide cumulative volume.",
            "Only the selected Binance spot or USD-M perpetual market is represented.",
            "A positive/negative delta is order-flow evidence, not a standalone trade signal."
        ]
    }
