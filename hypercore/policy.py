"""Runtime policy that prevents accidental Kaggle execution."""
from __future__ import annotations

import os
from collections.abc import Mapping


def enforce_compute_policy(environ: Mapping[str, str] | None = None) -> str:
    """Require HyperCompute and reject execution inside a Kaggle notebook."""
    env = os.environ if environ is None else environ
    backend = str(env.get("ALVER_COMPUTE_BACKEND", "hypercompute")).strip().lower()
    if backend != "hypercompute":
        raise RuntimeError(
            f"Unsupported compute backend {backend!r}; Al ver requires HyperCompute."
        )
    if env.get("KAGGLE_KERNEL_RUN_TYPE") or env.get("KAGGLE_URL_BASE"):
        raise RuntimeError(
            "Kaggle execution is temporarily disabled. Run Al ver on a local HyperCompute host."
        )
    return "hypercompute"
