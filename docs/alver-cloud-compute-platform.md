# Al ver Cloud Compute Platform — control-plane foundation

**Status:** implementation foundation added; no cloud GPU is currently allocated.

## Product direction

Al ver is being developed as its own compute control plane, not as a thin wrapper around Kaggle, Lightning AI, or Hugging Face. The design combines the useful public product patterns observed in those systems:

- Persistent workspaces and environment snapshots (Lightning AI Studio pattern).
- On-demand GPU leases, fair queues, and release-on-idle (Hugging Face ZeroGPU pattern).
- Notebook/job execution and reproducible runtime images (Kaggle pattern).
- Al ver-specific additions: provider-neutral scheduling, explicit budget gates, authenticated workers, checkpoint/retry orchestration, multi-provider inventory, and a single HyperCompute API.

This is an independent implementation. It does not copy proprietary source code or private internals.

## Implemented in this change

- `hypercore/cloud_control_plane.py`: provider-neutral provider contract, GPU offer filtering, free-first scheduling, explicit paid-resource policy, GPU lease state machine, health gate, and termination.
- `hypercore/test_cloud_control_plane.py`: tests for no fabricated capacity, free-only default, paid budget gating, health-gated readiness, and teardown.
- The existing `hypercore/worker.py`, `remote_gpu.py`, `cluster.py`, and `distributed.py` remain the worker, authenticated transport, cluster inventory/planner, and distributed-runtime foundations.

## Required next components

1. Concrete provider adapters using official APIs and the user's authorized account connection.
2. Persistent object storage and checkpoint manifests.
3. Job queue with durable state, retry policy, cancellation, and idempotency.
4. Workspace/container image builder and reproducible environment snapshots.
5. GPU scheduler with queue fairness, quotas, preemption, idle shutdown, and budget alarms.
6. Control API and dashboard for jobs, workers, storage, usage, and audit history.
7. Real multi-node NCCL test suite and workload benchmarks.

## Critical execution boundary

The control plane cannot manufacture GPU hardware. A provider adapter must obtain an actual GPU allocation from a data-center operator. This branch intentionally includes no fake provider, simulated hardware advertised as real, cloud credentials, paid provisioning, or deployment action.

By default, paid offers are excluded twice: `allow_paid=False` on the control plane and `max_hourly_cost=0` on a request. A concrete provider connection is still required before a lease can exist.

## Acceptance criteria for a real GPU release

- Provider confirms a real resource ID and running state.
- Al ver worker is deployed behind private HTTPS.
- Authenticated health check reports exact GPU model, VRAM, driver/runtime, and worker version.
- A real GPU benchmark completes and results are recorded.
- Checkpoint/restart and termination are tested.
- No charge can occur without explicit paid-resource authorization.
