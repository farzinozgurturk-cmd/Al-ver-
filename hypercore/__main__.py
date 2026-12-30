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
    started = time.perf_counter()
    with HyperCore(max_workers=count, ram_budget_bytes=0, max_spill_bytes=0) as core:
        futures = [core.submit_cpu(_sum_squares, bounds) for bounds in chunks]
        result = sum(future.result() for future in futures)
        elapsed = time.perf_counter() - started
        print(json.dumps({
            "items": args.items,
            "workers": core.max_workers,
            "sum_of_squares": result,
            "elapsed_seconds": round(elapsed, 6),
            "resources": core.resources(),
        }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
