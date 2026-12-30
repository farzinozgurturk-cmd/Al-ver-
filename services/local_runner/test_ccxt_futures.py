import os
import unittest
from unittest.mock import patch

from ccxt_futures import CCXTFuturesAdapter, CCXTAdapterError


class FakeExchange:
    def __init__(self, config):
        self.config = config
        self.sandbox_calls = []
        self.orders = []

    def set_sandbox_mode(self, enabled):
        self.sandbox_calls.append(enabled)

    def load_markets(self):
        return {"BTC/USDT:USDT": {"active": True}}

    def fetch_ticker(self, symbol):
        return {"symbol": symbol, "last": 100}

    def fetch_positions(self, symbols=None):
        return [{"symbol": "BTC/USDT:USDT"}]

    def fetch_balance(self):
        return {"USDT": {"free": 100}}

    def create_order(self, *args):
        self.orders.append(args)
        return {"id": "test-order"}


class CCXTFuturesTests(unittest.TestCase):
    def setUp(self):
        self.instances = []
        def factory(config):
            obj = FakeExchange(config)
            self.instances.append(obj)
            return obj
        self.factory = factory

    def test_sandbox_default_and_public_reads(self):
        adapter = CCXTFuturesAdapter("binanceusdm", exchange_factory=self.factory)
        self.assertEqual(self.instances[0].sandbox_calls, [True])
        self.assertIn("BTC/USDT:USDT", adapter.markets())
        self.assertEqual(adapter.ticker("BTC/USDT:USDT")["last"], 100)
        self.assertEqual(len(adapter.positions()), 1)
        self.assertIn("USDT", adapter.balance())

    def test_order_requires_explicit_confirmation_even_in_sandbox(self):
        adapter = CCXTFuturesAdapter("binanceusdm", exchange_factory=self.factory)
        with self.assertRaises(CCXTAdapterError):
            adapter.place_order("BTC/USDT:USDT", "buy", "market", 1)
        self.assertEqual(self.instances[0].orders, [])
        result = adapter.place_order(
            "BTC/USDT:USDT", "buy", "market", 1, confirm_live=True
        )
        self.assertEqual(result["id"], "test-order")

    def test_live_order_requires_two_gates(self):
        adapter = CCXTFuturesAdapter(
            "binanceusdm", sandbox=False, exchange_factory=self.factory
        )
        with patch.dict(os.environ, {"ALVER_CCXT_LIVE_TRADING": "false"}):
            with self.assertRaises(CCXTAdapterError):
                adapter.place_order(
                    "BTC/USDT:USDT", "buy", "market", 1, confirm_live=True
                )
        self.assertEqual(self.instances[0].orders, [])

    def test_rejects_unknown_exchange_and_invalid_order(self):
        with self.assertRaises(ValueError):
            CCXTFuturesAdapter("unknown", exchange_factory=self.factory)
        adapter = CCXTFuturesAdapter("kucoinfutures", exchange_factory=self.factory)
        with self.assertRaises(ValueError):
            adapter.place_order("BTC/USDT:USDT", "sideways", "market", 1,
                                confirm_live=True)


if __name__ == "__main__":
    unittest.main()
