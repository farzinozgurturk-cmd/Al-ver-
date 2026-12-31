"""Command-line entry point for Al ver HyperCore."""
from __future__ import annotations

import argparse
import json
import os
import time
from dataclasses import asdict
from pathlib import Path

from .runtime import HyperCore, inspect_resources


def _sum_squares(bounds: tuple[int, int]) -> int:
    start, stop = bounds
    return sum(value * value for value in range(start, stop))


def main() -> int:
    parser = argparse.ArgumentParser(prog="alver-hypercore")
    sub = parser.add_subparsers(dest="command", required=True)
    status = sub.add_parser("status", help="show local CPU, RAM and disk estimates")
    status.add_argument("--storage-dir", type=Path, default=None)
    bench = sub.add_parser("benchmark", help="run a bounded local CPU benchmark")
    bench.add_argument("--items", type=int, default=1_000_000)
    bench.add_argument("--workers", type=int, default=min(os.cpu_count() or 1, 4))
    args = parser.parse_args()

    if args.command == "status":
        print(json.dumps(asdict(inspect_resources(args.storage_dir)), indent=2))
        return 0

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
