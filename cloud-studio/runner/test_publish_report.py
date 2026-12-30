import json
import os
import unittest
from unittest.mock import patch
from runner.publish_report import publish_report


class FakeResponse:
    def __enter__(self): return self
    def __exit__(self, *args): return False
    def read(self): return b'{"ok":true,"id":"report-1"}'


class PublisherTests(unittest.TestCase):
    @patch.dict(os.environ, {"ALVER_CLOUD_URL": "https://studio.example", "ALVER_INGEST_TOKEN": "secret"})
    @patch("runner.publish_report.urllib.request.urlopen", return_value=FakeResponse())
    def test_publishes_supported_report(self, mocked):
        result = publish_report("forecast", {"symbol": "BTCUSDT"})
        self.assertTrue(result["ok"])
        req = mocked.call_args.args[0]
        self.assertEqual(req.full_url, "https://studio.example/api/reports")
        self.assertEqual(req.get_header("Authorization"), "Bearer secret")

    def test_rejects_unsupported_kind(self):
        with patch.dict(os.environ, {"ALVER_CLOUD_URL": "https://studio.example", "ALVER_INGEST_TOKEN": "secret"}):
            with self.assertRaises(ValueError):
                publish_report("order", {})

    @patch.dict(os.environ, {}, clear=True)
    def test_requires_secrets(self):
        with self.assertRaises(RuntimeError):
            publish_report("research", {})


if __name__ == "__main__":
    unittest.main()
