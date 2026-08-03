"""The job store: agent runs happen off the request thread.

An agent run takes roughly one to three minutes — long enough that a synchronous
HTTP request would be at the mercy of every proxy timeout between client and
server. So a POST queues a job and returns immediately; the client polls.

The store is in-process and in-memory. That is the honest scope for now: the
container is stateless by design (Design Principle 13), and job history is not
an artifact — the artifacts are on disk in OUTPUT_DIR, with their provenance
files. A restart loses the *status* of a run, never its output. Swapping this
for Redis or a table is a change to this module alone.
"""

from __future__ import annotations

import logging
import os
import threading
import uuid
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from Code.core import base, registry

from . import paths

log = logging.getLogger("hnpm.api.jobs")

MAX_WORKERS = int(os.environ.get("HNPM_API_WORKERS", "2"))
MAX_HISTORY = int(os.environ.get("HNPM_API_MAX_HISTORY", "500"))


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@dataclass
class Job:
    id: str
    agent: str
    input: str
    output: str | None
    status: str = "queued"
    artifacts: list[str] = field(default_factory=list)
    error: str | None = None
    error_type: str | None = None
    created_at: str = field(default_factory=_now)
    started_at: str | None = None
    finished_at: str | None = None


class JobStore:
    def __init__(self, max_workers: int = MAX_WORKERS) -> None:
        self._jobs: dict[str, Job] = {}
        self._order: list[str] = []
        self._lock = threading.Lock()
        self._pool = ThreadPoolExecutor(
            max_workers=max_workers, thread_name_prefix="agent-run"
        )

    def submit(
        self,
        agent: str,
        input_path: Path,
        output_path: Path | None,
        *,
        request_input: str,
        request_output: str | None,
    ) -> Job:
        """Queue a run.

        The job records the *request's* paths, not the resolved absolute ones:
        a response must not leak the server's filesystem layout, and the caller
        only knows the relative form anyway.
        """
        job = Job(
            id=uuid.uuid4().hex[:16],
            agent=agent,
            input=request_input,
            output=request_output,
        )
        with self._lock:
            self._jobs[job.id] = job
            self._order.append(job.id)
            self._evict_locked()

        self._pool.submit(self._execute, job, input_path, output_path)
        log.info("queued run %s for %s", job.id, agent)
        return job

    def get(self, job_id: str) -> Job | None:
        with self._lock:
            return self._jobs.get(job_id)

    def list(self, agent: str | None = None, limit: int = 50) -> list[Job]:
        with self._lock:
            jobs = [self._jobs[i] for i in reversed(self._order)]
        if agent:
            jobs = [j for j in jobs if j.agent == agent]
        return jobs[:limit]

    def shutdown(self) -> None:
        self._pool.shutdown(wait=False, cancel_futures=True)

    # --- internals --------------------------------------------------------

    def _evict_locked(self) -> None:
        """Drop the oldest finished jobs so a long-lived server cannot grow forever."""
        while len(self._order) > MAX_HISTORY:
            for index, job_id in enumerate(self._order):
                if self._jobs[job_id].status in ("succeeded", "failed"):
                    del self._jobs[job_id]
                    del self._order[index]
                    break
            else:
                return  # nothing finished yet; let it exceed rather than drop a live job

    def _execute(self, job: Job, input_path: Path, output_path: Path | None) -> None:
        with self._lock:
            job.status = "running"
            job.started_at = _now()

        try:
            module = registry.load(job.agent)
            written = base.invoke(module, input_path, output_path)
        except Exception as e:  # noqa: BLE001 — a failed run is data, not a crash
            log.warning("run %s failed: %s: %s", job.id, type(e).__name__, e)
            with self._lock:
                job.status = "failed"
                job.error = str(e)
                job.error_type = type(e).__name__
                job.finished_at = _now()
            return

        with self._lock:
            job.status = "succeeded"
            job.artifacts = [paths.as_output_relative(p) for p in written]
            job.finished_at = _now()
        log.info("run %s succeeded: %s", job.id, ", ".join(job.artifacts))
