# Al ver Cloud Compute Platform — control-plane foundation

**Status:** software control-plane components are being implemented; no cloud GPU is currently allocated.

## Product direction

Al ver is being developed as its own compute control plane, not as a thin wrapper around Kaggle, Lightning AI, or Hugging Face. The implementation uses public product patterns: persistent workspaces and environment snapshots; on-demand GPU leases and release-on-idle; reproducible notebook/job execution. Al ver adds provider-neutral scheduling, explicit budget gates, authenticated workers, checkpoint/retry orchestration, multi-provider inventory, and a single HyperCompute API.

This is an independent implementation, not a copy of proprietary source code or private internals.

## Implemented

- `hypercore/cloud_control_plane.py`: provider contract, GPU offer filtering, free-first scheduling, explicit paid-resource policy, lease lifecycle, health gate, and termination.
- `hypercore/test_cloud_control_plane.py`: no-fabricated-capacity, free-only, paid-budget, health-gate, and teardown tests.
- `hypercore/job_queue.py`: transactional SQLite job journal with idempotent submission, worker-specific claims, retry limits, queued cancellation, result recording, checkpoint references, and stale-worker recovery.
- `hypercore/test_job_queue.py`: tests for idempotency, worker ownership, retries, checkpoint/result persistence, cancellation, and restart persistence.
- `hypercore/worker.py` now executes allow-listed GPU tasks through the durable queue, resumes queued jobs on restart, retries failures, enforces a bounded queue, and only reclaims jobs after their worker lease is stale.
- Existing `hypercore/remote_gpu.py`, `cluster.py`, and `distributed.py`: authenticated transport, cluster inventory/planner, and distributed-runtime foundations.

## Remaining for a hosted cloud service

1. Concrete provider adapters using official APIs and an authorized provider account.
2. Persistent object storage for checkpoint bytes and workspace files.
3. Authenticated control API and multi-tenant identity/permissions.
4. Container image builder and reproducible workspace snapshots.
5. GPU scheduler with fair queueing, quotas, preemption, idle shutdown, and budget alarms.
6. Dashboard for jobs, workers, storage, usage, and audit history.
7. Real multi-node NCCL tests and workload benchmarks.
8. Deployment to an actual hosting/provider environment.

## Execution and cost boundary

The control plane cannot manufacture GPU hardware. A provider adapter must obtain an actual GPU allocation from a data-center operator. No fake provider or simulated hardware is advertised as real. Paid offers are excluded by default through `allow_paid=False` and `max_hourly_cost=0`; no paid provisioning or service activation is authorized.

The SQLite queue is a durable local control-plane component, not yet a hosted multi-tenant service. A cloud deployment still requires a persistent database/volume, authenticated API, concrete provider adapter, and real worker endpoint.

## Acceptance criteria for a real GPU release

- Provider confirms a real resource ID and running state.
- Al ver worker is deployed behind private HTTPS.
- Authenticated health check reports exact GPU model, VRAM, driver/runtime, and worker version.
- A real GPU benchmark completes and results are recorded.
- Checkpoint/restart and termination are tested.
- No charge can occur without explicit paid-resource authorization.
