"""Al ver HyperCompute: capability-aware local, remote and clustered GPU execution."""
from __future__ import annotations

from concurrent.futures import Future
from dataclasses import asdict, dataclass
from typing import Any, Callable
import importlib.util
import os
import platform

from .runtime import HyperCore
from .remote_gpu import RemoteGPUClient, RemoteGPUError
from .cluster import GPUWorker, HyperComputeCluster


@dataclass(frozen=True)
class Accelerator:
    available: bool
    vendor: str | None = None
    name: str | None = None
    device_count: int = 0
    memory_bytes: int | None = None
    runtime: str | None = None
    reason: str | None = None
    device_index: int = 0


def detect_accelerator() -> Accelerator:
    """Conservatively detect CUDA or supported ROCm through optional PyTorch."""
    if importlib.util.find_spec("torch") is None:
        return Accelerator(False, reason="PyTorch is not installed")
    try:
        import torch
        if not torch.cuda.is_available():
            return Accelerator(False, runtime="torch", reason="No compatible accelerator is available")
        count = int(torch.cuda.device_count())
        if count < 1:
            return Accelerator(False, runtime="torch", reason="Accelerator runtime reported zero devices")
        runtime = "ROCm" if getattr(torch.version, "hip", None) else "CUDA"
        devices = [(index, torch.cuda.get_device_properties(index)) for index in range(count)]
        device_index, props = max(
            devices, key=lambda item: int(getattr(item[1], "total_memory", 0))
        )
        return Accelerator(
            True, "AMD" if runtime == "ROCm" else "NVIDIA", str(props.name), count,
            int(getattr(props, "total_memory", 0)) or None, runtime, None, device_index,
        )
    except Exception as exc:
        return Accelerator(False, runtime="torch", reason=f"Detection failed: {type(exc).__name__}")


@dataclass(frozen=True)
class ComputePlan:
    backend: str
    device: str
    accelerator: Accelerator
    gpu_required: bool
    fallback_used: bool


class HyperCompute:
    """Local HyperCore scheduler plus verified cluster and opt-in remote worker."""

    def __init__(self, core: HyperCore | None = None, *, allow_cpu_fallback: bool = True):
        self.core = core or HyperCore()
        self._owns_core = core is None
        self.allow_cpu_fallback = bool(allow_cpu_fallback)
        self.accelerator = detect_accelerator()
        self.cluster = HyperComputeCluster()
        self._remote_client: RemoteGPUClient | None = None
        self._remote_error: str | None = None
        if os.getenv("ALVER_REMOTE_GPU_ENABLED", "").lower() == "true":
            try:
                self._remote_client = RemoteGPUClient()
            except RemoteGPUError as exc:
                self._remote_error = str(exc)

    def register_gpu_worker(self, worker: GPUWorker) -> None:
        """Register a worker only after the caller has verified its health."""
        if not worker.ready:
            raise ValueError("only health-checked ready GPU workers may be registered")
        self.cluster.register(worker)

    def cluster_status(self) -> dict[str, Any]:
        return self.cluster.inventory()

    def plan_cluster(self, *, min_gpus: int = 1,
                     parallelism: str = "data") -> dict[str, Any]:
        return asdict(self.cluster.plan(min_gpus=min_gpus, parallelism=parallelism))

    def remote_status(self) -> dict[str, Any]:
        """Only a successful authenticated health check counts as available."""
        if self._remote_client is None:
            return {"configured": False, "available": False,
                    "reason": self._remote_error or "Remote GPU is not explicitly enabled"}
        try:
            status = self._remote_client.status()
            return {"configured": True, **asdict(status)}
        except RemoteGPUError as exc:
            return {"configured": True, "available": False, "reason": str(exc)}

    def submit_remote(self, task: str, inputs: dict[str, Any] | None = None) -> str:
        """Submit a named task to an explicitly enabled, healthy remote worker."""
        if self._remote_client is None:
            raise RuntimeError("Remote GPU is not enabled/configured")
        status = self._remote_client.status()
        if not status.available:
            raise RuntimeError(f"Remote GPU is not ready: {status.reason or 'health check failed'}")
        return self._remote_client.submit(task, inputs)

    def wait_remote(self, job_id: str, *, timeout: float = 1800.0) -> dict[str, Any]:
        if self._remote_client is None:
            raise RuntimeError("Remote GPU is not enabled/configured")
        return self._remote_client.wait(job_id, timeout=timeout)

    def status(self) -> dict[str, Any]:
        remote = self.remote_status()
        return {
            "engine": "Al ver HyperCompute",
            "version": 2,
            "backend": "local",
            "remote_backends_enabled": bool(remote.get("configured")),
            "remote_gpu": remote,
            "gpu_cluster": self.cluster.inventory(),
            "paid_resources_enabled": False,
            "cpu": self.core.resources(),
            "accelerator": asdict(self.accelerator),
            "policy": {
                "cpu_fallback": self.allow_cpu_fallback,
                "automatic_cloud_provisioning": False,
                "remote_execution": "explicit opt-in; named tasks only",
            },
        }

    def plan(self, *, gpu_required: bool = False,
             gpu_fn: Callable[..., Any] | None = None) -> ComputePlan:
        has_gpu_impl = callable(gpu_fn)
        usable_gpu = self.accelerator.available and has_gpu_impl
        if gpu_required and not usable_gpu:
            reason = self.accelerator.reason or "GPU callable was not supplied"
            if self.accelerator.available and not has_gpu_impl:
                reason = "GPU hardware exists but this task has no GPU implementation"
            raise RuntimeError(f"GPU-required task cannot run: {reason}")
        if usable_gpu:
            return ComputePlan("local-gpu", f"cuda:{self.accelerator.device_index}",
                               self.accelerator, gpu_required, False)
        if not self.allow_cpu_fallback:
            raise RuntimeError("No compatible GPU task path and CPU fallback is disabled")
        return ComputePlan("local-cpu", "cpu", self.accelerator, gpu_required, has_gpu_impl)

    def submit(self, fn: Callable[..., Any], /, *args: Any,
               gpu_fn: Callable[..., Any] | None = None, gpu_required: bool = False,
               cpu_bound: bool = False, **kwargs: Any) -> Future:
        """Submit local CPU work or a supplied local GPU implementation."""
        plan = self.plan(gpu_required=gpu_required, gpu_fn=gpu_fn)
        if plan.backend == "local-gpu":
            return self.core.submit(gpu_fn, *args, device=plan.device, **kwargs)
        if cpu_bound:
            return self.core.submit_cpu(fn, *args, **kwargs)
        return self.core.submit(fn, *args, **kwargs)

    def close(self) -> None:
        if self._owns_core:
            self.core.close()

    def __enter__(self) -> "HyperCompute":
        return self

    def __exit__(self, exc_type: Any, exc: Any, traceback: Any) -> None:
        self.close()


def host_summary() -> dict[str, Any]:
    return {"system": platform.system(), "machine": platform.machine(),
            "python": platform.python_version()}
