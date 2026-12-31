import json
import os
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from threading import Event
from pathlib import Path

from runtime import HyperCore, inspect_resources


def square(value):
    return value * value


def wait_for_release(gate, value):
    gate.wait(timeout=5)
    return value


def fail_task():
    raise ValueError("expected test failure")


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

    def test_task_queue_is_bounded_and_slots_are_released(self):
        gate = Event()
        with HyperCore(max_workers=1, max_pending_tasks=1) as core:
            first = core.submit(wait_for_release, gate, "done")
            with self.assertRaisesRegex(RuntimeError, "queue is full"):
                core.submit(sum, [1, 2, 3])
            self.assertEqual(core.resources()["pending_tasks"], 1)
            gate.set()
            self.assertEqual(first.result(timeout=2), "done")
            second = core.submit(sum, [1, 2, 3])
            metrics_ready = Event()
            second.add_done_callback(lambda _: metrics_ready.set())
            self.assertEqual(second.result(timeout=2), 6)
            self.assertTrue(metrics_ready.wait(timeout=2))
            metrics = core.resources()
            self.assertEqual(metrics["pending_tasks"], 0)
            self.assertEqual(metrics["tasks_completed"], 2)
            self.assertEqual(metrics["queue_rejections"], 1)

    def test_failed_task_is_counted(self):
        with HyperCore(max_workers=1) as core:
            future = core.submit(fail_task)
            metrics_ready = Event()
            future.add_done_callback(lambda _: metrics_ready.set())
            with self.assertRaisesRegex(ValueError, "expected test failure"):
                future.result(timeout=2)
            self.assertTrue(metrics_ready.wait(timeout=2))
            self.assertEqual(core.resources()["tasks_failed"], 1)

    def test_process_pool_cpu_task(self):
        with HyperCore(max_workers=1) as core:
            self.assertEqual(core.submit_cpu(square, 12).result(timeout=10), 144)

    def test_chunked_file_streaming_round_trip(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "source.bin"
            payload = bytes(range(256)) * 100
            source.write_bytes(payload)
            with HyperCore(max_workers=1, ram_budget_bytes=0,
                           max_spill_bytes=100_000, storage_dir=root / "store") as core:
                self.assertEqual(core.store_file("dataset", source, chunk_size=333), len(payload))
                self.assertEqual(b"".join(core.iter_file("dataset")), payload)
                self.assertTrue(core.delete("dataset"))
                self.assertEqual(core.resources()["streamed_files"], 0)

    def test_restore_file_streams_atomically(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "source.bin"
            destination = root / "restored.bin"
            payload = os.urandom(8193)
            source.write_bytes(payload)
            storage = root / "store"
            with HyperCore(max_workers=1, ram_budget_bytes=0,
                           max_spill_bytes=100_000, storage_dir=storage) as core:
                core.store_file("restore", source, chunk_size=511)
                self.assertEqual(core.restore_file("restore", destination), len(payload))
                self.assertEqual(destination.read_bytes(), payload)
                with self.assertRaisesRegex(ValueError, "outside HyperCore storage"):
                    core.restore_file("restore", storage / "unsafe.bin")

    def test_restore_corruption_preserves_existing_destination(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "source.bin"
            destination = root / "restored.bin"
            source.write_bytes(b"valid source data" * 100)
            destination.write_bytes(b"existing destination")
            storage = root / "store"
            with HyperCore(max_workers=1, ram_budget_bytes=0,
                           max_spill_bytes=100_000, storage_dir=storage) as core:
                core.store_file("restore", source, chunk_size=128)
                chunk = next(next(storage.glob(__import__("hashlib").sha256(b"restore").hexdigest() + ".*.chunks")).glob("*.z"))
                chunk.write_bytes(b"broken")
                with self.assertRaisesRegex(OSError, "checksum mismatch"):
                    core.restore_file("restore", destination)
                self.assertEqual(destination.read_bytes(), b"existing destination")
                self.assertFalse(any(root.glob(".restored.bin.*.tmp")))

    def test_chunked_file_survives_runtime_restart(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "source.bin"
            payload = os.urandom(4097)
            source.write_bytes(payload)
            storage = root / "store"
            with HyperCore(max_workers=1, ram_budget_bytes=0,
                           max_spill_bytes=100_000, storage_dir=storage) as core:
                core.store_file("durable", source, chunk_size=257)
            with HyperCore(max_workers=1, ram_budget_bytes=0,
                           max_spill_bytes=100_000, storage_dir=storage) as recovered:
                self.assertEqual(b"".join(recovered.iter_file("durable")), payload)
                self.assertEqual(recovered.resources()["streamed_files"], 1)

    def test_recovered_storage_counts_toward_spill_budget(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "source.bin"
            source.write_bytes(os.urandom(500))
            storage = root / "store"
            with HyperCore(max_workers=1, ram_budget_bytes=0,
                           max_spill_bytes=100_000, storage_dir=storage) as core:
                core.store_file("persisted", source, chunk_size=100)
                used = core.resources()["spill_used_bytes"]
            with HyperCore(max_workers=1, ram_budget_bytes=0,
                           max_spill_bytes=used, storage_dir=storage) as recovered:
                self.assertEqual(recovered.resources()["spill_used_bytes"], used)
                with self.assertRaises(MemoryError):
                    recovered.put("extra", b"x" * 1000)

    def test_corrupt_manifest_is_quarantined_without_deleting_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            storage = Path(tmp) / "store"
            storage.mkdir()
            manifest = storage / "manifest.json"
            manifest.write_text("{broken", encoding="utf-8")
            preserved = storage / "unverified.chunks"
            preserved.mkdir()
            (preserved / "00000000.z").write_bytes(b"keep-for-diagnosis")
            with HyperCore(max_workers=1, storage_dir=storage) as core:
                self.assertEqual(core.resources()["streamed_files"], 0)
                self.assertTrue((storage / "manifest.corrupt").is_file())
                self.assertTrue(preserved.is_dir())

    def test_empty_file_survives_restart(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "empty.bin"
            source.write_bytes(b"")
            storage = root / "store"
            with HyperCore(max_workers=1, ram_budget_bytes=0,
                           max_spill_bytes=100, storage_dir=storage) as core:
                self.assertEqual(core.store_file("empty", source), 0)
            with HyperCore(max_workers=1, ram_budget_bytes=0,
                           max_spill_bytes=100, storage_dir=storage) as recovered:
                self.assertEqual(list(recovered.iter_file("empty")), [])

    def test_recovery_cleans_orphan_chunk_directories(self):
        with tempfile.TemporaryDirectory() as tmp:
            storage = Path(tmp) / "store"
            storage.mkdir()
            orphan = storage / "orphan.chunks"
            orphan.mkdir()
            (orphan / "00000000.z").write_bytes(b"orphan")
            temp = storage / "unfinished.chunks.tmp"
            temp.mkdir()
            stale_blob = storage / "stale.blob"
            stale_blob.write_bytes(b"temporary spill")
            stale_manifest = storage / "manifest.tmp"
            stale_manifest.write_text("partial", encoding="utf-8")
            with HyperCore(max_workers=1, storage_dir=storage) as core:
                self.assertFalse(orphan.exists())
                self.assertFalse(temp.exists())
                self.assertFalse(stale_blob.exists())
                self.assertFalse(stale_manifest.exists())
                self.assertEqual(core.resources()["streamed_files"], 0)

    def test_replacing_durable_file_is_atomic(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            first = root / "first.bin"
            second = root / "second.bin"
            first.write_bytes(b"first-version")
            second.write_bytes(b"second-version" * 10)
            storage = root / "store"
            with HyperCore(max_workers=1, ram_budget_bytes=0,
                           max_spill_bytes=100_000, storage_dir=storage) as core:
                core.store_file("replace", first, chunk_size=4)
                old_folder = core._files["replace"][0]
                core.store_file("replace", second, chunk_size=7)
                self.assertEqual(b"".join(core.iter_file("replace")), second.read_bytes())
                self.assertFalse(old_folder.exists())
            with HyperCore(max_workers=1, ram_budget_bytes=0,
                           max_spill_bytes=100_000, storage_dir=storage) as recovered:
                self.assertEqual(b"".join(recovered.iter_file("replace")), second.read_bytes())

    def test_manifest_commit_failure_rolls_back_replacement(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            first = root / "first.bin"
            second = root / "second.bin"
            first.write_bytes(b"committed-version")
            second.write_bytes(b"uncommitted-version")
            storage = root / "store"
            with HyperCore(max_workers=1, ram_budget_bytes=0,
                           max_spill_bytes=100_000, storage_dir=storage) as core:
                core.store_file("transaction", first, chunk_size=5)
                with patch.object(core, "_write_manifest_unlocked",
                                  side_effect=OSError("simulated manifest failure")):
                    with self.assertRaisesRegex(OSError, "simulated manifest failure"):
                        core.store_file("transaction", second, chunk_size=5)
                self.assertEqual(b"".join(core.iter_file("transaction")), first.read_bytes())
            with HyperCore(max_workers=1, ram_budget_bytes=0,
                           max_spill_bytes=100_000, storage_dir=storage) as recovered:
                self.assertEqual(b"".join(recovered.iter_file("transaction")), first.read_bytes())

    def test_failed_replacement_preserves_previous_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            first = root / "first.bin"
            second = root / "too-large.bin"
            first.write_bytes(b"preserve-this-version")
            second.write_bytes(os.urandom(2048))
            storage = root / "store"
            with HyperCore(max_workers=1, ram_budget_bytes=0,
                           max_spill_bytes=128, storage_dir=storage) as core:
                core.store_file("stable", first, chunk_size=8)
                with self.assertRaises(MemoryError):
                    core.store_file("stable", second, chunk_size=128)
                self.assertEqual(b"".join(core.iter_file("stable")), first.read_bytes())
            with HyperCore(max_workers=1, ram_budget_bytes=0,
                           max_spill_bytes=128, storage_dir=storage) as recovered:
                self.assertEqual(b"".join(recovered.iter_file("stable")), first.read_bytes())

    def test_chunk_corruption_is_detected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "source.bin"
            source.write_bytes(b"integrity-check" * 100)
            storage = root / "store"
            with HyperCore(max_workers=1, ram_budget_bytes=0,
                           max_spill_bytes=100_000, storage_dir=storage) as core:
                core.store_file("checked", source, chunk_size=128)
                chunk_folder = next(storage.glob(__import__("hashlib").sha256(b"checked").hexdigest() + ".*.chunks"))
                chunk = next(chunk_folder.glob("*.z"))
                chunk.write_bytes(b"corrupted")
                with self.assertRaisesRegex(OSError, "checksum mismatch"):
                    b"".join(core.iter_file("checked"))

    def test_delete_persists_manifest_removal(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "source.bin"
            source.write_bytes(b"persistent")
            storage = root / "store"
            with HyperCore(max_workers=1, ram_budget_bytes=0,
                           max_spill_bytes=100_000, storage_dir=storage) as core:
                core.store_file("gone", source, chunk_size=4)
                self.assertTrue(core.delete("gone"))
            with HyperCore(max_workers=1, ram_budget_bytes=0,
                           max_spill_bytes=100_000, storage_dir=storage) as recovered:
                self.assertEqual(recovered.resources()["streamed_files"], 0)
                with self.assertRaises(KeyError):
                    list(recovered.iter_file("gone"))

    def test_cli_status_and_benchmark(self):
        root = Path(__file__).resolve().parents[1]
        status = subprocess.run([sys.executable, "-m", "hypercore", "status"], cwd=root, capture_output=True, text=True, timeout=10)
        self.assertEqual(status.returncode, 0, status.stderr)
        self.assertGreaterEqual(json.loads(status.stdout)["logical_cpus"], 1)
        bench = subprocess.run([sys.executable, "-m", "hypercore", "benchmark", "--items", "10000", "--workers", "2"], cwd=root, capture_output=True, text=True, timeout=20)
        self.assertEqual(bench.returncode, 0, bench.stderr)
        benchmark = json.loads(bench.stdout)
        self.assertEqual(benchmark["sum_of_squares"], sum(x * x for x in range(10000)))
        self.assertGreater(benchmark["serial_elapsed_seconds"], 0)
        self.assertGreater(benchmark["parallel_elapsed_seconds"], 0)
        self.assertGreater(benchmark["speedup_ratio"], 0)

    def test_cli_doctor_self_check(self):
        root = Path(__file__).resolve().parents[1]
        result = subprocess.run(
            [sys.executable, "-m", "hypercore", "doctor", "--workers", "1"],
            cwd=root, capture_output=True, text=True, timeout=30
        )
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        report = json.loads(result.stdout)
        self.assertTrue(report["ok"], report)
        self.assertTrue(all(report["checks"].values()))

    def test_file_budget_failure_cleans_temporary_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "source.bin"
            source.write_bytes(os.urandom(2048))
            with HyperCore(max_workers=1, ram_budget_bytes=0,
                           max_spill_bytes=1, storage_dir=root / "store") as core:
                with self.assertRaises(MemoryError):
                    core.store_file("too-large", source, chunk_size=128)
                self.assertFalse(any((root / "store").glob("*.tmp")))


if __name__ == "__main__":
    unittest.main()
