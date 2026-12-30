import hashlib
import hmac
import unittest
from unittest.mock import Mock, patch

from toobit_futures import ToobitClient, ToobitError


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload
    def raise_for_status(self):
        pass
    def json(self):
        return self.payload


class ToobitConnectorTests(unittest.TestCase):
    def client(self, session=None):
        return ToobitClient("key", "secret", session=session or Mock())

    def test_signed_balance_request_uses_documented_hmac_and_header(self):
        session = Mock()
        session.get.return_value = FakeResponse({"code": 200, "data": []})
        client = self.client(session)
        with patch("toobit_futures.time.time", return_value=1700000000):
            client.futures_balance()
        url = session.get.call_args.args[0]
        self.assertIn("/api/v1/futures/balance?", url)
        self.assertEqual(session.get.call_args.kwargs["headers"]["X-BB-APIKEY"], "key")
        query = url.split("?", 1)[1]
        unsigned, signature = query.rsplit("&signature=", 1)
        expected = hmac.new(b"secret", unsigned.encode(), hashlib.sha256).hexdigest()
        self.assertEqual(signature, expected)
        self.assertIn("timestamp=1700000000000", unsigned)

    def test_positions_uses_documented_endpoint(self):
        session = Mock()
        session.get.return_value = FakeResponse([])
        self.client(session).positions(symbol="BTC-SWAP-USDT")
        self.assertIn("/api/v1/futures/positions?", session.get.call_args.args[0])

    def test_validate_contract_symbol_side_and_size(self):
        base = {"symbol":"BTC-SWAP-USDT","side":"BUY_OPEN","type":"LIMIT","priceType":"MARKET",
                "quantity":"2","newClientOrderId":"alver-001"}
        self.assertEqual(ToobitClient.validate_futures_order(base)["quantity"], "2")
        with self.assertRaisesRegex(ValueError, "symbol"):
            ToobitClient.validate_futures_order({**base,"symbol":"BTCUSDT"})
        with self.assertRaisesRegex(ValueError, "whole contract"):
            ToobitClient.validate_futures_order({**base,"quantity":"1.5"})

    def test_live_orders_are_hard_disabled(self):
        client = self.client()
        order = {"symbol":"BTC-SWAP-USDT","side":"BUY_OPEN","type":"LIMIT","priceType":"MARKET",
                 "quantity":"1","newClientOrderId":"alver-002"}
        with self.assertRaisesRegex(ToobitError, "hard-disabled"):
            client.place_futures_order(order, confirm_live=True)
        client.session.request.assert_not_called()

    def test_missing_credentials_block_signed_calls(self):
        with self.assertRaisesRegex(ToobitError, "Missing"):
            ToobitClient("", "").futures_balance()


if __name__ == "__main__":
    unittest.main()
