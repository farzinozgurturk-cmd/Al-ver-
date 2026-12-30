# Al ver HyperCore — local runtime foundation

HyperCore is a local software layer for better use of the hardware already
available on the machine. It is not a hardware replacement and cannot create
physical CPU cores, RAM chips, or disk capacity.

## Current foundation

- Detects logical CPU count, best-effort available RAM, and free disk space.
- Schedules independent Python callables on a bounded local thread pool.
- Stores byte payloads in a compressed RAM tier, then in a bounded local
  compressed spill tier when the RAM budget is full.
- Exposes resource and budget telemetry.
- Uses only the Python standard library; no cloud, hosted server, paid API,
  telemetry upload, or external runtime is required.

## Limits

Disk spill is much slower than RAM. Compression costs CPU and may not reduce
already-compressed data. Thread scheduling improves throughput for I/O-bound
work; CPU-bound Python work may remain constrained by the interpreter and
physical CPU. The spill budget is a configured ceiling, not newly created
storage. Real capacity and speed remain bounded by the device.

## Quick start

```python
from hypercore.runtime import HyperCore

with HyperCore(ram_budget_bytes=64 * 1024 * 1024,
               max_spill_bytes=1024 * 1024 * 1024) as core:
    tier = core.put("dataset:sample", b"sample payload")
    restored = core.get("dataset:sample")
    result = core.submit(sum, [1, 2, 3]).result()
    print(tier, restored, result, core.resources())
```

Run tests with:

```sh
python -m unittest discover -s hypercore -p 'test_*.py'
```

## Next engineering stages

1. Add workload profiling and adaptive scheduling.
2. Add chunked file-backed datasets and streaming APIs (avoid loading whole
   datasets into RAM).
3. Add optional process-based execution for CPU-heavy native/Python workloads.
4. Add crash-safe metadata, quotas, integrity checks, and recovery.
5. Benchmark on the target device before enabling automatic tuning.

All resource-intensive features must remain opt-in and respect explicit local
CPU, RAM, disk, and thermal limits.
