import unittest
from unittest.mock import patch, Mock
from cvd_data import collect_cvd

class CvdCollectorTests(unittest.TestCase):
    @patch("cvd_data.requests.get")
    def test_aggtrade_maker_flag_calculates_aggressor_delta(self, get):
        response = Mock()
        response.raise_for_status.return_value = None
        response.json.return_value = [
            {"p":"100","q":"2","m":False,"T":1000},
            {"p":"100","q":"1","m":True,"T":2000},
        ]
        get.return_value = response
        result = collect_cvd("BTCUSDT", "spot")
        self.assertEqual(result["windowTrades"], 2)
        self.assertEqual(result["takerBuyQuote"], 200)
        self.assertEqual(result["takerSellQuote"], 100)
        self.assertEqual(result["deltaQuote"], 100)
        self.assertAlmostEqual(result["deltaPercent"], 100/3)
        self.assertEqual(result["signal"], "BUY_PRESSURE")
        self.assertIn("/api/v3/aggTrades", get.call_args.args[0])

    def test_rejects_invalid_market(self):
        with self.assertRaises(ValueError):
            collect_cvd("BTCUSDT", "unknown")

if __name__ == "__main__":
    unittest.main()
