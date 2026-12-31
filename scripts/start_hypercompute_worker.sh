#!/usr/bin/env bash
set -euo pipefail

if [[ -z "${ALVER_REMOTE_GPU_TOKEN:-}" || ${#ALVER_REMOTE_GPU_TOKEN} -lt 32 ]]; then
  echo "Set ALVER_REMOTE_GPU_TOKEN to a secret of at least 32 characters." >&2
  exit 2
fi

python - <<'PY'
try:
    import torch
except ImportError:
    raise SystemExit("Install a CUDA/ROCm-compatible PyTorch build first.")
if not torch.cuda.is_available():
    raise SystemExit("No usable GPU detected by PyTorch; worker will not start.")
print("GPU:", torch.cuda.get_device_name(0))
print("GPU count:", torch.cuda.device_count())
print("VRAM bytes:", sum(torch.cuda.get_device_properties(i).total_memory
                         for i in range(torch.cuda.device_count())))
PY

export ALVER_GPU_WORKER_BIND="${ALVER_GPU_WORKER_BIND:-127.0.0.1}"
export ALVER_GPU_WORKER_PORT="${ALVER_GPU_WORKER_PORT:-8765}"
exec python -m hypercore.worker
