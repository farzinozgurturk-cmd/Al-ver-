"""Command-line entry point for Al ver HyperCore."""
from __future__ import annotations

import argparse
import json
import os
import time
import tempfile
from dataclasses import asdict
from pathlib import Path

from .runtime import HyperCore, inspect_resources
from .hypercompute import HyperCompute, host_summary
from .scheduling import recommend_worker_count


def _sum_squares(bounds: tuple[int, int]) -> int:
    start, stop = bounds
    return sum(value * value for value in range(start, stop))


def main() -> int:
    parser = argparse.ArgumentParser(prog="alver-hypercore")
    sub = parser.add_subparsers(dest="command", required=True)
    status = sub.add_parser("status", help="show local CPU, RAM and disk estimates")
    sub.add_parser("hypercompute-status", help="show HyperCompute backend and accelerator capabilities")
    status.add_argument("--storage-dir", type=Path, default=None)
    bench = sub.add_parser("benchmark", help="run a bounded local CPU benchmark")
    bench.add_argument("--items", type=int, default=1_000_000)
    bench.add_argument("--workers", type=int, default=min(os.cpu_count() or 1, 4))
    recommend = sub.add_parser("recommend", help="recommend a conservative local worker count")
    recommend.add_argument("--max-workers", type=int, default=None)
    recommend.add_argument("--memory-per-worker-mib", type=int, default=256)
    recommend.add_argument("--reserve-memory-mib", type=int, default=512)
    doctor = sub.add_parser("doctor", help="run safe local HyperCore self-checks")
    doctor.add_argument("--workers", type=int, default=min(os.cpu_count() or 1, 2))
    args = parser.parse_args()

    if args.command == "hypercompute-status":
        with HyperCompute() as compute:
            report = compute.status()
            report["host"] = host_summary()
            print(json.dumps(report, indent=2))
        return 0

    if args.command == "status":
        print(json.dumps(asdict(inspect_resources(args.storage_dir)), indent=2))
        return 0

    if args.command == "recommend":
        if ((args.max_workers is not None and args.max_workers < 1)
                or args.memory_per_worker_mib < 1 or args.reserve_memory_mib < 0):
            parser.error("memory limits must be positive (reserve may be zero)")
        resources = inspect_resources()
        workers = recommend_worker_count(
            max_workers=args.max_workers,
            memory_per_worker_bytes=args.memory_per_worker_mib * 1024 * 1024,
            reserve_memory_bytes=args.reserve_memory_mib * 1024 * 1024,
            snapshot=resources,
        )
        print(json.dumps({
            "recommended_workers": workers,
            "memory_per_worker_bytes": args.memory_per_worker_mib * 1024 * 1024,
            "reserve_memory_bytes": args.reserve_memory_mib * 1024 * 1024,
            "resources": asdict(resources),
            "note": "Recommendation only; it does not reserve RAM or guarantee available capacity.",
        }, indent=2))
        return 0

    if args.command == "doctor":
        if args.workers < 1:
            parser.error("--workers must be at least 1")
        payload = bytes(range(256)) * 1024
        try:
            with tempfile.TemporaryDirectory(prefix="alver-hypercore-doctor-") as tmp:
                root = Path(tmp)
                source = root / "probe.bin"
                restored = root / "restored.bin"
                source.write_bytes(payload)
                with HyperCore(max_workers=args.workers, ram_budget_bytes=1024,
                               max_spill_bytes=8 * 1024 * 1024,
                               storage_dir=root / "store") as core:
                    core.put("ram-probe", b"ram-ok")
                    ram_ok = core.get("ram-probe") == b"ram-ok"
                    spill_payload = os.urandom(4096)
                    core.put("spill-probe", spill_payload)
                    spill_ok = core.get("spill-probe") == spill_payload
                    thread_ok = core.submit(sum, [1, 2, 3]).result(timeout=10) == 6
                    cpu_ok = core.submit_cpu(_sum_squares, (0, 100)).result(timeout=20) == 328350
                    core.store_file("file-probe", source, chunk_size=4096)
                    restored_size = core.restore_file("file-probe", restored)
                    stream_ok = restored_size == len(payload) and restored.read_bytes() == payload
                    checks = {
                        "ram_tier": ram_ok,
                        "disk_spill": spill_ok,
                        "thread_scheduler": thread_ok,
                        "cpu_process_pool": cpu_ok,
                        "streaming_storage_restore": stream_ok,
                    }
                    report = {"ok": all(checks.values()), "checks": checks,
                              "resources": core.resources()}
            print(json.dumps(report, indent=2))
            return 0 if report["ok"] else 1
        except Exception as exc:
            print(json.dumps({"ok": False, "error": f"{type(exc).__name__}: {exc}"}, indent=2))
            return 1

    if args.items < 1 or args.items > 100_000_000:
        parser.error("--items must be between 1 and 100000000")
    if args.workers < 1:
        parser.error("--workers must be at least 1")
    count = min(args.workers, os.cpu_count() or 1)
    width = (args.items + count - 1) // count
    chunks = [(start, min(start + width, args.items))
              for start in range(0, args.items, width)]
    serial_started = time.perf_counter()
    serial_result = _sum_squares((0, args.items))
    serial_elapsed = time.perf_counter() - serial_started
    parallel_started = time.perf_counter()
    with HyperCore(max_workers=count, ram_budget_bytes=0, max_spill_bytes=0) as core:
        futures = [core.submit_cpu(_sum_squares, bounds) for bounds in chunks]
        result = sum(future.result() for future in futures)
        parallel_elapsed = time.perf_counter() - parallel_started
        if result != serial_result:
            raise RuntimeError("parallel benchmark result did not match serial baseline")
        print(json.dumps({
            "items": args.items,
            "workers": core.max_workers,
            "sum_of_squares": result,
            "serial_elapsed_seconds": round(serial_elapsed, 6),
            "parallel_elapsed_seconds": round(parallel_elapsed, 6),
            "elapsed_seconds": round(parallel_elapsed, 6),
            "speedup_ratio": round(serial_elapsed / parallel_elapsed, 3)
                if parallel_elapsed else None,
            "resources": core.resources(),
        }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
