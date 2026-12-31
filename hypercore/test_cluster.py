"""Unit tests for multi-GPU cluster planning."""
import unittest

from hypercore.cluster import GPUWorker, HyperComputeCluster


class HyperComputeClusterTests(unittest.TestCase):
    def test_cluster_aggregates_ready_gpu_capacity(self):
        cluster = HyperComputeCluster([
            GPUWorker("a", "provider-a", "A100", 80 * 1024**3, 2, True, True),
            GPUWorker("b", "provider-b", "H100", 80 * 1024**3, 1, False, True),
        ])
        inventory = cluster.inventory()
        self.assertEqual(inventory["ready_workers"], 1)
        self.assertEqual(inventory["gpu_count"], 2)
        self.assertEqual(inventory["aggregate_vram_bytes"], 160 * 1024**3)

    def test_tensor_parallel_requires_nccl(self):
        cluster = HyperComputeCluster([
            GPUWorker("a", "p", "A100", 80, 1, True, True),
            GPUWorker("b", "p", "A100", 80, 1, True, True),
        ])
        plan = cluster.plan(min_gpus=2, parallelism="tensor")
        self.assertEqual(plan.world_size, 2)
        self.assertEqual(plan.backend, "nccl")
        self.assertTrue(plan.requires_model_parallel)

    def test_non_nccl_multi_node_tensor_parallel_rejected(self):
        cluster = HyperComputeCluster([
            GPUWorker("a", "p", "A100", 80, 1, True, False),
            GPUWorker("b", "p", "A100", 80, 1, True, False),
        ])
        with self.assertRaisesRegex(RuntimeError, "NCCL"):
            cluster.plan(min_gpus=2, parallelism="tensor")

    def test_insufficient_capacity_rejected(self):
        cluster = HyperComputeCluster([GPUWorker("a", "p", "A100", 80, 1)])
        with self.assertRaisesRegex(RuntimeError, "insufficient"):
            cluster.plan(min_gpus=2)

    def test_unknown_parallelism_rejected(self):
        with self.assertRaisesRegex(ValueError, "parallelism"):
            HyperComputeCluster().plan(parallelism="magic")


if __name__ == "__main__":
    unittest.main()
