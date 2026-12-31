"""PyTorch distributed primitives for real multi-GPU HyperCompute jobs.

Launch with torchrun after provisioning compatible GPU workers and networking.
This module never provisions hosts or starts billable instances.
"""
from __future__ import annotations

import os
from typing import Any


class DistributedGPUError(RuntimeError):
    pass


def distributed_environment() -> dict[str, Any]:
    """Read torchrun environment and validate the rank topology."""
    required = ("RANK", "WORLD_SIZE", "LOCAL_RANK", "MASTER_ADDR", "MASTER_PORT")
    missing = [key for key in required if not os.getenv(key)]
    if missing:
        raise DistributedGPUError("Missing torchrun variables: " + ", ".join(missing))
    try:
        rank = int(os.environ["RANK"])
        world_size = int(os.environ["WORLD_SIZE"])
        local_rank = int(os.environ["LOCAL_RANK"])
        port = int(os.environ["MASTER_PORT"])
    except ValueError as exc:
        raise DistributedGPUError("Invalid numeric torchrun environment") from exc
    if world_size < 1 or not 0 <= rank < world_size or local_rank < 0 or not 1 <= port <= 65535:
        raise DistributedGPUError("Invalid distributed rank or master port")
    return {
        "rank": rank, "world_size": world_size, "local_rank": local_rank,
        "master_addr": os.environ["MASTER_ADDR"], "master_port": port,
    }


def initialize_nccl() -> Any:
    """Initialize an NCCL process group and select this process's CUDA device."""
    env = distributed_environment()
    try:
        import torch
        import torch.distributed as dist
    except ImportError as exc:
        raise DistributedGPUError("PyTorch with torch.distributed is required") from exc
    if not torch.cuda.is_available():
        raise DistributedGPUError("NCCL requires a CUDA-capable GPU on every worker")
    if not dist.is_available() or not dist.is_nccl_available():
        raise DistributedGPUError("This PyTorch build does not provide NCCL")
    count = torch.cuda.device_count()
    if env["local_rank"] >= count:
        raise DistributedGPUError(
            f"LOCAL_RANK {env['local_rank']} exceeds visible GPU count {count}"
        )
    torch.cuda.set_device(env["local_rank"])
    dist.init_process_group(backend="nccl", init_method="env://")
    return torch.device("cuda", env["local_rank"])


def all_reduce_sum(value: float, device: Any) -> float:
    """Sum one scalar across all ranks; useful for validating the cluster link."""
    try:
        import torch
        import torch.distributed as dist
    except ImportError as exc:
        raise DistributedGPUError("PyTorch distributed is required") from exc
    if not dist.is_initialized():
        raise DistributedGPUError("NCCL process group has not been initialized")
    tensor = torch.tensor([value], dtype=torch.float64, device=device)
    dist.all_reduce(tensor, op=dist.ReduceOp.SUM)
    return float(tensor.item())


def shutdown() -> None:
    try:
        import torch.distributed as dist
    except ImportError:
        return
    if dist.is_available() and dist.is_initialized():
        dist.destroy_process_group()
