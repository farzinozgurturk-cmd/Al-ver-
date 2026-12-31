"""Tests for the enforced local compute policy."""
import unittest

from hypercore.policy import enforce_compute_policy


class ComputePolicyTests(unittest.TestCase):
    def test_defaults_to_hypercompute(self):
        self.assertEqual(enforce_compute_policy({}), "hypercompute")

    def test_accepts_explicit_hypercompute(self):
        self.assertEqual(
            enforce_compute_policy({"ALVER_COMPUTE_BACKEND": "hypercompute"}),
            "hypercompute",
        )

    def test_rejects_kaggle_backend(self):
        with self.assertRaisesRegex(RuntimeError, "requires HyperCompute"):
            enforce_compute_policy({"ALVER_COMPUTE_BACKEND": "kaggle"})

    def test_rejects_kaggle_runtime_environment(self):
        with self.assertRaisesRegex(RuntimeError, "Kaggle execution is temporarily disabled"):
            enforce_compute_policy({"KAGGLE_KERNEL_RUN_TYPE": "Interactive"})

    def test_rejects_kaggle_url_environment(self):
        with self.assertRaisesRegex(RuntimeError, "Kaggle execution is temporarily disabled"):
            enforce_compute_policy({"KAGGLE_URL_BASE": "https://www.kaggle.com"})


if __name__ == "__main__":
    unittest.main()
