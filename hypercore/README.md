# Al ver HyperCore — local compute foundation

HyperCore is a local software layer for better use of hardware already present
on the device. It cannot manufacture physical CPU cores, RAM chips, or storage.

## Implemented

- Local CPU/RAM/free-disk telemetry plus task completion, failure, runtime and queue-rejection metrics.
- Bounded thread scheduling for I/O-oriented work, with backpressure that rejects excess queued tasks instead of allowing unbounded queue growth. Queue pressure and task outcomes are exposed through `resources()`.
- Opt-in process-pool execution for CPU-heavy, picklable functions.
- Memory-aware worker recommendations using available RAM, a configurable reserve, and per-worker memory estimates.
- Ordered bounded batch submission (`bounded_map`) that lazily consumes inputs and caps in-flight work, with optional local process execution.
- Compressed RAM tier and bounded compressed disk spill.
- Chunked compressed file storage and streaming reads for datasets larger than RAM.
- Explicit memory and disk budgets, temporary-file cleanup, and unit tests.
- Transactional chunked-file replacement with restart recovery, per-chunk SHA-256 integrity checks, and rollback that preserves the previous file when a replacement exceeds quota. `store_file` data survives a normal `close()`; call `close(delete_spill_files=True)` to remove it.
- No cloud compute, rented server, paid API, telemetry upload, or external runtime.

Default worker count is capped at four to avoid automatically monopolizing the
device. An explicit worker count is still capped by detected logical CPUs.
Disk spill is slower than RAM; compression consumes CPU and may not help
already-compressed data. Actual speed and capacity remain limited by the device.

## Run

Show local resources:

```sh
python -m hypercore status
```

Get a conservative worker recommendation from local CPU/RAM estimates (defaults: 256 MiB per worker and 512 MiB reserved):

```sh
python -m hypercore recommend
```

Adjust the memory assumptions when the workload needs more or less RAM:

```sh
python -m hypercore recommend --max-workers 6 --memory-per-worker-mib 512 --reserve-memory-mib 1024
```

Use `bounded_map(core, fn, items, max_in_flight=...)` to submit large iterables without creating an unbounded list of futures. Results are yielded in input order. For CPU-bound picklable functions, pass `cpu_bound=True`.

Run the local self-check suite (RAM, disk spill, thread/process execution,
and chunked storage restore):

```sh
python -m hypercore doctor
```

Run a bounded CPU benchmark. It checks the parallel result against a serial baseline and reports elapsed times and measured speedup (which may be below 1.0 when process overhead dominates):

```sh
python -m hypercore benchmark --items 1000000 --workers 4
```

Use the runtime:

```python
from hypercore import HyperCore

with HyperCore(ram_budget_bytes=64 * 1024 * 1024,
               max_spill_bytes=1024 * 1024 * 1024) as core:
    core.put("sample", b"sample payload")
    print(core.get("sample"))
    print(core.submit(sum, [1, 2, 3]).result())
```

For large files, use `store_file(key, path, chunk_size=...)` and consume
`iter_file(key)` incrementally instead of loading the entire dataset into RAM. Use
`restore_file(key, destination)` to reconstruct a file atomically; it streams to a
temporary file, verifies every chunk, and leaves an existing destination intact
if validation fails.
Chunked files are indexed in a local `manifest.json` and recovered on the next
runtime start. New versions use unique chunk directories; the manifest is committed
before the previous version is deleted, so interrupted replacements retain the
last committed version. Each compressed chunk is SHA-256 checked before decompression;
missing or modified chunks raise an error rather than silently returning data.
The manifest is local and is not uploaded or synchronized.

## Next stages

- Adaptive scheduling from measured workload and thermal signals.
- Resource-aware worker recommendations and workload profiling.
- Thermal telemetry adapters where the operating system exposes reliable signals.
- Native/vectorized compute backends where available.
- A desktop control panel and benchmark suite on actual target devices.

All automatic tuning must respect explicit CPU, RAM, disk, and thermal limits.
