# Al ver HyperCompute — Architecture Upgrade

Status: architecture specification and implementation roadmap. This document does not claim that additional physical GPU capacity has been provisioned.

## Objective

Evolve the existing HyperCore into Al ver's hardware-agnostic compute control plane. HyperCompute coordinates available local or explicitly connected compute resources; it does not create GPU capacity in software. Kaggle and Colab remain optional execution backends during migration, not mandatory dependencies.

## Design principles

- Free-first: use existing and genuinely free resources first. No paid GPU, hosted service, subscription, deployment, or cloud resource may be enabled without explicit user approval.
- No always-on rented server. Railway remains disabled. GratisVPS remains excluded.
- GitHub remains the source of truth and audit trail.
- Kaggle is the current primary temporary compute backend and Colab the fallback until a verified replacement is operational.
- Reuse the existing HyperCore bounded scheduler, memory-aware worker sizing, spill/storage integrity, and SILO pipeline; avoid a parallel competing runtime.
- Research-only by default. No live trading or exchange order execution.

## Target architecture

1. **HyperCompute control plane**
   - Detect available CPU, RAM, disk, accelerator type, memory, and runtime limits.
   - Maintain a capability registry for each explicitly configured backend.
   - Select a backend based on workload requirements, availability, estimated runtime, and user cost policy.
   - Expose health, queue, utilization, failure, and execution telemetry.

2. **Execution adapters**
   - Local CPU adapter using HyperCore.
   - Optional accelerator adapter for CUDA-compatible GPU workloads where a GPU is actually available.
   - Kaggle notebook adapter and Colab notebook adapter as temporary, user-controlled backends.
   - Future adapters may be added only after their access method, pricing, quotas, security, and lifecycle are verified. No credentials are stored in Git.

3. **Workload scheduler**
   - Classify tasks as I/O-bound, CPU-bound, GPU-bound, or memory-bound.
   - Use bounded queues, back-pressure, deadlines, cancellation, retries with limits, and idempotent task IDs.
   - Route only compatible tasks to accelerators; do not assume multi-GPU availability.
   - Keep deterministic CPU fallback for supported tasks.

4. **Model execution**
   - Kronos remains an optional forecasting model, not the compute platform.
   - Load models once per runtime where practical; cache verified artifacts; record model/version/hash and inference status.
   - Batch inference only when it improves measured throughput without violating memory limits.
   - SILO specialist agents consume normalized, timestamped outputs with provenance and uncertainty.

5. **Storage and observability**
   - Persist compact run manifests and outputs to the selected runtime's artifact directory.
   - Record backend, hardware, software versions, input candle range, model version, latency, resource peak, errors, and output hashes.
   - Never label an unexecuted or failed forecast as successful.
   - Temporary Kaggle/Colab storage must be exported by the user or a separately approved persistence mechanism.

## 100x performance target

"100x Kaggle" is a benchmark goal, not a promise. Compare against a recorded Kaggle baseline using the same model, input data, precision, batch size, and output contract. Report:
- end-to-end wall-clock latency;
- candles/rows processed per second;
- model inference throughput;
- peak accelerator and host memory;
- cost per successful run (including zero-cost quota limits);
- forecast quality metrics separately from raw compute speed.

A 100x gain may require substantially more physical GPU capacity or a more efficient model/algorithm. Software scheduling alone cannot guarantee it. For the BTC three-candle workflow, measure whether model inference is actually the bottleneck before scaling hardware.

## Implementation phases

- **P0 — Inventory and baseline:** inspect existing HyperCore, Kaggle/Colab notebooks, runner and CI; add reproducible CPU/GPU capability report and benchmark manifest.
- **P1 — Control-plane contracts:** define backend, capability, task, result, and telemetry interfaces; add tests with fake backends.
- **P2 — Local execution adapter:** connect HyperCore scheduling and resource inspection to the contract; implement bounded dispatch, cancellation, retries, and structured logs.
- **P3 — Notebook adapters:** make Kaggle and Colab consume the same task and result contract; preserve the current research pipeline.
- **P4 — Accelerator optimization:** optional GPU detection, model loading/cache, batch sizing and precision checks; verify on real hardware before enabling.
- **P5 — Benchmark and promotion:** compare with Kaggle baseline; promote a backend only when tests pass and measured results support the change.

