"""Al ver HyperCore: bounded local compute and memory tiering.

This module does not create physical CPU, RAM, or disk. It safely schedules
local work and stores byte payloads in RAM or compressed local spill files.
"""
from __future__ import annotations

from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import asdict, dataclass
from pathlib import Path
from threading import RLock
from collections import OrderedDict
import os
import shutil
import tempfile
import zlib
from typing import Callable, Any


@dataclass(frozen=True)
class ResourceSnapshot:
    logical_cpus: int
    available_memory_bytes: int | None
    disk_free_bytes: int


def inspect_resources(path: str | Path | None = None) -> ResourceSnapshot:
    """Return conservative local resource estimates using the Python stdlib."""
    cpus = max(1, os.cpu_count() or 1)
    available = None
    try:
        page_size = os.sysconf("SC_PAGE_SIZE")
        pages = os.sysconf("SC_AVPHYS_PAGES")
        available = int(page_size * pages)
    except (AttributeError, OSError, ValueError):
        pass
    target = Path(path) if path else Path(tempfile.gettempdir())
    target.mkdir(parents=True, exist_ok=True)
    return ResourceSnapshot(cpus, available, shutil.disk_usage(target).free)


class HyperCore:
    """Local task scheduler plus RAM/compressed-disk byte store.

    max_workers is capped by detected logical CPUs. Spill storage is bounded
    by max_spill_bytes and never writes outside the configured directory.
    """

    def __init__(
        self,
        *,
        max_workers: int | None = None,
        ram_budget_bytes: int = 128 * 1024 * 1024,
        max_spill_bytes: int = 2 * 1024 * 1024 * 1024,
        storage_dir: str | Path | None = None,
    ) -> None:
        if ram_budget_bytes < 0 or max_spill_bytes < 0:
            raise ValueError("memory and spill budgets must be non-negative")
        self.storage_dir = Path(storage_dir or (Path(tempfile.gettempdir()) / "alver-hypercore"))
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        detected = inspect_resources(self.storage_dir).logical_cpus
        workers = detected if max_workers is None else max_workers
        if workers < 1:
            raise ValueError("max_workers must be at least 1")
        self.max_workers = min(workers, detected)
        self.ram_budget_bytes = ram_budget_bytes
        self.max_spill_bytes = max_spill_bytes
        self._pool = ThreadPoolExecutor(max_workers=self.max_workers, thread_name_prefix="alver")
        self._lock = RLock()
        self._ram: OrderedDict[str, bytes] = OrderedDict()
        self._spill: dict[str, tuple[Path, int]] = {}
        self._ram_used = 0
        self._spill_used = 0
        self._closed = False

    def resources(self) -> dict[str, Any]:
        snapshot = asdict(inspect_resources(self.storage_dir))
        snapshot.update({
            "worker_limit": self.max_workers,
            "ram_budget_bytes": self.ram_budget_bytes,
            "ram_used_bytes": self._ram_used,
            "spill_budget_bytes": self.max_spill_bytes,
            "spill_used_bytes": self._spill_used,
            "spill_directory": str(self.storage_dir),
        })
        return snapshot

    def submit(self, fn: Callable[..., Any], /, *args: Any, **kwargs: Any) -> Future:
        if self._closed:
            raise RuntimeError("HyperCore is closed")
        return self._pool.submit(fn, *args, **kwargs)

    def put(self, key: str, data: bytes) -> str:
        if not key or not isinstance(data, bytes):
            raise TypeError("key must be non-empty and data must be bytes")
        packed = zlib.compress(data, level=3)
        with self._lock:
            self._remove_unlocked(key)
            if len(data) <= self.ram_budget_bytes - self._ram_used:
                self._ram[key] = packed
                self._ram_used += len(data)
                return "ram"
            if len(packed) > self.max_spill_bytes - self._spill_used:
                raise MemoryError("HyperCore RAM and configured spill budgets are full")
            safe_name = f"{zlib.crc32(key.encode('utf-8')):08x}.blob"
            target = self.storage_dir / safe_name
            temp = target.with_suffix(".tmp")
            temp.write_bytes(packed)
            temp.replace(target)
            self._spill[key] = (target, len(packed))
            self._spill_used += len(packed)
            return "spill"

    def get(self, key: str) -> bytes:
        with self._lock:
            if key in self._ram:
                packed = self._ram.pop(key)
                self._ram[key] = packed
                return zlib.decompress(packed)
            entry = self._spill.get(key)
            if entry is None:
                raise KeyError(key)
            return zlib.decompress(entry[0].read_bytes())

    def delete(self, key: str) -> bool:
        with self._lock:
            return self._remove_unlocked(key)

    def _remove_unlocked(self, key: str) -> bool:
        packed = self._ram.pop(key, None)
        if packed is not None:
            self._ram_used -= len(zlib.decompress(packed))
            return True
        entry = self._spill.pop(key, None)
        if entry is not None:
            self._spill_used -= entry[1]
            entry[0].unlink(missing_ok=True)
            return True
        return False

    def close(self, *, delete_spill_files: bool = True) -> None:
        if self._closed:
            return
        self._pool.shutdown(wait=True, cancel_futures=False)
        if delete_spill_files:
            with self._lock:
                for path, _ in self._spill.values():
                    path.unlink(missing_ok=True)
                self._spill.clear()
                self._spill_used = 0
        self._closed = True

    def __enter__(self) -> "HyperCore":
        return self

    def __exit__(self, *_: object) -> None:
        self.close()
