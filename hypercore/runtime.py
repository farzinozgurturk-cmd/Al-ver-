"""Al ver HyperCore: bounded local compute, memory and streaming storage.

Software can coordinate existing hardware; it cannot manufacture physical
CPU cores, RAM chips, or storage capacity.
"""
from __future__ import annotations

from concurrent.futures import Future, ProcessPoolExecutor, ThreadPoolExecutor
from dataclasses import asdict, dataclass
from pathlib import Path
from threading import BoundedSemaphore, RLock
from collections import OrderedDict
import hashlib
import json
import os
import shutil
import time
import uuid
import tempfile
import zlib
from typing import Callable, Any, Iterator


@dataclass(frozen=True)
class ResourceSnapshot:
    logical_cpus: int
    available_memory_bytes: int | None
    disk_free_bytes: int


def inspect_resources(path: str | Path | None = None) -> ResourceSnapshot:
    """Return local resource estimates using only the Python standard library."""
    cpus = max(1, os.cpu_count() or 1)
    available = None
    try:
        available = int(os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_AVPHYS_PAGES"))
    except (AttributeError, OSError, ValueError):
        pass
    target = Path(path) if path else Path(tempfile.gettempdir())
    target.mkdir(parents=True, exist_ok=True)
    return ResourceSnapshot(cpus, available, shutil.disk_usage(target).free)


class HyperCore:
    """Local scheduler with bounded RAM, compressed spill and chunked file tiers.

    Thread tasks suit I/O-bound work. submit_cpu uses separate processes for
    CPU-bound work and is opt-in. File streaming avoids loading whole datasets
    into RAM. Every configured budget is a ceiling, not extra physical capacity.
    """

    def __init__(
        self,
        *,
        max_workers: int | None = None,
        max_pending_tasks: int | None = None,
        ram_budget_bytes: int = 128 * 1024 * 1024,
        max_spill_bytes: int = 2 * 1024 * 1024 * 1024,
        storage_dir: str | Path | None = None,
    ) -> None:
        if ram_budget_bytes < 0 or max_spill_bytes < 0:
            raise ValueError("memory and spill budgets must be non-negative")
        self.storage_dir = Path(storage_dir or (Path(tempfile.gettempdir()) / "alver-hypercore"))
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        detected = inspect_resources(self.storage_dir).logical_cpus
        workers = min(detected, 4) if max_workers is None else max_workers
        if workers < 1:
            raise ValueError("max_workers must be at least 1")
        self.max_workers = min(workers, detected)
        pending_limit = self.max_workers * 4 if max_pending_tasks is None else max_pending_tasks
        if pending_limit < 1:
            raise ValueError("max_pending_tasks must be at least 1")
        self.max_pending_tasks = pending_limit
        self._task_slots = BoundedSemaphore(pending_limit)
        self._pending_tasks = 0
        self._tasks_completed = 0
        self._tasks_failed = 0
        self._queue_rejections = 0
        self._task_runtime_seconds = 0.0
        self.ram_budget_bytes = ram_budget_bytes
        self.max_spill_bytes = max_spill_bytes
        self._pool = ThreadPoolExecutor(max_workers=self.max_workers, thread_name_prefix="alver-io")
        self._cpu_pool: ProcessPoolExecutor | None = None
        self._lock = RLock()
        self._ram: OrderedDict[str, bytes] = OrderedDict()
        self._spill: dict[str, tuple[Path, int]] = {}
        self._files: dict[str, tuple[Path, int, int, tuple[str, ...]]] = {}
        self._ram_used = 0
        self._spill_used = 0
        self._manifest_path = self.storage_dir / "manifest.json"
        self._load_manifest()
        self._closed = False

    def _load_manifest(self) -> None:
        """Recover committed chunked-file entries after a process restart."""
        try:
            records = (json.loads(self._manifest_path.read_text(encoding="utf-8"))
                       if self._manifest_path.is_file() else {})
            if not isinstance(records, dict):
                raise ValueError("manifest root must be an object")
            recovered = {}
            used = 0
            for key, record in records.items():
                if not isinstance(key, str) or not isinstance(record, dict):
                    continue
                name = record.get("folder")
                hashes = record.get("sha256")
                packed = record.get("packed_bytes")
                original = record.get("original_bytes")
                if (not isinstance(name, str) or Path(name).name != name
                        or not name.endswith(".chunks") or not isinstance(hashes, list)
                        or not all(isinstance(item, str) and len(item) == 64
                                   and all(char in "0123456789abcdef" for char in item)
                                   for item in hashes)
                        or not isinstance(packed, int) or packed < 0
                        or not isinstance(original, int) or original < 0):
                    continue
                folder = self.storage_dir / name
                if folder.is_symlink() or not folder.is_dir():
                    continue
                paths = [folder / f"{index:08d}.z" for index in range(len(hashes))]
                if not all(path.is_file() and not path.is_symlink() for path in paths):
                    continue
                actual = sum(path.stat().st_size for path in paths)
                if actual != packed or used + packed > self.max_spill_bytes:
                    continue
                recovered[key] = (folder, packed, original, tuple(hashes))
                used += packed
            self._files = recovered
            self._spill_used = used
            # Remove only unreferenced chunk directories after a valid manifest
            # has been read; a corrupt manifest is retained for diagnosis.
            referenced = {entry[0].name for entry in recovered.values()}
            self._manifest_path.with_suffix(".tmp").unlink(missing_ok=True)
            for orphan in self.storage_dir.glob("*.blob"):
                if orphan.is_file() and not orphan.is_symlink():
                    orphan.unlink(missing_ok=True)
            for orphan in self.storage_dir.glob("*.chunks.tmp"):
                if orphan.is_dir() and not orphan.is_symlink():
                    shutil.rmtree(orphan, ignore_errors=True)
            for orphan in self.storage_dir.glob("*.chunks"):
                if orphan.name not in referenced and orphan.is_dir() and not orphan.is_symlink():
                    shutil.rmtree(orphan, ignore_errors=True)
        except (OSError, ValueError, TypeError, json.JSONDecodeError):
            # A damaged manifest is preserved for diagnosis; no unverified data is loaded.
            damaged = self._manifest_path.with_suffix(".corrupt")
            if not damaged.exists():
                self._manifest_path.replace(damaged)

    def _write_manifest_unlocked(self, files: dict[str, tuple[Path, int, int, tuple[str, ...]]] | None = None) -> None:
        entries = self._files if files is None else files
        records = {
            key: {
                "folder": folder.name,
                "packed_bytes": packed,
                "original_bytes": original,
                "sha256": list(hashes),
            }
            for key, (folder, packed, original, hashes) in entries.items()
        }
        temp = self._manifest_path.with_suffix(".tmp")
        with temp.open("w", encoding="utf-8") as stream:
            stream.write(json.dumps(records, sort_keys=True, separators=(",", ":")))
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp, self._manifest_path)
        # Best-effort directory sync makes the rename durable on POSIX filesystems.
        try:
            descriptor = os.open(self.storage_dir, os.O_RDONLY)
            try:
                os.fsync(descriptor)
            finally:
                os.close(descriptor)
        except OSError:
            pass

    def _ensure_open(self) -> None:
        if self._closed:
            raise RuntimeError("HyperCore is closed")

    def resources(self) -> dict[str, Any]:
        with self._lock:
            snapshot = asdict(inspect_resources(self.storage_dir))
            snapshot.update({
                "worker_limit": self.max_workers,
                "max_pending_tasks": self.max_pending_tasks,
                "pending_tasks": self._pending_tasks,
                "tasks_completed": self._tasks_completed,
                "tasks_failed": self._tasks_failed,
                "queue_rejections": self._queue_rejections,
                "task_runtime_seconds": round(self._task_runtime_seconds, 6),
                "ram_budget_bytes": self.ram_budget_bytes,
                "ram_used_bytes": self._ram_used,
                "spill_budget_bytes": self.max_spill_bytes,
                "spill_used_bytes": self._spill_used,
                "spill_directory": str(self.storage_dir),
                "cpu_process_pool_started": self._cpu_pool is not None,
                "streamed_files": len(self._files),
            })
            return snapshot

    def _submit_bounded(self, executor: Any, fn: Callable[..., Any],
                        args: tuple[Any, ...], kwargs: dict[str, Any]) -> Future:
        if not self._task_slots.acquire(blocking=False):
            self._queue_rejections += 1
            raise RuntimeError("HyperCore task queue is full")
        self._pending_tasks += 1
        started = time.perf_counter()
        try:
            future = executor.submit(fn, *args, **kwargs)
        except Exception:
            self._pending_tasks -= 1
            self._task_slots.release()
            raise
        future.add_done_callback(lambda completed: self._release_task_slot(completed, started))
        return future

    def _release_task_slot(self, future: Future, started: float) -> None:
        with self._lock:
            self._pending_tasks -= 1
            self._tasks_completed += 1
            self._task_runtime_seconds += time.perf_counter() - started
            try:
                if future.exception() is not None:
                    self._tasks_failed += 1
            except Exception:
                self._tasks_failed += 1
            self._task_slots.release()

    def submit(self, fn: Callable[..., Any], /, *args: Any, **kwargs: Any) -> Future:
        with self._lock:
            self._ensure_open()
            return self._submit_bounded(self._pool, fn, args, kwargs)

    def submit_cpu(self, fn: Callable[..., Any], /, *args: Any, **kwargs: Any) -> Future:
        """Run a picklable CPU-bound callable in a bounded local process pool."""
        with self._lock:
            self._ensure_open()
            if self._cpu_pool is None:
                self._cpu_pool = ProcessPoolExecutor(max_workers=self.max_workers)
            return self._submit_bounded(self._cpu_pool, fn, args, kwargs)

    def put(self, key: str, data: bytes) -> str:
        self._ensure_open()
        if not isinstance(key, str) or not key or not isinstance(data, bytes):
            raise TypeError("key must be non-empty and data must be bytes")
        packed = zlib.compress(data, level=3)
        with self._lock:
            self._remove_unlocked(key)
            if len(data) <= self.ram_budget_bytes - self._ram_used:
                self._ram[key] = packed
                self._ram_used += len(data)
                return "ram"
            self._check_spill_budget(len(packed))
            target = self.storage_dir / (hashlib.sha256(key.encode("utf-8")).hexdigest() + ".blob")
            temp = target.with_suffix(".tmp")
            temp.write_bytes(packed)
            temp.replace(target)
            self._spill[key] = (target, len(packed))
            self._spill_used += len(packed)
            return "spill"

    def get(self, key: str) -> bytes:
        with self._lock:
            self._ensure_open()
            if key in self._ram:
                packed = self._ram.pop(key)
                self._ram[key] = packed
                return zlib.decompress(packed)
            entry = self._spill.get(key)
            if entry is None:
                raise KeyError(key)
            return zlib.decompress(entry[0].read_bytes())

    def store_file(self, key: str, source: str | Path, *, chunk_size: int = 4 * 1024 * 1024) -> int:
        """Atomically replace a durable file using bounded, compressed chunks."""
        self._ensure_open()
        if not isinstance(key, str) or not key or not isinstance(chunk_size, int) or chunk_size < 1:
            raise ValueError("key must be non-empty and chunk_size must be a positive integer")
        source_path = Path(source)
        if not source_path.is_file():
            raise FileNotFoundError(source_path)
        with self._lock:
            old_file = self._files.get(key)
            old_spill = self._spill.get(key)
            old_ram = self._ram.get(key)
            base_used = self._spill_used
            if old_file is not None:
                base_used -= old_file[1]
            if old_spill is not None:
                base_used -= old_spill[1]

            stem = hashlib.sha256(key.encode("utf-8")).hexdigest()
            folder = self.storage_dir / f"{stem}.{uuid.uuid4().hex}.chunks"
            temp_folder = folder.with_name(folder.name + ".tmp")
            temp_folder.mkdir(parents=True, exist_ok=False)
            packed_total = 0
            original_total = 0
            checksums: list[str] = []
            try:
                with source_path.open("rb") as stream:
                    index = 0
                    while True:
                        chunk = stream.read(chunk_size)
                        if not chunk:
                            break
                        packed = zlib.compress(chunk, level=3)
                        checksums.append(hashlib.sha256(packed).hexdigest())
                        packed_total += len(packed)
                        original_total += len(chunk)
                        if packed_total > self.max_spill_bytes - base_used:
                            raise MemoryError("HyperCore spill budget is full")
                        if packed_total > shutil.disk_usage(self.storage_dir).free:
                            raise OSError("Insufficient free disk space for HyperCore file tier")
                        (temp_folder / f"{index:08d}.z").write_bytes(packed)
                        index += 1
                temp_folder.replace(folder)
                replacement = dict(self._files)
                replacement[key] = (folder, packed_total, original_total, tuple(checksums))
                try:
                    self._write_manifest_unlocked(replacement)
                except Exception:
                    shutil.rmtree(folder, ignore_errors=True)
                    raise
            except Exception:
                shutil.rmtree(temp_folder, ignore_errors=True)
                raise

            # Commit in-memory accounting only after the durable manifest is replaced.
            self._files = replacement
            self._spill_used = base_used + packed_total
            if old_ram is not None:
                self._ram.pop(key, None)
                self._ram_used -= len(zlib.decompress(old_ram))
            if old_spill is not None:
                self._spill.pop(key, None)
                old_spill[0].unlink(missing_ok=True)
            if old_file is not None:
                shutil.rmtree(old_file[0], ignore_errors=True)
            return original_total

    def iter_file(self, key: str) -> Iterator[bytes]:
        """Yield decompressed chunks in order; caller controls memory consumption."""
        with self._lock:
            self._ensure_open()
            entry = self._files.get(key)
            if entry is None:
                raise KeyError(key)
            folder, _, _, checksums = entry
            paths = [folder / f"{index:08d}.z" for index in range(len(checksums))]
            expected_total = entry[2]
        if not all(path.is_file() and not path.is_symlink() for path in paths):
            raise OSError("HyperCore file tier is incomplete; chunk count mismatch")
        total = 0
        for path, expected in zip(paths, checksums):
            packed = path.read_bytes()
            if hashlib.sha256(packed).hexdigest() != expected:
                raise OSError(f"HyperCore file tier checksum mismatch: {path.name}")
            chunk = zlib.decompress(packed)
            total += len(chunk)
            yield chunk
        if total != expected_total:
            raise OSError("HyperCore file tier original size mismatch")

    def restore_file(self, key: str, destination: str | Path) -> int:
        """Restore a streamed file atomically without buffering it all in RAM."""
        self._ensure_open()
        target = Path(destination)
        target.parent.mkdir(parents=True, exist_ok=True)
        try:
            target.resolve().relative_to(self.storage_dir.resolve())
        except ValueError:
            pass
        else:
            raise ValueError("restore destination must be outside HyperCore storage")
        descriptor, temporary_name = tempfile.mkstemp(
            prefix=f".{target.name}.", suffix=".tmp", dir=target.parent
        )
        temporary = Path(temporary_name)
        total = 0
        try:
            with os.fdopen(descriptor, "wb") as stream:
                for chunk in self.iter_file(key):
                    stream.write(chunk)
                    total += len(chunk)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, target)
            return total
        except Exception:
            temporary.unlink(missing_ok=True)
            raise

    def delete(self, key: str) -> bool:
        with self._lock:
            return self._remove_unlocked(key)

    def _check_spill_budget(self, amount: int) -> None:
        if amount > self.max_spill_bytes - self._spill_used:
            raise MemoryError("HyperCore configured spill budget is full")
        if amount > shutil.disk_usage(self.storage_dir).free:
            raise OSError("Insufficient free disk space for HyperCore spill")

    def _remove_unlocked(self, key: str) -> bool:
        removed = False
        packed = self._ram.pop(key, None)
        if packed is not None:
            self._ram_used -= len(zlib.decompress(packed))
            removed = True
        entry = self._spill.pop(key, None)
        if entry is not None:
            self._spill_used -= entry[1]
            entry[0].unlink(missing_ok=True)
            removed = True
        file_entry = self._files.pop(key, None)
        if file_entry is not None:
            self._spill_used -= file_entry[1]
            shutil.rmtree(file_entry[0], ignore_errors=True)
            removed = True
        if removed and hasattr(self, "_manifest_path"):
            self._write_manifest_unlocked()
        return removed

    def close(self, *, delete_spill_files: bool = False) -> None:
        with self._lock:
            if self._closed:
                return
            self._closed = True
        self._pool.shutdown(wait=True, cancel_futures=False)
        if self._cpu_pool is not None:
            self._cpu_pool.shutdown(wait=True, cancel_futures=False)
        with self._lock:
            # One-off put() spill blobs are temporary; chunked files are durable
            # unless the caller explicitly requests full spill cleanup.
            for path, size in self._spill.values():
                path.unlink(missing_ok=True)
                self._spill_used -= size
            self._spill.clear()
            if delete_spill_files:
                for path, _, _, _ in self._files.values():
                    shutil.rmtree(path, ignore_errors=True)
                self._files.clear()
                self._spill_used = 0
                self._write_manifest_unlocked()

    def __enter__(self) -> "HyperCore":
        self._ensure_open()
        return self

    def __exit__(self, *_: object) -> None:
        self.close()
