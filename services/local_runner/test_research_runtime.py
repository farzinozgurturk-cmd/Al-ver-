import os
import unittest
from unittest.mock import patch
import run_research

class OptionalKronosRuntimeTests(unittest.TestCase):
    def setUp(self):
        self.history = [{"time": 1, "open": 1, "high": 1, "low": 1, "close": 1, "volume": 1}]

    def test_kronos_can_be_disabled_without_blocking_silo(self):
        with patch.dict(os.environ, {"ALVER_ENABLE_KRONOS": "false"}):
            result, status, device = run_research.safe_kronos_forecast(self.history, "1h")
        self.assertIsNone(result)
        self.assertEqual(status["status"], "disabled")
        self.assertIsNone(device)

    def test_model_load_failure_degrades_gracefully(self):
        with patch.dict(os.environ, {"ALVER_ENABLE_KRONOS": "true"}):
            with patch.object(run_research, "load_kronos", side_effect=RuntimeError("model unavailable")):
                result, status, device = run_research.safe_kronos_forecast(self.history, "1h")
        self.assertIsNone(result)
        self.assertEqual(status["status"], "unavailable")
        self.assertEqual(status["errorType"], "RuntimeError")
        self.assertIsNone(device)

    def test_successful_kronos_forecast_is_preserved(self):
        forecast = {"forecast": [{"close": 2}], "modelVersion": "model-sha",
                    "tokenizerRevision": "tokenizer-sha"}
        with patch.dict(os.environ, {"ALVER_ENABLE_KRONOS": "true"}):
            with patch.object(run_research, "load_kronos", return_value=("predictor", "model-sha", "tokenizer-sha", "cpu")):
                with patch.object(run_research, "forecast", return_value=forecast):
                    result, status, device = run_research.safe_kronos_forecast(self.history, "1h")
        self.assertEqual(result, forecast)
        self.assertEqual(status["status"], "available")
        self.assertEqual(device, "cpu")

if __name__ == "__main__":
    unittest.main()
