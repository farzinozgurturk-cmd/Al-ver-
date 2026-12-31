import pytest

from hypercore.cluster import GPUWorker, HyperComputeCluster


def test_cluster_aggregates_ready_gpu_capacity():
    cluster = HyperComputeCluster([
        GPUWorker("a", "provider-a", "A100", 80 * 1024**3, 2, True, True),
        GPUWorker("b", "provider-b", "H100", 80 * 1024**3, 1, False, True),
    ])
    inventory = cluster.inventory()
    assert inventory["ready_workers"] == 1
    assert inventory["gpu_count"] == 2
    assert inventory["aggregate_vram_bytes"] == 160 * 1024**3


def test_cluster_plans_tensor_parallel_only_with_nccl():
    cluster = HyperComputeCluster([
        GPUWorker("a", "p", "A100", 80, 1, True, True),
        GPUWorker("b", "p", "A100", 80, 1, True, True),
    ])
    plan = cluster.plan(min_gpus=2, parallelism="tensor")
    assert plan.world_size == 2
    assert plan.backend == "nccl"
    assert plan.requires_model_parallel


def test_cluster_rejects_non_nccl_multi_node_tensor_parallel():
    cluster = HyperComputeCluster([
        GPUWorker("a", "p", "A100", 80, 1, True, False),
        GPUWorker("b", "p", "A100", 80, 1, True, False),
    ])
    with pytest.raises(RuntimeError, match="NCCL"):
        cluster.plan(min_gpus=2, parallelism="tensor")


def test_cluster_rejects_insufficient_capacity():
    cluster = HyperComputeCluster([
        GPUWorker("a", "p", "A100", 80, 1),
    ])
    with pytest.raises(RuntimeError, match="insufficient"):
        cluster.plan(min_gpus=2)


def test_cluster_rejects_unknown_parallelism():
    with pytest.raises(ValueError, match="parallelism"):
        HyperComputeCluster().plan(parallelism="magic")
