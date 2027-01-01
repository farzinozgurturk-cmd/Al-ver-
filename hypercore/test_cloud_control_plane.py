import unittest

from hypercore.cloud_control_plane import (
    CloudComputeControlPlane, CloudGPUError, GPUOffer, LeaseState,
    ProvisionRequest,
)


class FakeProvider:
    name = "fake"

    def __init__(self):
        self.terminated = []

    def list_offers(self):
        return [
            GPUOffer("free", "fake", "T4", 16, 1, 0.0),
            GPUOffer("paid", "fake", "H100", 80, 1, 2.5),
        ]

    def provision(self, offer):
        return "resource-" + offer.offer_id

    def inspect(self, resource_id):
        return {
            "state": "running",
            "worker_endpoint": "https://gpu.example.invalid",
            "worker_healthy": False,
        }

    def terminate(self, resource_id):
        self.terminated.append(resource_id)


class CloudControlPlaneTests(unittest.TestCase):
    def test_no_provider_means_no_fabricated_gpu(self):
        plane = CloudComputeControlPlane()
        with self.assertRaises(CloudGPUError):
            plane.provision_best(ProvisionRequest())
        self.assertEqual(plane.inventory()["leases"], [])

    def test_free_offer_only_by_default(self):
        plane = CloudComputeControlPlane()
        plane.register_provider(FakeProvider())
        offers = plane.offers(ProvisionRequest(min_vram_gb=8))
        self.assertEqual([offer.offer_id for offer in offers], ["free"])

    def test_paid_offer_requires_both_policy_and_request_budget(self):
        plane = CloudComputeControlPlane(allow_paid=True)
        plane.register_provider(FakeProvider())
        self.assertEqual(
            plane.offers(ProvisionRequest(min_vram_gb=64, max_hourly_cost=0)),
            [],
        )
        self.assertEqual(
            len(plane.offers(ProvisionRequest(min_vram_gb=64, max_hourly_cost=3))),
            1,
        )

    def test_worker_must_pass_health_before_ready(self):
        plane = CloudComputeControlPlane()
        plane.register_provider(FakeProvider())
        lease = plane.provision_best(ProvisionRequest())
        self.assertEqual(lease.state, LeaseState.PROVISIONING)
        self.assertFalse(lease.health_checked)
        plane.mark_worker_health(lease.lease_id, healthy=True)
        self.assertEqual(lease.state, LeaseState.READY)

    def test_termination_releases_lease(self):
        provider = FakeProvider()
        plane = CloudComputeControlPlane()
        plane.register_provider(provider)
        lease = plane.provision_best(ProvisionRequest())
        plane.terminate(lease.lease_id)
        self.assertEqual(lease.state, LeaseState.TERMINATED)
        self.assertEqual(provider.terminated, ["resource-free"])


if __name__ == "__main__":
    unittest.main()
