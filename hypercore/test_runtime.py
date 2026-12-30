import tempfile
import unittest
from pathlib import Path

from runtime import HyperCore, inspect_resources


class HyperCoreTests(unittest.TestCase):
    def test_resource_snapshot(self):
        snap = inspect_resources()
        self.assertGreaterEqual(snap.logical_cpus, 1)
        self.assertGreaterEqual(snap.disk_free_bytes, 0)

    def test_ram_and_spill_round_trip(self):
        with tempfile.TemporaryDirectory() as tmp:
            with HyperCore(max_workers=1, ram_budget_bytes=4,
                           max_spill_bytes=1024, storage_dir=tmp) as core:
                self.assertEqual(core.put("small", b"abc"), "ram")
                self.assertEqual(core.get("small"), b"abc")
                self.assertEqual(core.put("large", b"payload larger than ram"), "spill")
                self.assertEqual(core.get("large"), b"payload larger than ram")
                self.assertTrue(core.delete("large"))
                with self.assertRaises(KeyError):
                    core.get("large")

    def test_spill_budget_is_enforced(self):
        with tempfile.TemporaryDirectory() as tmp:
            with HyperCore(max_workers=1, ram_budget_bytes=0,
                           max_spill_bytes=1, storage_dir=tmp) as core:
                with self.assertRaises(MemoryError):
                    core.put("x", b"this will not fit")

    def test_parallel_task_submission(self):
        with HyperCore(max_workers=2) as core:
            self.assertEqual(core.submit(sum, [2, 3, 5]).result(timeout=2), 10)


if __name__ == "__main__":
    unittest.main()
