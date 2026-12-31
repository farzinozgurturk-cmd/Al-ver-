# Al ver HyperCompute

HyperCompute is the capability-aware execution controller built on HyperCore.
It manages compute already present on the host and never provisions cloud
resources or silently activates a paid provider.

## Implemented

- CPU/RAM/disk telemetry through HyperCore.
- Optional CUDA and supported ROCm detection through PyTorch.
- Local CPU/GPU task planning based on actual device detection.
- A caller-supplied GPU function receives device="cuda:0".
- GPU-required tasks fail clearly when hardware or a GPU implementation is missing.
- Explicit CPU fallback policy and structured status output.
- No remote adapters, paid provisioning, or cloud fallback.

## Run

    python -m hypercore hypercompute-status
    python -m hypercore doctor
    python -m unittest discover -s hypercore -p 'test_*.py' -v

Example:

    from hypercore import HyperCompute
    with HyperCompute() as compute:
        print(compute.status())
        result = compute.submit(my_cpu_function, item).result()

For GPU work, supply a tested function that accepts the device keyword and
set gpu_required=True when CPU execution is not valid. PyTorch is optional
for CPU-only use.

## Replacement status

This is the first executable HyperCompute core, not yet a full replacement for
Kaggle-hosted Kronos/SILO runs. The local runner still needs model execution
and artifact workflow migration to the shared task contract. Real GPU
benchmarking requires an accessible host with a GPU. Kaggle/Colab remain
compatibility backends until that migration is verified. No paid service is
provisioned or activated.
