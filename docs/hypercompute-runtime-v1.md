# Al ver HyperCompute

HyperCompute is the active compute engine built on HyperCore. Kaggle is temporarily disabled. Colab is inactive. Railway, paid cloud compute and automatic remote provisioning remain disabled.

## Implemented

- CPU/RAM/disk telemetry through HyperCore.
- Optional CUDA and supported ROCm detection through PyTorch.
- Local CPU/GPU task planning based on actual device detection.
- Caller-supplied GPU functions receive `device="cuda:0"`.
- GPU-required tasks fail clearly when compatible hardware or a GPU implementation is missing.
- Explicit CPU fallback policy and structured status output.
- Bounded local scheduling and run provenance integration.
- No remote adapters, paid provisioning, or cloud fallback.

## Run and inspect

```sh
python -m hypercore hypercompute-status
python -m hypercore doctor
python -m unittest discover -s hypercore -p 'test_*.py' -v
ALVER_COMPUTE_BACKEND=hypercompute ALVER_SYMBOL=BTCUSDT ALVER_MARKET_TYPE=spot ALVER_INTERVAL=1h python services/local_runner/run_research.py
```

PyTorch is optional for CPU-only use. For GPU inference, install a PyTorch build matching the actual NVIDIA CUDA or AMD ROCm driver on the host. The status command must report the accelerator before GPU execution can be considered connected.

## GPU boundary

HyperCompute detects and uses a GPU already attached to the execution host. It cannot create physical GPU hardware or obtain remote capacity by itself. No H100/H200/B200/MI300-class device is claimed as connected unless the status report identifies that exact device. No paid service is provisioned.

## Replacement status

HyperCompute is now the sole active runtime path in the repository's local research runner; Kaggle is marked disabled and its notebook is archived. Full end-to-end replacement is only verified after a real run on the target host produces a valid SILO result and, where a compatible GPU exists, a successful Kronos CUDA/ROCm inference record.
