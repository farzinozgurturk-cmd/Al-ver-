"""Tests for distributed GPU launch configuration validation."""
import os
import unittest
from unittest.mock import patch

from hypercore.distributed import DistributedGPUError, distributed_environment


class DistributedEnvironmentTests(unittest.TestCase):
    def test_valid_torchrun_environment(self):
        values = {
            "RANK": "1", "WORLD_SIZE": "4", "LOCAL_RANK": "1",
            "MASTER_ADDR": "10.0.0.1", "MASTER_PORT": "29500",
        }
        with patch.dict(os.environ, values, clear=False):
            env = distributed_environment()
        self.assertEqual(env["rank"], 1)
        self.assertEqual(env["world_size"], 4)
        self.assertEqual(env["local_rank"], 1)

    def test_missing_environment_rejected(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(DistributedGPUError, "Missing torchrun"):
                distributed_environment()

    def test_invalid_rank_rejected(self):
        values = {
            "RANK": "4", "WORLD_SIZE": "4", "LOCAL_RANK": "0",
            "MASTER_ADDR": "localhost", "MASTER_PORT": "29500",
        }
        with patch.dict(os.environ, values, clear=True):
            with self.assertRaisesRegex(DistributedGPUError, "Invalid distributed"):
                distributed_environment()


if __name__ == "__main__":
    unittest.main()
