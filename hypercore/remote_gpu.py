"""Authenticated client for an Al ver remote-GPU worker.

This module does not provision infrastructure. It connects only to a worker
that has already been deployed by an approved cloud-GPU provider.
"""
from __future__ import annotations

from dataclasses import dataclass
import json
import os
import time
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class RemoteGPUError(RuntimeError):
    """Remote worker is unavailable or rejected a request."""


@dataclass(frozen=True)
class RemoteGPUStatus:
    available: bool
    provider: str
    accelerator: str | None
    memory_bytes: int | None
    reason: str | None = None


class RemoteGPUClient:
    """Small stdlib-only client for the Al ver remote worker HTTP contract."""

    def __init__(self, endpoint: str | None = None, token: str | None = None,
                 *, timeout: float = 20.0):
        self.endpoint = (endpoint or os.getenv("ALVER_REMOTE_GPU_URL", "")).rstrip("/")
        self.token = token or os.getenv("ALVER_REMOTE_GPU_TOKEN", "")
        self.timeout = float(timeout)
        if not self.endpoint:
            raise RemoteGPUError("ALVER_REMOTE_GPU_URL is not configured")
        if not self.token:
            raise RemoteGPUError("ALVER_REMOTE_GPU_TOKEN is not configured")
        if not self.endpoint.startswith("https://"):
            raise RemoteGPUError("Remote GPU endpoint must use HTTPS")

    def _request(self, method: str, path: str,
                 payload: dict[str, Any] | None = None) -> dict[str, Any]:
        body = None if payload is None else json.dumps(payload).encode("utf-8")
        request = Request(
            self.endpoint + path, data=body, method=method,
            headers={"Authorization": f"Bearer {self.token}",
                     "Accept": "application/json",
                     "Content-Type": "application/json"},
        )
        try:
            with urlopen(request, timeout=self.timeout) as response:
                result = json.loads(response.read().decode("utf-8"))
        except (HTTPError, URLError, TimeoutError, ValueError) as exc:
            raise RemoteGPUError(f"Remote GPU request failed: {type(exc).__name__}") from exc
        if not isinstance(result, dict):
            raise RemoteGPUError("Remote GPU returned an invalid response")
        return result

    def status(self) -> RemoteGPUStatus:
        data = self._request("GET", "/v1/health")
        gpu = data.get("accelerator") or {}
        available = bool(data.get("ready") and gpu.get("available"))
        return RemoteGPUStatus(
            available=available,
            provider=str(data.get("provider", "unknown")),
            accelerator=gpu.get("name"),
            memory_bytes=gpu.get("memory_bytes"),
            reason=None if available else str(data.get("reason", "No usable GPU reported")),
        )

    def submit(self, task: str, inputs: dict[str, Any] | None = None) -> str:
        """Submit a named allow-listed task; arbitrary shell execution is not supported."""
        if not task or len(task) > 100:
            raise ValueError("task must be a non-empty name of at most 100 characters")
        data = self._request("POST", "/v1/jobs", {
            "task": task, "inputs": inputs or {},
            "require_gpu": True, "client": "al-ver-hypercompute",
        })
        job_id = data.get("job_id")
        if not isinstance(job_id, str) or not job_id:
            raise RemoteGPUError("Remote GPU did not return a job_id")
        return job_id

    def result(self, job_id: str) -> dict[str, Any]:
        if not job_id or "/" in job_id:
            raise ValueError("invalid job_id")
        return self._request("GET", f"/v1/jobs/{job_id}")

    def wait(self, job_id: str, *, poll_interval: float = 2.0,
             timeout: float = 1800.0) -> dict[str, Any]:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            data = self.result(job_id)
            state = data.get("status")
            if state == "completed":
                return data
            if state in {"failed", "cancelled"}:
                raise RemoteGPUError(f"Remote GPU job {state}: {data.get('error', 'no details')}")
            time.sleep(max(0.2, poll_interval))
        raise RemoteGPUError(f"Remote GPU job timed out: {job_id}")
