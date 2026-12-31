"""Memory-aware worker sizing and bounded ordered task submission."""
from __future__ import annotations

from collections import deque
from concurrent.futures import Future
import time
from typing import Callable, Iterable, Iterator, TypeVar

from .runtime import HyperCore, ResourceSnapshot, inspect_resources

T = TypeVar("T")
R = TypeVar("R")


def recommend_worker_count(
    *,
    max_workers: int | None = None,
    memory_per_worker_bytes: int = 256 * 1024 * 1024,
    reserve_memory_bytes: int = 512 * 1024 * 1024,
    snapshot: ResourceSnapshot | None = None,
) -> int:
    """Recommend a conservative worker ceiling from CPU and available RAM.

    If the OS cannot report available RAM, only the CPU cap is applied.
    This is guidance, not a reservation or guarantee of free memory.
    """
    if max_workers is not None and max_workers < 1:
        raise ValueError("max_workers must be at least 1")
    if memory_per_worker_bytes < 1 or reserve_memory_bytes < 0:
        raise ValueError("memory_per_worker_bytes must be positive and reserve must be non-negative")
    resources = snapshot or inspect_resources()
    cpu_limit = min(resources.logical_cpus, max_workers or resources.logical_cpus)
    if resources.available_memory_bytes is None:
        return max(1, cpu_limit)
    usable = max(0, resources.available_memory_bytes - reserve_memory_bytes)
    memory_limit = usable // memory_per_worker_bytes
    return max(1, min(cpu_limit, memory_limit))


def bounded_map(
    core: HyperCore,
    fn: Callable[[T], R],
    items: Iterable[T],
    *,
    max_in_flight: int | None = None,
    cpu_bound: bool = False,
) -> Iterator[R]:
    """Yield results in input order while bounding submitted-but-unconsumed work."""
    if max_in_flight is not None and max_in_flight < 1:
        raise ValueError("max_in_flight must be at least 1")
    limit = min(core.max_pending_tasks, max_in_flight or core.max_pending_tasks)
    submit = core.submit_cpu if cpu_bound else core.submit
    iterator = iter(items)
    pending: deque[Future] = deque()

    def fill() -> None:
        while len(pending) < limit:
            try:
                item = next(iterator)
            except StopIteration:
                return
            while True:
                try:
                    pending.append(submit(fn, item))
                    break
                except RuntimeError as exc:
                    if "task queue is full" not in str(exc):
                        raise
                    # Future waiters can wake just before the completion callback
                    # releases its bounded slot; retry briefly instead of failing.
                    time.sleep(0.001)

    fill()
    try:
        while pending:
            future = pending.popleft()
            result = future.result()
            fill()
            yield result
    finally:
        for future in pending:
            future.cancel()
