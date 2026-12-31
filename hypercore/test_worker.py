"""Tests for the authenticated GPU worker API and bounded task surface."""
import json
import threading
import unittest
from http.server import ThreadingHTTPServer
from urllib.request import Request, urlopen
from urllib.error import HTTPError

from hypercore.worker import JobStore, create_handler


class WorkerHTTPTests(unittest.TestCase):
    def setUp(self):
        self.token = "t" * 40
        self.store = JobStore(workers=1)
        self.server = ThreadingHTTPServer(
            ("127.0.0.1", 0), create_handler(self.token, self.store, "test")
        )
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base = f"http://127.0.0.1:{self.server.server_port}"

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.store.close()
        self.thread.join(timeout=2)

    def request(self, method, path, body=None, token=None):
        data = None if body is None else json.dumps(body).encode()
        headers = {}
        if token:
            headers["Authorization"] = "Bearer " + token
        if data is not None:
            headers["Content-Type"] = "application/json"
        req = Request(self.base + path, data=data, method=method, headers=headers)
        return urlopen(req, timeout=3)

    def test_requires_bearer_token(self):
        with self.assertRaises(HTTPError) as err:
            self.request("GET", "/v1/health")
        self.assertEqual(err.exception.code, 401)

    def test_unknown_route_returns_404(self):
        with self.assertRaises(HTTPError) as err:
            self.request("GET", "/unknown", token=self.token)
        self.assertEqual(err.exception.code, 404)

    def test_health_route_has_worker_contract(self):
        with self.request("GET", "/v1/health", token=self.token) as response:
            payload = json.loads(response.read())
        self.assertEqual(payload["provider"], "test")
        self.assertIn("available", payload["accelerator"])

    def test_arbitrary_task_rejected(self):
        body = {"require_gpu": True, "task": "run_shell", "inputs": {}}
        with self.assertRaises(HTTPError) as err:
            self.request("POST", "/v1/jobs", body, self.token)
        self.assertEqual(err.exception.code, 400)


if __name__ == "__main__":
    unittest.main()
