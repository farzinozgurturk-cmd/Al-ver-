import base64
import hashlib
import hmac
import json
import os
import unittest
from unittest.mock import Mock, patch

from kucoin_futures import KuCoinError, KuCoinFuturesClient


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload
    def raise_for_status(self):
        pass
    def json(self):
        return self.payload


class KuCoinConnectorTests(unittest.TestCase):
    def client(self, session=None):
        return KuCoinFuturesClient("key", "secret", "passphrase", session=session or Mock())
    def contract(self, **overrides):
        data = {"symbol":"XBTUSDTM","status":"Open","lotSize":1,"maxOrderQty":100,
                "marketMaxOrderQty":50,"tickSize":0.1,"maxPrice":1000000,"maxLeverage":50}
        data.update(overrides)
        return data

    def test_v2_auth_headers_are_signed(self):
        client = self.client()
        with patch("kucoin_futures.time.time", return_value=1700000000):
            headers = client._headers("GET", "/api/v1/positions?currency=USDT")
        timestamp = "1700000000000"
        expected = base64.b64encode(hmac.new(
            b"secret", (timestamp + "GET/api/v1/positions?currency=USDT").encode(),
            hashlib.sha256).digest()).decode()
        expected_passphrase = base64.b64encode(hmac.new(
            b"secret", b"passphrase", hashlib.sha256).digest()).decode()
        self.assertEqual(headers["KC-API-SIGN"], expected)
        self.assertEqual(headers["KC-API-PASSPHRASE"], expected_passphrase)
        self.assertEqual(headers["KC-API-KEY-VERSION"], "2")

    def test_positions_read_only_endpoint(self):
        session = Mock()
        session.request.return_value = FakeResponse({"code": "200000", "data": [{"symbol": "XBTUSDTM"}]})
        client = self.client(session)
        self.assertEqual(client.positions(), [{"symbol": "XBTUSDTM"}])
        args = session.request.call_args
        self.assertEqual(args.args[0], "GET")
        self.assertIn("/api/v1/positions?currency=USDT", args.args[1])

    def test_order_validation_and_limit_price(self):
        with self.assertRaisesRegex(ValueError, "positive price"):
            KuCoinFuturesClient.validate_order({"symbol":"XBTUSDTM","side":"buy","type":"limit","size":1})
        clean = KuCoinFuturesClient.validate_order({
            "symbol":"XBTUSDTM","side":"buy","type":"limit","size":2,"price":"65000"
        })
        self.assertEqual(clean["size"], 2)
        self.assertEqual(clean["timeInForce"], "GTC")
        self.assertFalse(clean["reduceOnly"])


    def test_rejects_ambiguous_live_order_fields(self):
        base = {"symbol":"XBTUSDTM","side":"buy","size":1}
        with self.assertRaisesRegex(ValueError, "reduceOnly must be a boolean"):
            KuCoinFuturesClient.validate_order({**base,"reduceOnly":"false"})
        with self.assertRaisesRegex(ValueError, "whole integer"):
            KuCoinFuturesClient.validate_order({**base,"leverage":1.5})
        with self.assertRaisesRegex(ValueError, "finite positive price"):
            KuCoinFuturesClient.validate_order({**base,"type":"limit","price":"NaN"})
        with self.assertRaisesRegex(ValueError, "clientOid"):
            KuCoinFuturesClient.validate_order({**base,"clientOid":"bad id"})
        with self.assertRaisesRegex(ValueError, "100 characters"):
            KuCoinFuturesClient.validate_order({**base,"remark":"x"*101})

    def test_rejects_non_integer_contract_size(self):
        with self.assertRaisesRegex(ValueError, "positive integer"):
            KuCoinFuturesClient.validate_order({"symbol":"XBTUSDTM","side":"buy","size":1.5})

    def test_live_order_requires_per_order_confirmation(self):
        client = self.client()
        with patch.dict(os.environ, {"ALVER_KUCOIN_LIVE_TRADING":"true"}):
            with self.assertRaisesRegex(KuCoinError, "per-order confirmation"):
                client.place_order({"symbol":"XBTUSDTM","side":"buy","size":1})
        with patch.dict(os.environ, {"ALVER_KUCOIN_LIVE_TRADING":"false"}):
            with self.assertRaisesRegex(KuCoinError, "set ALVER_KUCOIN_LIVE_TRADING"):
                client.place_order({"symbol":"XBTUSDTM","side":"buy","size":1}, confirm_live=True)

    def test_live_order_is_disabled_by_default(self):
        client = self.client()
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(KuCoinError):
                client.place_order({"symbol":"XBTUSDTM","side":"buy","size":1}, confirm_live=True)

    def test_contract_metadata_is_public_and_validated_before_test_order(self):
        session = Mock()
        session.get.return_value = FakeResponse({"code":"200000","data":self.contract()})
        session.request.return_value = FakeResponse({"code":"200000","data":{"orderId":"test-id"}})
        client = self.client(session)
        result = client.test_order({"symbol":"XBTUSDTM","side":"buy","size":1})
        self.assertEqual(result["orderId"], "test-id")
        self.assertIn("/api/v1/contracts/XBTUSDTM", session.get.call_args.args[0])
        self.assertIn("/api/v1/orders/test", session.request.call_args.args[1])

    def test_contract_limits_reject_bad_size_and_tick_price(self):
        order = {"symbol":"XBTUSDTM","side":"buy","size":2}
        with self.assertRaisesRegex(ValueError, "contract maximum"):
            KuCoinFuturesClient.validate_order_against_contract(order, self.contract(marketMaxOrderQty=1))
        limit_order = {**order,"type":"limit","price":"100.05"}
        with self.assertRaisesRegex(ValueError, "tickSize"):
            KuCoinFuturesClient.validate_order_against_contract(limit_order, self.contract(tickSize=0.1))
        with self.assertRaisesRegex(ValueError, "not open"):
            KuCoinFuturesClient.validate_order_against_contract(order, self.contract(status="Closed"))

    def test_never_exposes_withdrawal_method(self):
        client = self.client()
        self.assertFalse(hasattr(client, "withdraw"))
        self.assertFalse(hasattr(client, "transfer"))

if __name__ == "__main__":
    unittest.main()
