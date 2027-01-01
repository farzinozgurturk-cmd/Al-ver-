import os
import tempfile
import unittest
from unittest.mock import patch

from hypercore.job_queue import DurableJobQueue, JobState
from hypercore.worker import JobStore


class DurableWorkerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = os.path.join(self.tmp.name, "worker.sqlite3")

    def tearDown(self):
        self.tmp.cleanup()

    def test_worker_persists_job_and_result(self):
        store = JobStore(workers=1, database=self.db)
        try:
            with patch("hypercore.worker.execute_task", return_value={"ok": True}):
                job_id = store.submit("gpu_info", {})
                for _ in range(100):
                    item = store.get(job_id)
                    if item and item["status"] in {"completed", "failed"}:
                        break
                    import time
                    time.sleep(0.01)
                self.assertEqual(item["status"], "completed")
                self.assertEqual(item["result"], {"ok": True})
        finally:
            store.close()

        queue = DurableJobQueue(self.db)
        try:
            persisted = queue.get(job_id)
            self.assertEqual(persisted.state, JobState.SUCCEEDED)
            self.assertEqual(persisted.result, {"ok": True})
        finally:
            queue.close()

    def test_interrupted_running_job_is_recovered(self):
        queue = DurableJobQueue(self.db)
        job = queue.enqueue("benchmark", {}, max_attempts=2)
        queue.claim("worker-before-crash", job.job_id)
        import time
        time.sleep(0.02)
        result = queue.recover_interrupted(stale_after_seconds=0.01)
        self.assertEqual(result, {"requeued": 1, "failed": 0})
        self.assertEqual(queue.get(job.job_id).state, JobState.QUEUED)
        queue.close()


if __name__ == "__main__":
    unittest.main()
