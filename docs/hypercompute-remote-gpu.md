# HyperCompute remote GPU worker contract

HyperCompute now includes an authenticated HTTPS client in `hypercore.remote_gpu`.
It is intentionally provider-neutral: the client does not pretend to allocate a
GPU or create a cloud account. A provider adapter/worker must implement this
contract before remote execution can be enabled.

## Required worker API

- `GET /v1/health`: return JSON with `ready: true`, a `provider` string,
  and `accelerator: {available: true, name: "...", memory_bytes: 123}`.
- `POST /v1/jobs`: accept a named, allow-listed task and JSON inputs. The
  client always sends `require_gpu: true`. Return a non-empty `job_id`.
- `GET /v1/jobs/{job_id}`: return `status` as `queued`, `running`,
  `completed`, `failed`, or `cancelled`; completed jobs include a result.

All routes must require a bearer token, use HTTPS, validate task names and
input sizes, and enforce per-job time/resource limits. Never expose a shell
or arbitrary Python execution endpoint. Worker secrets must be stored in the
provider's secret manager, not committed to Git.

## Configuration

Set `ALVER_REMOTE_GPU_URL` and `ALVER_REMOTE_GPU_TOKEN` in the runtime's
secret store. The client refuses non-HTTPS endpoints. Check `client.status()`
before submitting work; only submit GPU-capable allow-listed tasks.

## Provisioning boundary

This code is the client/protocol layer only. It does not allocate a cloud GPU.
A live provider account, authorized credentials, a deployed worker and a
successful GPU health check are still required. No paid resources are started
by this change. Kaggle remains disabled and Railway remains paused.

## Multi-GPU cluster design

`hypercore.cluster.HyperComputeCluster` tracks health-checked GPU workers and
plans data, tensor, or pipeline parallel jobs. The inventory reports aggregate
VRAM as total capacity across devices. **It is not a unified memory pool**:
tensor/pipeline workloads must use a distributed model-parallel framework,
and multi-node tensor/pipeline plans require NCCL-capable workers.

The intended scale-out topology is:

`Al ver coordinator → worker registry/health checks → GPU worker nodes → SILO/Kronos task adapters → unified run artifacts`

Data parallelism distributes independent workloads. Tensor parallelism splits
model layers/tensors across GPUs; pipeline parallelism assigns model stages to
different workers. Cross-provider networking, compatible CUDA/NCCL versions,
high-bandwidth links, model sharding and checkpoint/recovery are required for
real multi-node model execution. A cluster plan alone does not launch these
processes or guarantee linear speedup.

Target accelerators for evaluation include NVIDIA H100/H200/B200 and AMD
MI300X/MI325X, subject to provider availability and software compatibility.
Benchmark throughput, latency, memory use, cost per completed task and failure
recovery against the Kaggle baseline before claiming any multiplier.

## Distributed runtime smoke test

After GPU nodes are provisioned with compatible NVIDIA drivers, CUDA and
PyTorch/NCCL, launch the same command on all nodes with a shared reachable
master address and unique node ranks. Example for a single 4-GPU node:

```bash
torchrun --standalone --nnodes=1 --nproc-per-node=4 scripts/hypercompute_nccl_probe.py
```

For multiple nodes, configure `--nnodes`, `--node-rank`,
`--master-addr` and `--master-port` consistently across all nodes. The
probe performs an NCCL all-reduce and verifies the expected result. Do not
open the master port to the public internet; use the provider's private
network/firewall rules. This probe verifies communication only, not model
parallelism or end-to-end SILO/Kronos performance.

## Worker deployment

The executable worker is `hypercore.worker`. It supports only two bounded
tasks: `gpu_info` and `matrix_multiply` (maximum matrix dimension 2048).
It rejects requests without a GPU, a bearer token, or an allow-listed task.
It has a bounded queue and expires old completed job records.

On a GPU host, install a PyTorch build compatible with its installed driver
and CUDA/ROCm runtime. Then set secrets in the host's secret manager:

- `ALVER_REMOTE_GPU_TOKEN`: random secret, at least 32 characters.
- `ALVER_GPU_PROVIDER`: provider label for status reporting.
- Optional `ALVER_GPU_WORKERS`: bounded worker thread count (default 1).

Start the service with:

```bash
bash scripts/start_hypercompute_worker.sh
```

The worker binds to loopback by default. Put it behind a TLS reverse proxy
with request-size limits, rate limiting and an IP/private-network allowlist.
Do not expose port 8765 directly to the public internet. The worker's built-in
HTTP listener is not an HTTPS server.

On the Al ver coordinator, set `ALVER_REMOTE_GPU_ENABLED=true`,
`ALVER_REMOTE_GPU_URL=https://your-private-worker-host` and the same token
in its secret manager. HyperCompute will report the remote worker only after
an authenticated live health check. Remote jobs are submitted explicitly
through `HyperCompute.submit_remote()`; local execution remains the default.

No token belongs in Git, a notebook, a public issue, or this chat. The worker
must run on a host with a real attached GPU; this repository cannot allocate
cloud hardware or approve provider billing. A provider account and deployment
authorization are still required before remote status can become ready.
