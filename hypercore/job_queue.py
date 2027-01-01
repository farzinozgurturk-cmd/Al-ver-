"""Durable, provider-neutral job queue for Al ver Cloud.

SQLite is the local control-plane journal. It stores job metadata and checkpoint
references, never GPU payloads or credentials. A production deployment can place
the database on a persistent volume or replace this store behind the same API.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import json
import sqlite3
import threading
import time
import uuid
from typing import Any


class JobError(RuntimeError):
    """Job lifecycle or persistence operation failed."""


class JobState(str, Enum):
    QUEUED = "queued"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass(frozen=True)
class CloudJob:
    job_id: str
    task: str
    payload: dict[str, Any]
    state: JobState
    idempotency_key: str | None
    attempts: int
    max_attempts: int
    created_at: float
    updated_at: float
    worker_id: str | None
    checkpoint_ref: str | None
    result: dict[str, Any] | None
    error: str | None


class DurableJobQueue:
    """Transactional job journal with idempotency, retry and checkpoint refs."""

    def __init__(self, database: str = "alver-cloud-jobs.sqlite3"):
        self._db = sqlite3.connect(
            database, timeout=30, isolation_level=None, check_same_thread=False
        )
        self._db.row_factory = sqlite3.Row
        self._lock = threading.RLock()
        with self._lock:
            self._db.execute("PRAGMA foreign_keys=ON")
            if database != ":memory:":
                self._db.execute("PRAGMA journal_mode=WAL")
                self._db.execute("PRAGMA synchronous=FULL")
            self._db.execute("""
                CREATE TABLE IF NOT EXISTS cloud_jobs (
                    job_id TEXT PRIMARY KEY,
                    task TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    state TEXT NOT NULL,
                    idempotency_key TEXT UNIQUE,
                    attempts INTEGER NOT NULL DEFAULT 0,
                    max_attempts INTEGER NOT NULL,
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL,
                    worker_id TEXT,
                    checkpoint_ref TEXT,
                    result_json TEXT,
                    error TEXT
                )
            """)
            self._db.execute(
                "CREATE INDEX IF NOT EXISTS idx_cloud_jobs_state_created "
                "ON cloud_jobs(state, created_at)"
            )

    def close(self) -> None:
        with self._lock:
            self._db.close()

    def enqueue(
        self, task: str, payload: dict[str, Any] | None = None, *,
        idempotency_key: str | None = None, max_attempts: int = 3,
    ) -> CloudJob:
        if not task or not task.strip():
            raise ValueError("task is required")
        if max_attempts < 1:
            raise ValueError("max_attempts must be at least one")
        encoded = json.dumps(payload or {}, sort_keys=True, separators=(",", ":"))
        now = time.time()
        with self._lock:
            self._db.execute("BEGIN IMMEDIATE")
            try:
                if idempotency_key:
                    existing = self._db.execute(
                        "SELECT * FROM cloud_jobs WHERE idempotency_key=?",
                        (idempotency_key,),
                    ).fetchone()
                    if existing:
                        self._db.execute("COMMIT")
                        return self._decode(existing)
                job_id = uuid.uuid4().hex
                self._db.execute(
                    """INSERT INTO cloud_jobs
                    (job_id,task,payload_json,state,idempotency_key,max_attempts,
                     created_at,updated_at) VALUES (?,?,?,?,?,?,?,?)""",
                    (job_id, task, encoded, JobState.QUEUED.value,
                     idempotency_key, max_attempts, now, now),
                )
                row = self._db.execute(
                    "SELECT * FROM cloud_jobs WHERE job_id=?", (job_id,)
                ).fetchone()
                self._db.execute("COMMIT")
                return self._decode(row)
            except Exception:
                self._db.execute("ROLLBACK")
                raise

    def claim(self, worker_id: str, job_id: str | None = None) -> CloudJob | None:
        if not worker_id or not worker_id.strip():
            raise ValueError("worker_id is required")
        with self._lock:
            self._db.execute("BEGIN IMMEDIATE")
            try:
                if job_id is None:
                    row = self._db.execute(
                        "SELECT * FROM cloud_jobs WHERE state=? "
                        "ORDER BY created_at, job_id LIMIT 1",
                        (JobState.QUEUED.value,),
                    ).fetchone()
                else:
                    row = self._db.execute(
                        "SELECT * FROM cloud_jobs WHERE state=? AND job_id=?",
                        (JobState.QUEUED.value, job_id),
                    ).fetchone()
                if row is None:
                    self._db.execute("COMMIT")
                    return None
                now = time.time()
                self._db.execute(
                    "UPDATE cloud_jobs SET state=?, attempts=attempts+1, "
                    "worker_id=?, updated_at=? WHERE job_id=? AND state=?",
                    (JobState.RUNNING.value, worker_id, now, row["job_id"],
                     JobState.QUEUED.value),
                )
                claimed = self._db.execute(
                    "SELECT * FROM cloud_jobs WHERE job_id=?", (row["job_id"],)
                ).fetchone()
                self._db.execute("COMMIT")
                return self._decode(claimed)
            except Exception:
                self._db.execute("ROLLBACK")
                raise

    def recover_interrupted(self, stale_after_seconds: float = 300) -> dict[str, int]:
        """Requeue only jobs whose worker lease is stale, avoiding live-worker theft."""
        if stale_after_seconds < 0:
            raise ValueError("stale_after_seconds cannot be negative")
        recovered = failed = 0
        cutoff = time.time() - stale_after_seconds
        with self._lock:
            self._db.execute("BEGIN IMMEDIATE")
            try:
                rows = self._db.execute(
                    "SELECT job_id, attempts, max_attempts FROM cloud_jobs "
                    "WHERE state=? AND updated_at < ?",
                    (JobState.RUNNING.value, cutoff),
                ).fetchall()
                for row in rows:
                    if row["attempts"] < row["max_attempts"]:
                        self._db.execute(
                            "UPDATE cloud_jobs SET state=?, worker_id=NULL, "
                            "error=?, updated_at=? WHERE job_id=?",
                            (JobState.QUEUED.value, "recovered after worker restart",
                             time.time(), row["job_id"]),
                        )
                        recovered += 1
                    else:
                        self._db.execute(
                            "UPDATE cloud_jobs SET state=?, worker_id=NULL, "
                            "error=?, updated_at=? WHERE job_id=?",
                            (JobState.FAILED.value, "retry budget exhausted before restart",
                             time.time(), row["job_id"]),
                        )
                        failed += 1
                self._db.execute("COMMIT")
            except Exception:
                self._db.execute("ROLLBACK")
                raise
        return {"requeued": recovered, "failed": failed}

    def checkpoint(self, job_id: str, worker_id: str, checkpoint_ref: str) -> CloudJob:
        if not checkpoint_ref or not checkpoint_ref.strip():
            raise ValueError("checkpoint_ref is required")
        return self._update_running(
            job_id, worker_id,
            "checkpoint_ref=?, updated_at=?",
            (checkpoint_ref, time.time()),
        )

    def complete(
        self, job_id: str, worker_id: str, result: dict[str, Any] | None = None
    ) -> CloudJob:
        encoded = json.dumps(result or {}, sort_keys=True, separators=(",", ":"))
        return self._update_running(
            job_id, worker_id,
            "state=?, result_json=?, error=NULL, updated_at=?",
            (JobState.SUCCEEDED.value, encoded, time.time()),
        )

    def fail(self, job_id: str, worker_id: str, error: str) -> CloudJob:
        if not error:
            error = "unspecified worker failure"
        with self._lock:
            row = self._owned_running(job_id, worker_id)
            next_state = (
                JobState.QUEUED
                if row["attempts"] < row["max_attempts"]
                else JobState.FAILED
            )
            self._db.execute(
                "UPDATE cloud_jobs SET state=?, worker_id=NULL, error=?, "
                "updated_at=? WHERE job_id=?",
                (next_state.value, error[:1000], time.time(), job_id),
            )
            return self.get(job_id)

    def cancel(self, job_id: str) -> CloudJob:
        with self._lock:
            row = self._row(job_id)
            if row["state"] == JobState.RUNNING.value:
                raise JobError("running job must be stopped by its worker before cancellation")
            if row["state"] in {JobState.SUCCEEDED.value, JobState.FAILED.value}:
                raise JobError("finished job cannot be cancelled")
            self._db.execute(
                "UPDATE cloud_jobs SET state=?, updated_at=? WHERE job_id=?",
                (JobState.CANCELLED.value, time.time(), job_id),
            )
            return self.get(job_id)

    def get(self, job_id: str) -> CloudJob:
        with self._lock:
            return self._decode(self._row(job_id))

    def list_jobs(self, state: JobState | None = None) -> list[CloudJob]:
        with self._lock:
            if state is None:
                rows = self._db.execute(
                    "SELECT * FROM cloud_jobs ORDER BY created_at, job_id"
                ).fetchall()
            else:
                rows = self._db.execute(
                    "SELECT * FROM cloud_jobs WHERE state=? ORDER BY created_at, job_id",
                    (state.value,),
                ).fetchall()
            return [self._decode(row) for row in rows]

    def _update_running(
        self, job_id: str, worker_id: str, assignments: str, values: tuple
    ) -> CloudJob:
        with self._lock:
            self._owned_running(job_id, worker_id)
            self._db.execute(
                f"UPDATE cloud_jobs SET {assignments} WHERE job_id=?",
                (*values, job_id),
            )
            return self.get(job_id)

    def _owned_running(self, job_id: str, worker_id: str) -> sqlite3.Row:
        row = self._row(job_id)
        if row["state"] != JobState.RUNNING.value or row["worker_id"] != worker_id:
            raise JobError("job is not running under this worker")
        return row

    def _row(self, job_id: str) -> sqlite3.Row:
        row = self._db.execute(
            "SELECT * FROM cloud_jobs WHERE job_id=?", (job_id,)
        ).fetchone()
        if row is None:
            raise JobError("unknown job")
        return row

    @staticmethod
    def _decode(row: sqlite3.Row) -> CloudJob:
        return CloudJob(
            job_id=row["job_id"], task=row["task"],
            payload=json.loads(row["payload_json"]),
            state=JobState(row["state"]),
            idempotency_key=row["idempotency_key"],
            attempts=row["attempts"], max_attempts=row["max_attempts"],
            created_at=row["created_at"], updated_at=row["updated_at"],
            worker_id=row["worker_id"], checkpoint_ref=row["checkpoint_ref"],
            result=json.loads(row["result_json"]) if row["result_json"] else None,
            error=row["error"],
        )
