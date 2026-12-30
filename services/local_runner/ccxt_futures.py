#!/usr/bin/env python3
"""Optional CCXT futures adapter for Al ver.

Read-only by default. Live order placement requires BOTH an explicit call-site
confirmation and ALVER_CCXT_LIVE_TRADING=true. Withdrawals/transfers are absent.
"""
from __future__ import annotations

import os
from typing import Any, Callable

SUPPORTED_EXCHANGES = {"binanceusdm", "kucoinfutures"}


class CCXTAdapterError(RuntimeError):
    pass


class CCXTFuturesAdapter:
    def __init__(
        self,
        exchange_id: str,
        *,
        api_key: str | None = None,
        secret: str | None = None,
        password: str | None = None,
        sandbox: bool = True,
        exchange_factory: Callable[..., Any] | None = None,
    ):
        exchange_id = exchange_id.lower().strip()
        if exchange_id not in SUPPORTED_EXCHANGES:
            raise ValueError(f"Unsupported futures exchange: {exchange_id}")
        if exchange_factory is None:
            try:
                import ccxt
            except ImportError as exc:
                raise CCXTAdapterError(
                    "CCXT is optional; install services/local_runner/requirements-exchange.txt"
                ) from exc
            exchange_factory = getattr(ccxt, exchange_id, None)
        if exchange_factory is None:
            raise CCXTAdapterError(f"CCXT exchange {exchange_id} is unavailable")

        key = api_key if api_key is not None else os.getenv("ALVER_CCXT_API_KEY", "")
        sec = secret if secret is not None else os.getenv("ALVER_CCXT_SECRET", "")
        pwd = password if password is not None else os.getenv("ALVER_CCXT_PASSWORD", "")
        config: dict[str, Any] = {
            "enableRateLimit": True,
            "options": {"defaultType": "swap"},
        }
        if key:
            config["apiKey"] = key
        if sec:
            config["secret"] = sec
        if pwd:
            config["password"] = pwd
        self.exchange = exchange_factory(config)
        self.exchange_id = exchange_id
        self.sandbox = bool(sandbox)
        if self.sandbox:
            setter = getattr(self.exchange, "set_sandbox_mode", None)
            if not callable(setter):
                raise CCXTAdapterError(f"{exchange_id} does not expose CCXT sandbox mode")
            setter(True)

    def markets(self) -> dict:
        return self.exchange.load_markets()

    def ticker(self, symbol: str) -> dict:
        return self.exchange.fetch_ticker(symbol)

    def positions(self, symbols: list[str] | None = None) -> list[dict]:
        fetch = getattr(self.exchange, "fetch_positions", None)
        if not callable(fetch):
            raise CCXTAdapterError(f"{self.exchange_id} does not support fetch_positions")
        return fetch(symbols)

    def balance(self) -> dict:
        return self.exchange.fetch_balance()

    def place_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        amount: float,
        *,
        price: float | None = None,
        params: dict | None = None,
        confirm_live: bool = False,
    ) -> dict:
        """Place only in sandbox by default; live requires two independent gates."""
        live_enabled = os.getenv("ALVER_CCXT_LIVE_TRADING", "").lower() == "true"
        if not self.sandbox and not (confirm_live and live_enabled):
            raise CCXTAdapterError(
                "Live order blocked: require confirm_live=True and ALVER_CCXT_LIVE_TRADING=true"
            )
        if self.sandbox and not confirm_live:
            raise CCXTAdapterError("Sandbox order requires explicit confirm_live=True")
        if side.lower() not in {"buy", "sell"}:
            raise ValueError("side must be buy or sell")
        if order_type.lower() not in {"market", "limit"}:
            raise ValueError("order_type must be market or limit")
        if not isinstance(amount, (int, float)) or isinstance(amount, bool) or amount <= 0:
            raise ValueError("amount must be positive")
        if order_type.lower() == "limit" and (
            not isinstance(price, (int, float)) or isinstance(price, bool) or price <= 0
        ):
            raise ValueError("limit orders require a positive price")
        return self.exchange.create_order(
            symbol, order_type.lower(), side.lower(), amount, price, params or {}
        )
