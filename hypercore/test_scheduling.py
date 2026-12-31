"""Tests for HyperCore resource-aware scheduling helpers."""
import unittest
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

from hypercore import HyperCore, ResourceSnapshot
from hypercore.scheduling import bounded_map, recommend_worker_count


def square(value):
    return value * value


class SchedulingTests(unittest.TestCase):
    def test_worker_recommendation_is_cpu_and_memory_bounded(self):
        snapshot = ResourceSnapshot(8, 3 * 1024 * 1024 * 1024, 10**12)
        self.assertEqual(recommend_worker_count(snapshot=snapshot), 8)
        self.assertEqual(recommend_worker_count(
            snapshot=snapshot, memory_per_worker_bytes=1024**3,
            reserve_memory_bytes=1024**3), 2)
        self.assertEqual(recommend_worker_count(max_workers=3, snapshot=snapshot), 3)

    def test_low_memory_still_recommends_one_worker(self):
        snapshot = ResourceSnapshot(16, 100, 10**9)
        self.assertEqual(recommend_worker_count(
            snapshot=snapshot, memory_per_worker_bytes=1024), 1)

    def test_unknown_memory_uses_cpu_limit(self):
        snapshot = ResourceSnapshot(6, None, 10**9)
        self.assertEqual(recommend_worker_count(max_workers=4, snapshot=snapshot), 4)

    def test_invalid_worker_memory_limits(self):
        snapshot = ResourceSnapshot(4, 1024, 1024)
        with self.assertRaises(ValueError):
            recommend_worker_count(max_workers=0, snapshot=snapshot)
        with self.assertRaises(ValueError):
            recommend_worker_count(memory_per_worker_bytes=0, snapshot=snapshot)

    def test_bounded_map_preserves_order_and_caps_pending_work(self):
        with HyperCore(max_workers=2, max_pending_tasks=3) as core:
            result = list(bounded_map(core, lambda x: x * x, range(20), max_in_flight=3))
            self.assertEqual(result, [x * x for x in range(20)])
            self.assertEqual(core.resources()["pending_tasks"], 0)
            self.assertEqual(core.resources()["tasks_completed"], 20)

    def test_bounded_map_clamps_to_runtime_queue_capacity(self):
        with HyperCore(max_workers=1, max_pending_tasks=2) as core:
            self.assertEqual(list(bounded_map(core, abs, [-1, -2, -3], max_in_flight=50)), [1, 2, 3])

    def test_bounded_map_supports_cpu_processes(self):
        with HyperCore(max_workers=2, max_pending_tasks=2) as core:
            self.assertEqual(list(bounded_map(
                core, square, range(6), max_in_flight=2, cpu_bound=True
            )), [0, 1, 4, 9, 16, 25])

    def test_bounded_map_rejects_invalid_limit(self):
        with HyperCore(max_workers=1) as core:
            with self.assertRaises(ValueError):
                list(bounded_map(core, abs, [-1], max_in_flight=0))


if __name__ == "__main__":
    unittest.main()
