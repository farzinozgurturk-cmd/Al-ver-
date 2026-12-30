#!/usr/bin/env python3
"""Read-only public connectivity smoke test against Binance USD-M Futures testnet."""
import os
import sys

from ccxt_futures import CCXTFuturesAdapter, CCXTAdapterError


def main() -> int:
    if os.getenv("ALVER_CCXT_NETWORK_SMOKE") != "true":
        print("Skipped: set ALVER_CCXT_NETWORK_SMOKE=true to run network smoke test.")
        return 0
    try:
        client = CCXTFuturesAdapter("binanceusdm", sandbox=True)
        markets = client.markets()
        symbol = "BTC/USDT:USDT"
        if symbol not in markets:
            raise CCXTAdapterError(f"Expected futures market not found: {symbol}")
        ticker = client.ticker(symbol)
        last = ticker.get("last")
        if not isinstance(last, (int, float)) or last <= 0:
            raise CCXTAdapterError(f"Invalid ticker response: {ticker!r}")
        print(f"PASS: Binance USD-M Futures testnet reachable; {symbol} last={last}")
        return 0
    except Exception as exc:
        print(f"FAIL: Binance testnet read-only connectivity: {type(exc).__name__}: {exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
