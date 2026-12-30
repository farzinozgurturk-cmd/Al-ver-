#!/usr/bin/env python3
"""Toobit USDT-M Futures REST connector for Al ver.

Read-only account/position access is supported. Live order placement is deliberately
hard-disabled until the separate live-execution release is explicitly authorized.
Credentials are read only from environment/secret storage; never from notebooks.
"""
from __future__ import annotations

import hashlib
import hmac
import os
import re
import time
from collections import OrderedDict
from typing import Any
from urllib.parse import urlencode

import requests

BASE_URL = "https://api.toobit.com"
LIVE_TRADING_ENABLED = False


class ToobitError(RuntimeError):
    pass


class ToobitClient:
    def __init__(self, api_key: str | None = None, secret_key: str | None = None,
                 *, session: Any = None, timeout: int = 15):
        self.api_key = api_key if api_key is not None else os.getenv("TOOBIT_API_KEY", "")
        self.secret_key = secret_key if secret_key is not None else os.getenv("TOOBIT_SECRET_KEY", "")
        self.session = session or requests.Session()
        self.timeout = timeout

    @property
    def configured(self) -> bool:
        return bool(self.api_key and self.secret_key)

    @staticmethod
    def _check_response(response: Any) -> Any:
        response.raise_for_status()
        data = response.json()
        if isinstance(data, dict):
            code = data.get("code")
            if code not in (None, 200, "200", 0, "0"):
                raise ToobitError(f"Toobit API error {code}: {data.get('msg', 'request failed')}")
        return data

    def public_get(self, path: str, params: dict | None = None) -> Any:
        if not path.startswith("/") or "?" in path:
            raise ValueError("path must be an absolute API path without a query string")
        response = self.session.get(BASE_URL + path, params=params or {}, timeout=self.timeout)
        return self._check_response(response)

    def signed_request(self, method: str, path: str, params: dict | None = None) -> Any:
        if not self.configured:
            raise ToobitError("Missing TOOBIT_API_KEY or TOOBIT_SECRET_KEY")
        method = method.upper()
        if method not in ("GET", "POST", "PUT", "DELETE"):
            raise ValueError("Unsupported HTTP method")
        if not path.startswith("/") or "?" in path:
            raise ValueError("path must be an absolute API path without a query string")
        ordered = OrderedDict((str(k), str(v)) for k, v in (params or {}).items() if v is not None)
        ordered["timestamp"] = str(int(time.time() * 1000))
        ordered.setdefault("recvWindow", "5000")
        unsigned_query = urlencode(list(ordered.items()))
        signature = hmac.new(self.secret_key.encode(), unsigned_query.encode(), hashlib.sha256).hexdigest()
        signed_query = unsigned_query + "&signature=" + signature
        headers = {"X-BB-APIKEY": self.api_key}
        url = BASE_URL + path
        if method == "GET":
            response = self.session.get(url + "?" + signed_query, headers=headers, timeout=self.timeout)
        else:
            headers["Content-Type"] = "application/x-www-form-urlencoded"
            response = self.session.request(method, url, headers=headers, data=signed_query, timeout=self.timeout)
        return self._check_response(response)

    def futures_balance(self, category: str | None = None) -> Any:
        params = {"category": category} if category else {}
        return self.signed_request("GET", "/api/v1/futures/balance", params)

    def positions(self, symbol: str | None = None, side: str | None = None,
                  category: str | None = None) -> Any:
        if side is not None and side not in ("LONG", "SHORT"):
            raise ValueError("side must be LONG or SHORT")
        params = {"symbol": symbol, "side": side, "category": category}
        return self.signed_request("GET", "/api/v1/futures/positions", params)

    def account_leverage(self, symbol: str | None = None, category: str | None = None) -> Any:
        return self.signed_request("GET", "/api/v1/futures/accountLeverage",
                                   {"symbol": symbol, "category": category})

    @staticmethod
    def validate_futures_order(order: dict) -> dict:
        if not isinstance(order, dict):
            raise ValueError("order must be an object")
        symbol = str(order.get("symbol", ""))
        if not re.fullmatch(r"[A-Z0-9]+-SWAP-USDT", symbol):
            raise ValueError("symbol must use Toobit USDT-M format, e.g. BTC-SWAP-USDT")
        side = str(order.get("side", ""))
        if side not in ("BUY_OPEN", "SELL_OPEN", "BUY_CLOSE", "SELL_CLOSE"):
            raise ValueError("invalid futures order side")
        order_type = str(order.get("type", "LIMIT"))
        if order_type not in ("LIMIT", "STOP"):
            raise ValueError("type must be LIMIT or STOP")
        price_type = str(order.get("priceType", "MARKET"))
        if price_type not in ("INPUT", "MARKET"):
            raise ValueError("priceType must be INPUT or MARKET")
        client_id = str(order.get("newClientOrderId", ""))
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,36}", client_id):
            raise ValueError("newClientOrderId must be 1-36 safe characters")
        quantity = order.get("quantity")
        if quantity is None or not re.fullmatch(r"[0-9]+", str(quantity)) or int(quantity) <= 0:
            raise ValueError("quantity must be a positive whole contract count")
        clean = dict(order)
        clean.update({"symbol": symbol, "side": side, "type": order_type, "priceType": price_type,
                      "quantity": str(quantity), "newClientOrderId": client_id})
        if order_type == "LIMIT" and price_type == "INPUT":
            try:
                price = float(order.get("price", 0))
            except (TypeError, ValueError):
                price = 0
            if not (price > 0 and price < float("inf")):
                raise ValueError("LIMIT order requires a finite positive price")
        if order_type == "STOP":
            try:
                stop_price = float(order.get("stopPrice", 0))
            except (TypeError, ValueError):
                stop_price = 0
            if not (stop_price > 0 and stop_price < float("inf")):
                raise ValueError("STOP order requires a finite positive stopPrice")
        return clean

    def place_futures_order(self, order: dict, *, confirm_live: bool = False) -> Any:
        self.validate_futures_order(order)
        if not LIVE_TRADING_ENABLED:
            raise ToobitError("Live trading is hard-disabled in this release; no order was sent.")
        if not confirm_live:
            raise ToobitError("Per-order live confirmation is required.")
        return self.signed_request("POST", "/api/v1/futures/order", order)
