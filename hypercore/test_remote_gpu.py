"""Safety tests for the remote GPU client."""
import unittest

from hypercore.remote_gpu import RemoteGPUClient, RemoteGPUError


class RemoteGPUClientTests(unittest.TestCase):
    def test_requires_endpoint(self):
        with self.assertRaisesRegex(RemoteGPUError, "URL"):
            RemoteGPUClient(endpoint="", token="token")

    def test_requires_https(self):
        with self.assertRaisesRegex(RemoteGPUError, "HTTPS"):
            RemoteGPUClient("http://worker.example", "token")

    def test_requires_token(self):
        with self.assertRaisesRegex(RemoteGPUError, "TOKEN"):
            RemoteGPUClient("https://worker.example", "")


if __name__ == "__main__":
    unittest.main()
