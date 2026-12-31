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
