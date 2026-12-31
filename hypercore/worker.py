"""Authenticated, bounded GPU worker for Al ver HyperCompute.

Run behind a private HTTPS reverse proxy. Only named tasks are executable;
there is deliberately no shell or arbitrary-code endpoint.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
import secrets
import threading
import time
import uuid
from typing import Any
from urllib.parse import urlparse


MAX_BODY_BYTES = 64 * 1024
MAX_JOBS = 32
MAX_MATRIX_N = 2048
JOB_TTL_SECONDS = 3600


class WorkerError(RuntimeError):
    pass


class JobStore:
    def __init__(self, workers: int = 1):
        self._pool = ThreadPoolExecutor(max_workers=max(1, min(workers, 8)))
        self._lock = threading.RLock()
        self._jobs: dict[str, dict[str, Any]] = {}

    def submit(self, task: str, inputs: dict[str, Any]) -> str:
        with self._lock:
            self._prune()
            active = sum(j["status"] in {"queued", "running"} for j in self._jobs.values())
            if active >= MAX_JOBS:
                raise WorkerError("worker queue is full")
            job_id = uuid.uuid4().hex
            self._jobs[job_id] = {
                "job_id": job_id, "task": task, "status": "queued",
                "created_at": time.time(),
            }
        self._pool.submit(self._run, job_id, task, inputs)
        return job_id

    def _run(self, job_id: str, task: str, inputs: dict[str, Any]) -> None:
        with self._lock:
            self._jobs[job_id]["status"] = "running"
        try:
            result = execute_task(task, inputs)
            with self._lock:
                self._jobs[job_id].update(status="completed", result=result)
        except Exception as exc:
            with self._lock:
                self._jobs[job_id].update(
                    status="failed",
                    error=f"{type(exc).__name__}: {str(exc)[:500]}",
                )

    def get(self, job_id: str) -> dict[str, Any] | None:
        with self._lock:
            item = self._jobs.get(job_id)
            return dict(item) if item else None

    def _prune(self) -> None:
        cutoff = time.time() - JOB_TTL_SECONDS
        for key in list(self._jobs):
            item = self._jobs[key]
            if item["status"] not in {"queued", "running"} and item["created_at"] < cutoff:
                del self._jobs[key]

    def close(self) -> None:
        self._pool.shutdown(wait=False, cancel_futures=True)


def gpu_status() -> dict[str, Any]:
    try:
        import torch
    except ImportError:
        return {"available": False, "reason": "PyTorch is not installed"}
    if not torch.cuda.is_available():
        return {"available": False, "reason": "No CUDA/ROCm GPU visible to PyTorch"}
    devices = []
    for index in range(torch.cuda.device_count()):
        props = torch.cuda.get_device_properties(index)
        devices.append({
            "index": index,
            "name": props.name,
            "memory_bytes": int(props.total_memory),
        })
    return {
        "available": bool(devices),
        "name": ", ".join(item["name"] for item in devices),
        "memory_bytes": sum(item["memory_bytes"] for item in devices),
        "devices": devices,
        "backend": "ROCm" if getattr(torch.version, "hip", None) else "CUDA",
        "nccl_available": bool(
            torch.distributed.is_available() and torch.distributed.is_nccl_available()
        ),
    }


def execute_task(task: str, inputs: dict[str, Any]) -> dict[str, Any]:
    if task == "gpu_info":
        status = gpu_status()
        if not status["available"]:
            raise WorkerError(status.get("reason", "GPU unavailable"))
        return status
    if task == "matrix_multiply":
        n = inputs.get("size", 1024)
        if isinstance(n, bool) or not isinstance(n, int) or not 1 <= n <= MAX_MATRIX_N:
            raise WorkerError(f"size must be an integer from 1 to {MAX_MATRIX_N}")
        try:
            import torch
        except ImportError as exc:
            raise WorkerError("PyTorch is not installed") from exc
        if not torch.cuda.is_available():
            raise WorkerError("GPU is not available")
        started = time.perf_counter()
        device = torch.device("cuda:0")
        a = torch.ones((n, n), device=device)
        b = torch.ones((n, n), device=device)
        c = torch.matmul(a, b)
        torch.cuda.synchronize(device)
        elapsed = time.perf_counter() - started
        return {
            "device": torch.cuda.get_device_name(0),
            "size": n,
            "result_sample": float(c[0, 0].item()),
            "elapsed_seconds": elapsed,
            "throughput_tflops_estimate": (2 * n ** 3 / elapsed / 1e12) if elapsed else None,
        }
    raise WorkerError("task is not allow-listed")


def create_handler(token: str, store: JobStore, provider: str):
    class Handler(BaseHTTPRequestHandler):
        server_version = "AlverGPUWorker/1"

        def log_message(self, fmt, *args):
            # Avoid logging authorization headers or request bodies.
            return

        def _send(self, status: int, payload: dict[str, Any]) -> None:
            data = json.dumps(payload, separators=(",", ":")).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)

        def _authorized(self) -> bool:
            supplied = self.headers.get("Authorization", "")
            expected = "Bearer " + token
            return secrets.compare_digest(supplied, expected)

        def _body(self) -> dict[str, Any]:
            raw_length = self.headers.get("Content-Length", "")
            try:
                length = int(raw_length)
            except ValueError as exc:
                raise WorkerError("invalid Content-Length") from exc
            if length < 1 or length > MAX_BODY_BYTES:
                raise WorkerError("request body size is invalid")
            try:
                value = json.loads(self.rfile.read(length))
            except (json.JSONDecodeError, UnicodeDecodeError) as exc:
                raise WorkerError("invalid JSON body") from exc
            if not isinstance(value, dict):
                raise WorkerError("JSON body must be an object")
            return value

        def do_GET(self):
            if not self._authorized():
                self._send(401, {"error": "unauthorized"})
                return
            path = urlparse(self.path).path
            if path == "/v1/health":
                gpu = gpu_status()
                self._send(200, {
                    "ready": bool(gpu["available"]),
                    "provider": provider,
                    "accelerator": gpu,
                })
                return
            if path.startswith("/v1/jobs/"):
                job_id = path.rsplit("/", 1)[-1]
                if not job_id.isalnum():
                    self._send(400, {"error": "invalid job id"})
                    return
                item = store.get(job_id)
                self._send(200 if item else 404, item or {"error": "job not found"})
                return
            self._send(404, {"error": "not found"})

        def do_POST(self):
            if not self._authorized():
                self._send(401, {"error": "unauthorized"})
                return
            if urlparse(self.path).path != "/v1/jobs":
                self._send(404, {"error": "not found"})
                return
            try:
                body = self._body()
                if body.get("require_gpu") is not True:
                    raise WorkerError("require_gpu must be true")
                task = body.get("task")
                inputs = body.get("inputs", {})
                if task not in {"gpu_info", "matrix_multiply"}:
                    raise WorkerError("task is not allow-listed")
                if not isinstance(inputs, dict):
                    raise WorkerError("inputs must be an object")
                if not gpu_status()["available"]:
                    raise WorkerError("GPU is not ready")
                job_id = store.submit(task, inputs)
                self._send(202, {"job_id": job_id, "status": "queued"})
            except WorkerError as exc:
                self._send(400, {"error": str(exc)})

    return Handler


def main() -> int:
    token = os.environ.get("ALVER_REMOTE_GPU_TOKEN", "")
    if len(token) < 32:
        raise SystemExit("ALVER_REMOTE_GPU_TOKEN must be at least 32 characters")
    host = os.environ.get("ALVER_GPU_WORKER_BIND", "127.0.0.1")
    port = int(os.environ.get("ALVER_GPU_WORKER_PORT", "8765"))
    provider = os.environ.get("ALVER_GPU_PROVIDER", "self-hosted")
    workers = int(os.environ.get("ALVER_GPU_WORKERS", "1"))
    store = JobStore(workers)
    server = ThreadingHTTPServer((host, port), create_handler(token, store, provider))
    try:
        print(f"Al ver GPU worker listening on {host}:{port}; HTTPS reverse proxy required")
        server.serve_forever()
    finally:
        server.server_close()
        store.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
