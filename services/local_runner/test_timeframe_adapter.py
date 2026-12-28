import unittest
from timeframe_adapter import to_silo_timeframes

class TimeframeAdapterTests(unittest.TestCase):
    def test_maps_binance_labels_to_silo_contract(self):
        frames = {key: [{"time": i}] for i, key in enumerate(("5m", "1h", "4h"))}
        mapped = to_silo_timeframes(frames)
        self.assertEqual(set(mapped), {"m5", "h1", "h4"})
        self.assertIs(mapped["m5"], frames["5m"])
        self.assertIs(mapped["h1"], frames["1h"])
        self.assertIs(mapped["h4"], frames["4h"])

    def test_rejects_missing_timeframe(self):
        with self.assertRaisesRegex(ValueError, "Missing Binance timeframes"):
            to_silo_timeframes({"5m": [], "1h": []})

if __name__ == "__main__":
    unittest.main()
