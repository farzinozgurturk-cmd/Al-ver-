import os
import tempfile
import unittest

from hypercore.job_queue import DurableJobQueue, JobError, JobState


class DurableJobQueueTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.tmp.name, "jobs.sqlite3")
        self.queue = DurableJobQueue(self.path)

    def tearDown(self):
        self.queue.close()
        self.tmp.cleanup()

    def test_enqueue_is_idempotent(self):
        first = self.queue.enqueue("train", {"epochs": 2}, idempotency_key="req-1")
        second = self.queue.enqueue("train", {"epochs": 99}, idempotency_key="req-1")
        self.assertEqual(first.job_id, second.job_id)
        self.assertEqual(second.payload, {"epochs": 2})

    def test_claim_checkpoint_and_complete(self):
        job = self.queue.enqueue("benchmark", {"size": 512})
        claimed = self.queue.claim("worker-a")
        self.assertEqual(claimed.job_id, job.job_id)
        self.assertEqual(claimed.state, JobState.RUNNING)
        self.queue.checkpoint(job.job_id, "worker-a", "s3://bucket/checkpoint-1")
        done = self.queue.complete(job.job_id, "worker-a", {"throughput": 123.4})
        self.assertEqual(done.state, JobState.SUCCEEDED)
        self.assertEqual(done.checkpoint_ref, "s3://bucket/checkpoint-1")
        self.assertEqual(done.result["throughput"], 123.4)

    def test_retry_then_terminal_failure(self):
        job = self.queue.enqueue("train", max_attempts=2)
        first = self.queue.claim("worker-a")
        retried = self.queue.fail(job.job_id, "worker-a", "temporary")
        self.assertEqual(retried.state, JobState.QUEUED)
        second = self.queue.claim("worker-b")
        failed = self.queue.fail(job.job_id, "worker-b", "fatal")
        self.assertEqual(second.attempts, 2)
        self.assertEqual(failed.state, JobState.FAILED)

    def test_worker_ownership_is_enforced(self):
        job = self.queue.enqueue("run")
        self.queue.claim("worker-a")
        with self.assertRaises(JobError):
            self.queue.complete(job.job_id, "worker-b")

    def test_cancel_queued_job(self):
        job = self.queue.enqueue("run")
        cancelled = self.queue.cancel(job.job_id)
        self.assertEqual(cancelled.state, JobState.CANCELLED)
        self.assertIsNone(self.queue.claim("worker-a"))

    def test_persistence_across_restart(self):
        job = self.queue.enqueue("persist", {"v": 7})
        self.queue.close()
        self.queue = DurableJobQueue(self.path)
        loaded = self.queue.get(job.job_id)
        self.assertEqual(loaded.payload, {"v": 7})
        self.assertEqual(loaded.state, JobState.QUEUED)


if __name__ == "__main__":
    unittest.main()
