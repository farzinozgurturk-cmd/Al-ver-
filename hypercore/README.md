# Al ver HyperCore — local compute foundation

HyperCore is a local software layer for better use of hardware already present
on the device. It cannot manufacture physical CPU cores, RAM chips, or storage.

## Implemented

- Local CPU/RAM/free-disk telemetry.
- Bounded thread scheduling for I/O-oriented work.
- Opt-in process-pool execution for CPU-heavy, picklable functions.
- Compressed RAM tier and bounded compressed disk spill.
- Chunked compressed file storage and streaming reads for datasets larger than RAM.
- Explicit memory and disk budgets, temporary-file cleanup, and unit tests.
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

Run a bounded CPU benchmark:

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
`iter_file(key)` incrementally instead of loading the entire dataset into RAM.

## Next stages

- Adaptive scheduling from measured workload and thermal signals.
- Persistent metadata, checksums, crash recovery, and quota management.
- Native/vectorized compute backends where available.
- A desktop control panel and benchmark suite on actual target devices.

All automatic tuning must respect explicit CPU, RAM, disk, and thermal limits.
