#!/usr/bin/env python3
"""KuCoin Classic Futures connector for Al ver.

Default behavior is read-only. No withdrawal/transfer methods exist. Live orders
require both an explicit call-site confirmation and ALVER_KUCOIN_LIVE_TRADING=true.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import hmac
import json
import math
import os
import re
import sys
import time
import uuid
from typing import Any
from urllib.parse import urlencode

import requests

BASE_URL = "https://api-futures.kucoin.com"
# Temporarily disabled: Al ver uses Toobit as its only exchange integration.
KUCOIN_CONNECTOR_ENABLED = False
KEY_VERSION = "2"


class KuCoinError(RuntimeError):
    pass


class KuCoinFuturesClient:
    def __init__(self, api_key: str | None = None, api_secret: str | None = None,
                 api_passphrase: str | None = None, *, session: Any = None,
                 timeout: int = 15):
        self.api_key = api_key if api_key is not None else os.getenv("KUCOIN_API_KEY", "")
        self.api_secret = api_secret if api_secret is not None else os.getenv("KUCOIN_API_SECRET", "")
        self.api_passphrase = api_passphrase if api_passphrase is not None else os.getenv("KUCOIN_API_PASSPHRASE", "")
        self.key_version = os.getenv("KUCOIN_API_KEY_VERSION", KEY_VERSION)
        self.session = session or requests.Session()
        self.timeout = timeout

    @property
    def configured(self) -> bool:
        return bool(self.api_key and self.api_secret and self.api_passphrase)

    def _assert_enabled(self) -> None:
        if not KUCOIN_CONNECTOR_ENABLED:
            raise KuCoinError("KuCoin connector is disabled. Toobit is the active exchange for Al ver.")

    def _headers(self, method: str, endpoint: str, body: str = "") -> dict[str, str]:
        if not self.configured:
            raise KuCoinError("Missing KUCOIN_API_KEY, KUCOIN_API_SECRET, or KUCOIN_API_PASSPHRASE")
        timestamp = str(int(time.time() * 1000))
        prehash = timestamp + method.upper() + endpoint + body
        signature = base64.b64encode(
            hmac.new(self.api_secret.encode(), prehash.encode(), hashlib.sha256).digest()
        ).decode()
        if self.key_version == "2":
            passphrase = base64.b64encode(
                hmac.new(self.api_secret.encode(), self.api_passphrase.encode(), hashlib.sha256).digest()
            ).decode()
        elif self.key_version == "1":
            passphrase = self.api_passphrase
        else:
            raise KuCoinError("KUCOIN_API_KEY_VERSION must be 1 or 2")
        return {
            "KC-API-KEY": self.api_key,
            "KC-API-SIGN": signature,
            "KC-API-TIMESTAMP": timestamp,
            "KC-API-PASSPHRASE": passphrase,
            "KC-API-KEY-VERSION": self.key_version,
            "Content-Type": "application/json",
        }

    def _request(self, method: str, path: str, *, params: dict | None = None,
                 payload: dict | None = None) -> dict:
        self._assert_enabled()
        query = urlencode(sorted((params or {}).items()))
        endpoint = path + (("?" + query) if query else "")
        body = json.dumps(payload, separators=(",", ":"), ensure_ascii=False) if payload is not None else ""
        headers = self._headers(method, endpoint, body)
        response = self.session.request(
            method.upper(), BASE_URL + endpoint, headers=headers,
            data=body if body else None, timeout=self.timeout,
        )
        response.raise_for_status()
        result = response.json()
        if not isinstance(result, dict) or result.get("code") != "200000":
            raise KuCoinError("KuCoin API returned an unsuccessful response")
        return result.get("data", {})

    def contract_details(self, symbol: str) -> dict:
        """Fetch public contract metadata; no API key or trading permission is required."""
        self._assert_enabled()
        symbol = str(symbol).upper()
        if not re.fullmatch(r"[A-Z0-9]{3,30}", symbol):
            raise ValueError("Invalid KuCoin futures contract symbol")
        response = self.session.get(BASE_URL + "/api/v1/contracts/" + symbol, timeout=self.timeout)
        response.raise_for_status()
        result = response.json()
        if not isinstance(result, dict) or result.get("code") != "200000" or not isinstance(result.get("data"), dict):
            raise KuCoinError("KuCoin returned invalid contract metadata")
        data = result["data"]
        if data.get("symbol") != symbol:
            raise KuCoinError("KuCoin contract metadata symbol mismatch")
        return data

    @staticmethod
    def validate_order_against_contract(order: dict, contract: dict) -> dict:
        clean = KuCoinFuturesClient.validate_order(order)
        if not isinstance(contract, dict) or contract.get("symbol") != clean["symbol"]:
            raise ValueError("Contract metadata does not match the order symbol")
        if contract.get("status") != "Open":
            raise ValueError("KuCoin contract is not open for trading")
        try:
            lot_size = float(contract["lotSize"])
            max_qty = float(contract["maxOrderQty"])
            market_max_qty = float(contract.get("marketMaxOrderQty", max_qty))
            tick_size = float(contract["tickSize"])
            max_price = float(contract["maxPrice"])
            max_leverage = float(contract["maxLeverage"])
        except (KeyError, TypeError, ValueError):
            raise ValueError("KuCoin contract metadata is incomplete")
        if not all(math.isfinite(x) and x > 0 for x in
                   (lot_size, max_qty, market_max_qty, tick_size, max_price, max_leverage)):
            raise ValueError("KuCoin contract metadata contains invalid limits")
        if not math.isclose(clean["size"] / lot_size, round(clean["size"] / lot_size), abs_tol=1e-9):
            raise ValueError("Order size does not match the contract lotSize")
        quantity_limit = market_max_qty if clean["type"] == "market" else max_qty
        if clean["size"] > quantity_limit:
            raise ValueError("Order size exceeds the contract maximum")
        if clean["type"] == "limit":
            price = float(clean["price"])
            if price > max_price:
                raise ValueError("Limit price exceeds the contract maximum")
            if not math.isclose(price / tick_size, round(price / tick_size), abs_tol=1e-8):
                raise ValueError("Limit price does not match the contract tickSize")
        if clean.get("leverage") is not None and clean["leverage"] > max_leverage:
            raise ValueError("Leverage exceeds the contract maximum")
        return clean

    def account_overview(self, currency: str = "USDT") -> dict:
        return self._request("GET", "/api/v1/account-overview", params={"currency": currency})

    def positions(self, currency: str = "USDT") -> list[dict]:
        data = self._request("GET", "/api/v1/positions", params={"currency": currency})
        if not isinstance(data, list):
            raise KuCoinError("Unexpected KuCoin positions response")
        return data

    @staticmethod
    def validate_order(order: dict) -> dict:
        if not isinstance(order, dict):
            raise ValueError("Order must be a JSON object")
        symbol = str(order.get("symbol", "")).upper()
        if not re.fullmatch(r"[A-Z0-9]{3,30}", symbol):
            raise ValueError("Invalid KuCoin futures contract symbol")
        side = str(order.get("side", "")).lower()
        if side not in ("buy", "sell"):
            raise ValueError("side must be buy or sell")
        order_type = str(order.get("type", "market")).lower()
        if order_type not in ("market", "limit"):
            raise ValueError("type must be market or limit")
        try:
            size = int(order.get("size", 0))
        except (TypeError, ValueError):
            raise ValueError("size must be a positive integer contract count")
        if size <= 0 or str(size) != str(order.get("size")):
            raise ValueError("size must be a positive integer contract count")
        client_oid = str(order.get("clientOid") or uuid.uuid4().hex)
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,40}", client_oid):
            raise ValueError("clientOid must be 1-40 characters using letters, numbers, _ or -")
        reduce_only = order.get("reduceOnly", False)
        if not isinstance(reduce_only, bool):
            raise ValueError("reduceOnly must be a boolean")
        clean = {
            "clientOid": client_oid,
            "symbol": symbol,
            "marginMode": str(order.get("marginMode", "ISOLATED")).upper(),
            "positionSide": str(order.get("positionSide", "BOTH")).upper(),
            "side": side,
            "type": order_type,
            "size": size,
            "reduceOnly": reduce_only,
        }
        if clean["marginMode"] not in ("ISOLATED", "CROSS"):
            raise ValueError("marginMode must be ISOLATED or CROSS")
        if clean["positionSide"] not in ("BOTH", "LONG", "SHORT"):
            raise ValueError("positionSide must be BOTH, LONG, or SHORT")
        if order_type == "limit":
            try:
                price = float(order.get("price", 0))
            except (TypeError, ValueError):
                price = 0
            if not math.isfinite(price) or price <= 0:
                raise ValueError("A finite positive price is required for limit orders")
            clean["price"] = str(order["price"])
            clean["timeInForce"] = str(order.get("timeInForce", "GTC")).upper()
            if clean["timeInForce"] not in ("GTC", "IOC", "FOK"):
                raise ValueError("timeInForce must be GTC, IOC, or FOK")
        if order.get("leverage") is not None:
            raw_leverage = order["leverage"]
            if isinstance(raw_leverage, bool) or not (
                isinstance(raw_leverage, int) or
                isinstance(raw_leverage, str) and re.fullmatch(r"\d+", raw_leverage)
            ):
                raise ValueError("leverage must be a whole integer")
            leverage = int(raw_leverage)
            if not 1 <= leverage <= 100:
                raise ValueError("leverage must be between 1 and 100; actual contract limits may be lower")
            clean["leverage"] = leverage
        if order.get("remark") is not None:
            remark = str(order["remark"])
            if len(remark) > 100:
                raise ValueError("remark must not exceed 100 characters")
            clean["remark"] = remark
        return clean

    def test_order(self, order: dict) -> dict:
        """KuCoin validates the order but does not send it to the matching engine."""
        clean = self.validate_order(order)
        contract = self.contract_details(clean["symbol"])
        clean = self.validate_order_against_contract(clean, contract)
        return self._request("POST", "/api/v1/orders/test", payload=clean)

    def place_order(self, order: dict, *, confirm_live: bool = False) -> dict:
        """Live execution is deliberately double-gated and never called by research runner."""
        if not confirm_live:
            raise KuCoinError("Live order blocked: explicit per-order confirmation is required")
        if os.getenv("ALVER_KUCOIN_LIVE_TRADING", "").lower() != "true":
            raise KuCoinError("Live order blocked: set ALVER_KUCOIN_LIVE_TRADING=true only after approval")
        clean = self.validate_order(order)
        contract = self.contract_details(clean["symbol"])
        clean = self.validate_order_against_contract(clean, contract)
        return self._request("POST", "/api/v1/orders", payload=clean)


def main() -> int:
    parser = argparse.ArgumentParser(description="Al ver KuCoin Futures connection check (read-only)")
    parser.add_argument("command", choices=("status",))
    parser.add_argument("--currency", default="USDT")
    args = parser.parse_args()
    client = KuCoinFuturesClient()
    if not client.configured:
        print(json.dumps({"connected": False, "reason": "KuCoin API secrets are not configured"}))
        return 2
    # General permission is sufficient for the initial read-only positions check.
    # Account overview is intentionally not called because KuCoin documents it
    # under Futures permission, which may also enable order placement.
    positions = client.positions(args.currency)
    # Never print credentials or raw authentication headers.
    print(json.dumps({
        "connected": True,
        "exchange": "KuCoin",
        "market": "Classic Futures",
        "currency": args.currency,
        "accountOverview": "not requested (requires Futures permission)",
        "openPositions": positions,
        "liveOrdersEnabled": os.getenv("ALVER_KUCOIN_LIVE_TRADING", "").lower() == "true",
        "withdrawalsSupported": False,
        "mode": "read-only connection check",
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (KuCoinError, requests.RequestException, ValueError) as exc:
        print(json.dumps({"connected": False, "error": str(exc)}), file=sys.stderr)
        raise SystemExit(1)
