"""Minimal NCCL cluster connectivity check; launch with torchrun on every node."""
from __future__ import annotations

import json

from hypercore.distributed import (
    all_reduce_sum, distributed_environment, initialize_nccl, shutdown,
)


def main() -> int:
    env = distributed_environment()
    device = initialize_nccl()
    try:
        # Each rank contributes rank+1; expected sum is N*(N+1)/2.
        observed = all_reduce_sum(float(env["rank"] + 1), device)
        expected = env["world_size"] * (env["world_size"] + 1) / 2
        report = {
            "ok": observed == expected,
            "rank": env["rank"],
            "world_size": env["world_size"],
            "device": str(device),
            "all_reduce_sum": observed,
            "expected_sum": expected,
        }
        print(json.dumps(report, sort_keys=True))
        return 0 if report["ok"] else 1
    finally:
        shutdown()


if __name__ == "__main__":
    raise SystemExit(main())
