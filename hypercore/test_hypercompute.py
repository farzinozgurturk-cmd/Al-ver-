"""Tests for HyperCompute planning and safe fallback behavior."""
import unittest
from unittest.mock import patch

from hypercore.hypercompute import Accelerator, HyperCompute
from hypercore.runtime import HyperCore


def cpu_add(left, right):
    return left + right


def gpu_add(left, right, *, device):
    return left + right, device


class HyperComputeTests(unittest.TestCase):
    def setUp(self):
        self.core = HyperCore(max_workers=1, max_pending_tasks=2,
                              ram_budget_bytes=0, max_spill_bytes=0)
        self.engine = HyperCompute(self.core)

    def tearDown(self):
        self.core.close()

    def test_cpu_task_runs_on_hypercore(self):
        self.assertEqual(self.engine.submit(cpu_add, 2, 3).result(timeout=5), 5)

    def test_gpu_required_fails_when_device_missing(self):
        with patch("hypercore.hypercompute.detect_accelerator",
                   return_value=Accelerator(False, reason="test: no GPU")):
            engine = HyperCompute(self.core)
            with self.assertRaisesRegex(RuntimeError, "GPU-required"):
                engine.submit(cpu_add, 1, 2, gpu_fn=gpu_add, gpu_required=True)

    def test_gpu_required_fails_without_gpu_implementation(self):
        with patch("hypercore.hypercompute.detect_accelerator",
                   return_value=Accelerator(True, "NVIDIA", "test GPU", 1, 1024, "CUDA")):
            engine = HyperCompute(self.core)
            with self.assertRaisesRegex(RuntimeError, "no GPU implementation"):
                engine.submit(cpu_add, 1, 2, gpu_required=True)

    def test_gpu_callable_selected_only_when_detected(self):
        accelerator = Accelerator(True, "NVIDIA", "test GPU", 1, 1024, "CUDA")
        with patch("hypercore.hypercompute.detect_accelerator", return_value=accelerator):
            engine = HyperCompute(self.core)
            self.assertEqual(engine.submit(cpu_add, 4, 5, gpu_fn=gpu_add).result(timeout=5),
                             (9, "cuda:0"))

    def test_gpu_callable_uses_device_with_largest_vram(self):
        accelerator = Accelerator(True, "NVIDIA", "large GPU", 2, 80 * 1024**3, "CUDA", None, 1)
        with patch("hypercore.hypercompute.detect_accelerator", return_value=accelerator):
            engine = HyperCompute(self.core)
            self.assertEqual(engine.submit(cpu_add, 4, 5, gpu_fn=gpu_add).result(timeout=5),
                             (9, "cuda:1"))

    def test_status_disables_remote_and_paid_resources(self):
        report = self.engine.status()
        self.assertFalse(report["remote_backends_enabled"])
        self.assertFalse(report["paid_resources_enabled"])


if __name__ == "__main__":
    unittest.main()