## Security and cost controls

- Secrets stay in runtime secret stores; never commit API keys, Kaggle tokens, broker credentials, or personal data.
- No outbound exchange trading actions.
- No paid resource creation or usage without explicit approval.
- Do not silently fall back to a paid backend.
- Record all backend choices and resource use in the run manifest.

## Acceptance criteria

- Existing HyperCore and SILO tests remain green.
- CPU-only execution works without Kaggle, Colab, GPU, or paid services for supported workloads.
- Backend selection is deterministic and covered by tests.
- Kaggle and Colab remain compatible until a replacement is verified.
- GPU execution is marked unavailable unless actual hardware detection succeeds.
- Benchmark reports compare like-for-like workloads and never claim 100x without measured evidence.
- Failed, partial, stale, and unexecuted forecasts are clearly distinguished.

## Current limitations

This specification does not grant this ChatGPT session interactive Kaggle/Colab access and does not provision hardware. A real accelerator benchmark requires an accessible runtime with actual GPU resources.

## High-performance GPU tier (new)

HyperCompute should support a dedicated high-performance accelerator tier instead of being limited to the small GPU configurations commonly available in free notebook sessions.

### GPU hardware targets

- Build capability-based support for high-memory data-centre accelerators, including NVIDIA H100/H200 and newer Blackwell-class GPUs (such as B200), plus AMD Instinct MI300X/MI325X where the software stack supports them.
- These are compatibility targets, not hardware currently owned, connected, reserved, or paid for by Al ver.
- Prefer a single high-memory GPU when the model fits; use multiple GPUs only when measured throughput or memory capacity justifies the communication overhead.
- Detect actual VRAM, compute capability, driver/runtime versions, interconnect (NVLink/NVSwitch or PCIe), and supported precision at startup. Never infer hardware from a provider's marketing label.

### GPU execution optimizations

- NVIDIA path: CUDA with PyTorch; use NCCL for multi-GPU collectives when available.
- AMD path: ROCm/PyTorch where supported; keep it an optional adapter rather than assuming CUDA compatibility.
- Use BF16/FP16 mixed precision when numerically validated; retain FP32 fallback for unsupported operations and accuracy-sensitive steps.
- Add memory-aware batch sizing, gradient-free inference, pinned host memory, asynchronous data transfer, and reusable model/session caches.
- For models that exceed one GPU's VRAM, support tested tensor parallelism or pipeline parallelism; select topology-aware placement and avoid multi-GPU splitting when communication makes it slower.
- Quantization (for example 8-bit or 4-bit) is an optional inference path only after forecast-quality and numerical-regression tests.
- Keep model loading, preprocessing, inference, and postprocessing timings separate so GPU acceleration targets the real bottleneck.

### GPU backend selection and safety

- Rank eligible devices by measured model throughput, usable VRAM, memory bandwidth, interconnect, runtime compatibility, availability, and total cost—not by GPU name alone.
- Add an explicit gpu_required task capability and a clear CPU fallback policy. Tasks must fail clearly if GPU is mandatory and unavailable.
- Never silently rent or activate a paid GPU. Free quota exhaustion must not trigger paid fallback.
- Store provider credentials only in the provider's secret manager; never put tokens in repository files or logs.
- Keep provider-specific adapters isolated so a future user-approved GPU source can be connected without changing SILO or the forecasting contract.

### Validation gate

Before promoting a GPU tier, run the same pinned model and dataset on the baseline and candidate hardware. Report warm-up and steady-state latency, throughput, peak VRAM, host RAM, power/cost if available, failure rate, and forecast-quality differences. A faster GPU is accepted only if end-to-end performance improves and prediction outputs remain within the defined numerical/quality tolerance. No 100x claim is permitted without a reproducible benchmark report.
