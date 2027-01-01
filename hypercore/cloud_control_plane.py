"""Provider-neutral cloud GPU control plane for Al ver.

This module owns scheduling policy and lifecycle orchestration. Concrete cloud
adapters must implement CloudGPUProvider; this code never fabricates capacity
or pretends that a planned GPU is a live allocation.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Protocol, Sequence
import time
import uuid


class CloudGPUError(RuntimeError):
    """Cloud capacity or lifecycle operation failed."""


class LeaseState(str, Enum):
    REQUESTED = "requested"
    PROVISIONING = "provisioning"
    READY = "ready"
    FAILED = "failed"
    TERMINATING = "terminating"
    TERMINATED = "terminated"


@dataclass(frozen=True)
class GPUOffer:
    offer_id: str
    provider: str
    accelerator: str
    vram_gb: float
    gpu_count: int
    hourly_cost: float
    currency: str = "USD"
    region: str | None = None
    supports_pytorch: bool = True
    supports_nccl: bool = False
    persistent_disk: bool = False

    def __post_init__(self) -> None:
        if not self.offer_id or not self.provider or not self.accelerator:
            raise ValueError("offer identity and accelerator are required")
        if self.vram_gb <= 0 or self.gpu_count < 1 or self.hourly_cost < 0:
            raise ValueError("invalid GPU offer capacity or price")


@dataclass(frozen=True)
class ProvisionRequest:
    min_vram_gb: float = 16
    min_gpu_count: int = 1
    max_hourly_cost: float = 0.0
    currency: str = "USD"
    region: str | None = None
    require_pytorch: bool = True
    require_nccl: bool = False
    require_persistent_disk: bool = False

    def __post_init__(self) -> None:
        if self.min_vram_gb <= 0 or self.min_gpu_count < 1:
            raise ValueError("minimum GPU capacity must be positive")
        if self.max_hourly_cost < 0:
            raise ValueError("max_hourly_cost cannot be negative")


@dataclass
class GPULease:
    lease_id: str
    provider: str
    provider_resource_id: str
    offer: GPUOffer
    state: LeaseState
    created_at: float = field(default_factory=time.time)
    endpoint: str | None = None
    health_checked: bool = False
    failure_reason: str | None = None


class CloudGPUProvider(Protocol):
    """Implemented by a provider adapter using its official API/SDK."""

    name: str

    def list_offers(self) -> Sequence[GPUOffer]: ...
    def provision(self, offer: GPUOffer) -> str: ...
    def inspect(self, resource_id: str) -> dict: ...
    def terminate(self, resource_id: str) -> None: ...


class CloudComputeControlPlane:
    """Free-first scheduler and explicit GPU lease lifecycle manager.

    No adapter is registered by default. A lease is READY only after the
    provider reports a running resource and its Al ver worker passes health.
    """

    def __init__(self, *, allow_paid: bool = False):
        self.allow_paid = bool(allow_paid)
        self._providers: dict[str, CloudGPUProvider] = {}
        self._leases: dict[str, GPULease] = {}

    def register_provider(self, provider: CloudGPUProvider) -> None:
        if not provider.name or provider.name in self._providers:
            raise ValueError("provider name must be non-empty and unique")
        self._providers[provider.name] = provider

    def offers(self, request: ProvisionRequest) -> list[GPUOffer]:
        found: list[GPUOffer] = []
        for provider in self._providers.values():
            for offer in provider.list_offers():
                if offer.provider != provider.name:
                    continue
                if offer.vram_gb < request.min_vram_gb:
                    continue
                if offer.gpu_count < request.min_gpu_count:
                    continue
                if offer.currency != request.currency:
                    continue
                if request.region and offer.region != request.region:
                    continue
                if request.require_pytorch and not offer.supports_pytorch:
                    continue
                if request.require_nccl and not offer.supports_nccl:
                    continue
                if request.require_persistent_disk and not offer.persistent_disk:
                    continue
                if offer.hourly_cost > request.max_hourly_cost:
                    continue
                if offer.hourly_cost > 0 and not self.allow_paid:
                    continue
                found.append(offer)
        return sorted(
            found,
            key=lambda item: (
                item.hourly_cost,
                -(item.vram_gb * item.gpu_count),
                item.provider,
            ),
        )

    def provision_best(self, request: ProvisionRequest) -> GPULease:
        candidates = self.offers(request)
        if not candidates:
            raise CloudGPUError(
                "No registered provider offers capacity matching this request "
                "and the active cost policy. No GPU has been allocated."
            )
        offer = candidates[0]
        provider = self._providers[offer.provider]
        lease = GPULease(
            lease_id=uuid.uuid4().hex,
            provider=offer.provider,
            provider_resource_id="",
            offer=offer,
            state=LeaseState.REQUESTED,
        )
        self._leases[lease.lease_id] = lease
        try:
            lease.state = LeaseState.PROVISIONING
            lease.provider_resource_id = provider.provision(offer)
            if not lease.provider_resource_id:
                raise CloudGPUError("provider returned no resource identifier")
            info = provider.inspect(lease.provider_resource_id)
            if info.get("state") not in {"running", "ready"}:
                raise CloudGPUError("provider resource is not running")
            endpoint = info.get("worker_endpoint")
            if not isinstance(endpoint, str) or not endpoint.startswith("https://"):
                raise CloudGPUError("provider did not return a private HTTPS worker endpoint")
            lease.endpoint = endpoint
            lease.state = LeaseState.READY
            lease.health_checked = bool(info.get("worker_healthy"))
            if not lease.health_checked:
                lease.state = LeaseState.PROVISIONING
            return lease
        except Exception as exc:
            lease.state = LeaseState.FAILED
            lease.failure_reason = f"{type(exc).__name__}: {str(exc)[:300]}"
            if lease.provider_resource_id:
                try:
                    provider.terminate(lease.provider_resource_id)
                except Exception:
                    pass
            raise CloudGPUError(lease.failure_reason) from exc

    def mark_worker_health(self, lease_id: str, *, healthy: bool) -> GPULease:
        lease = self._get(lease_id)
        if lease.state not in {LeaseState.PROVISIONING, LeaseState.READY}:
            raise CloudGPUError("lease is not awaiting worker health")
        lease.health_checked = bool(healthy)
        lease.state = LeaseState.READY if healthy else LeaseState.PROVISIONING
        return lease

    def terminate(self, lease_id: str) -> GPULease:
        lease = self._get(lease_id)
        if lease.state == LeaseState.TERMINATED:
            return lease
        provider = self._providers[lease.provider]
        lease.state = LeaseState.TERMINATING
        try:
            provider.terminate(lease.provider_resource_id)
        except Exception as exc:
            lease.failure_reason = f"termination failed: {type(exc).__name__}"
            raise CloudGPUError(lease.failure_reason) from exc
        lease.state = LeaseState.TERMINATED
        lease.endpoint = None
        lease.health_checked = False
        return lease

    def inventory(self) -> dict:
        return {
            "providers_registered": sorted(self._providers),
            "provider_adapters_ready": len(self._providers),
            "leases": [
                {
                    "lease_id": lease.lease_id,
                    "provider": lease.provider,
                    "accelerator": lease.offer.accelerator,
                    "gpu_count": lease.offer.gpu_count,
                    "vram_gb_per_gpu": lease.offer.vram_gb,
                    "hourly_cost": lease.offer.hourly_cost,
                    "state": lease.state.value,
                    "health_checked": lease.health_checked,
                }
                for lease in self._leases.values()
            ],
            "allow_paid": self.allow_paid,
            "note": "Only provider-confirmed and worker-health-checked leases are usable.",
        }

    def _get(self, lease_id: str) -> GPULease:
        try:
            return self._leases[lease_id]
        except KeyError as exc:
            raise CloudGPUError("unknown GPU lease") from exc
