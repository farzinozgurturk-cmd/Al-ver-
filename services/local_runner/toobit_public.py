#!/usr/bin/env python3
"""Public, read-only Toobit market-data client for Al ver.

No API credentials are accepted or stored. This module does not expose
account, order, transfer, or withdrawal methods.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from typing import Any

import requests

BASE_URL = "https://api.toobit.com"
SYMBOL_RE = re.compile(r"^[A-Z0-9]{3,30}(?:-SWAP-USDT)?$")


class ToobitError(RuntimeError):
    pass


class ToobitPublicClient:
    def __init__(self, *, session: Any = None, timeout: int = 12):
        self.session = session or requests.Session()
        self.timeout = timeout

    @staticmethod
    def _symbol(symbol: str) -> str:
        value = str(symbol).strip().upper()
        if not SYMBOL_RE.fullmatch(value):
            raise ValueError("Invalid Toobit symbol")
        return value

    def _get(self, path: str, params: dict | None = None) -> Any:
        response = self.session.get(
            BASE_URL + path, params=params or {}, timeout=self.timeout
        )
        response.raise_for_status()
        try:
            return response.json()
        except ValueError as exc:
            raise ToobitError("Toobit returned invalid JSON") from exc

    def server_time(self) -> dict:
        data = self._get("/api/v1/time")
        if not isinstance(data, dict) or "serverTime" not in data:
            raise ToobitError("Unexpected server-time response")
        return data

    def spot_ticker(self, symbol: str) -> Any:
        return self._get("/quote/v1/ticker/price", {"symbol": self._symbol(symbol)})

    def spot_klines(self, symbol: str, interval: str = "1h", limit: int = 200) -> Any:
        if interval not in {"1m", "5m", "15m", "30m", "1h", "2h", "4h", "6h", "12h", "1d", "1w", "1M"}:
            raise ValueError("Unsupported kline interval")
        if not 1 <= int(limit) <= 1000:
            raise ValueError("limit must be between 1 and 1000")
        return self._get("/quote/v1/klines", {
            "symbol": self._symbol(symbol), "interval": interval, "limit": int(limit)
        })

    def futures_mark_price(self, symbol: str) -> Any:
        value = self._symbol(symbol)
        if not value.endswith("-SWAP-USDT"):
            raise ValueError("Futures symbol must use the Toobit contract format, e.g. BTC-SWAP-USDT")
        return self._get("/quote/v1/markPrice", {"symbol": value})

    def futures_funding_rate(self, symbol: str) -> Any:
        value = self._symbol(symbol)
        if not value.endswith("-SWAP-USDT"):
            raise ValueError("Futures symbol must use the Toobit contract format, e.g. BTC-SWAP-USDT")
        return self._get("/api/v1/futures/fundingRate", {"symbol": value})


def main() -> int:
    parser = argparse.ArgumentParser(description="Al ver Toobit public market-data check")
    parser.add_argument("market", choices=("spot", "futures"))
    parser.add_argument("--symbol", default="BTCUSDT" if False else None)
    parser.add_argument("--interval", default="1h")
    parser.add_argument("--limit", type=int, default=200)
    args = parser.parse_args()
    client = ToobitPublicClient()
    if args.market == "spot":
        symbol = args.symbol or "BTCUSDT"
        result = {"exchange": "Toobit", "market": "spot", "symbol": symbol,
                  "serverTime": client.server_time(), "ticker": client.spot_ticker(symbol),
                  "klines": client.spot_klines(symbol, args.interval, args.limit),
                  "mode": "public read-only"}
    else:
        symbol = args.symbol or "BTC-SWAP-USDT"
        result = {"exchange": "Toobit", "market": "USDT perpetual", "symbol": symbol,
                  "serverTime": client.server_time(), "markPrice": client.futures_mark_price(symbol),
                  "fundingRate": client.futures_funding_rate(symbol),
                  "mode": "public read-only"}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ToobitError, requests.RequestException, ValueError) as exc:
        print(json.dumps({"connected": False, "exchange": "Toobit", "error": str(exc)}), file=sys.stderr)
        raise SystemExit(1)
