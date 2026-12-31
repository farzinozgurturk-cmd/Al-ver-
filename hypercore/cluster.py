"""Distributed multi-accelerator planning for Al ver HyperCompute.

This module plans a real multi-node GPU job from health-checked worker
capabilities. It does not claim that VRAM is pooled into one address space:
model/tensor parallelism must be implemented by the workload and runtime.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Iterable


@dataclass(frozen=True)
class GPUWorker:
    worker_id: str
    provider: str
    accelerator: str
    memory_bytes: int
    device_count: int = 1
    ready: bool = True
    supports_nccl: bool = False
    endpoint: str | None = None

    def __post_init__(self) -> None:
        if not self.worker_id or not self.provider or not self.accelerator:
            raise ValueError("worker identity, provider and accelerator are required")
        if self.memory_bytes < 0 or self.device_count < 1:
            raise ValueError("invalid GPU memory or device count")


@dataclass(frozen=True)
class ClusterPlan:
    workers: tuple[str, ...]
    accelerators: tuple[str, ...]
    gpu_count: int
    aggregate_vram_bytes: int
    parallelism: str
    world_size: int
    backend: str
    requires_model_parallel: bool


class HyperComputeCluster:
    """Capability-aware cluster planner; only ready, verified workers count."""

    def __init__(self, workers: Iterable[GPUWorker] = ()):
        self._workers: dict[str, GPUWorker] = {}
        for worker in workers:
            self.register(worker)

    def register(self, worker: GPUWorker) -> None:
        self._workers[worker.worker_id] = worker

    def remove(self, worker_id: str) -> None:
        self._workers.pop(worker_id, None)

    def inventory(self) -> dict:
        ready = [w for w in self._workers.values() if w.ready]
        return {
            "engine": "Al ver HyperCompute Cluster",
            "ready_workers": len(ready),
            "gpu_count": sum(w.device_count for w in ready),
            "aggregate_vram_bytes": sum(w.memory_bytes * w.device_count for w in ready),
            "workers": [asdict(w) for w in ready],
            "note": "Aggregate VRAM is capacity accounting, not a single pooled memory space.",
        }

    def plan(self, *, min_gpus: int = 1, parallelism: str = "data") -> ClusterPlan:
        if parallelism not in {"data", "tensor", "pipeline"}:
            raise ValueError("parallelism must be data, tensor, or pipeline")
        ready = sorted(
            (w for w in self._workers.values() if w.ready),
            key=lambda w: (w.memory_bytes, w.device_count),
            reverse=True,
        )
        count = sum(w.device_count for w in ready)
        if min_gpus < 1 or count < min_gpus:
            raise RuntimeError(f"GPU capacity insufficient: requested {min_gpus}, ready {count}")
        selected: list[GPUWorker] = []
        remaining = min_gpus
        for worker in ready:
            if remaining <= 0:
                break
            take = min(worker.device_count, remaining)
            # A worker is scheduled as a whole node; world size is bounded below.
            selected.append(worker)
            remaining -= take
        world_size = min_gpus
        if parallelism in {"tensor", "pipeline"} and len(selected) > 1:
            if not all(w.supports_nccl for w in selected):
                raise RuntimeError("Multi-node tensor/pipeline parallelism requires NCCL-capable workers")
        return ClusterPlan(
            workers=tuple(w.worker_id for w in selected),
            accelerators=tuple(w.accelerator for w in selected),
            gpu_count=min_gpus,
            aggregate_vram_bytes=sum(w.memory_bytes * w.device_count for w in selected),
            parallelism=parallelism,
            world_size=world_size,
            backend="nccl" if all(w.supports_nccl for w in selected) else "provider-adapter-required",
            requires_model_parallel=parallelism in {"tensor", "pipeline"},
        )
