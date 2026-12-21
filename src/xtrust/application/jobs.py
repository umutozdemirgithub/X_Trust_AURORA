"""Bounded concurrent job execution with cooperative cancellation."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, replace
from threading import Event, RLock
from uuid import uuid4
from xtrust.application.execution_audit import ExecutionAudit
from xtrust.domain.state import JobState, transition

@dataclass(frozen=True)
class JobSnapshot:
    run_id: str
    state: JobState
    progress: int = 0
    error: str = ""

class JobManager:
    def __init__(self, workers=2, capacity=32, history_limit=256):
        if not 1 <= workers <= capacity:
            raise ValueError("Invalid worker capacity")
        if type(history_limit) is not int or history_limit < capacity:
            raise ValueError("Invalid history limit")
        self._history_limit = history_limit
        self._pool = ThreadPoolExecutor(max_workers=workers)
        self._capacity = capacity
        self._lock = RLock()
        self._jobs = {}
        self._closed = False
        self._audit = ExecutionAudit(history_limit)

    def submit_operation(self, operation):
        """Public operation dispatch; external inputs cannot supply callables."""
        from xtrust.application.execution_policy import ExecutionPolicy
        from xtrust.application.worker import diagnostic_task
        ExecutionPolicy().authorize(operation)
        return self.submit(diagnostic_task)

    def submit(self, task):
        """Trusted internal task API, not a scientific-access boundary."""
        if not callable(task):
            raise TypeError("Task must be callable")
        with self._lock:
            if self._closed or sum(not f.done() for _, _, f in self._jobs.values()) >= self._capacity:
                raise RuntimeError("Queue unavailable")
            while len(self._jobs) >= self._history_limit:
                oldest = next((k for k, (_, _, f) in self._jobs.items() if f.done()), None)
                if oldest is None:
                    raise RuntimeError("History capacity unavailable")
                del self._jobs[oldest]
            key = uuid4().hex
            token = Event()
            ready = transition(JobState.NOT_RUN, JobState.READY)
            snap = JobSnapshot(key, transition(ready, JobState.QUEUED))
            future = self._pool.submit(self._run, key, task, token)
            self._jobs[key] = (snap, token, future)
            self._audit.record(key, snap.state.name)
            return key

    def audit_snapshot(self):
        return self._audit.snapshot()

    def export_audit(self, destination):
        return self._audit.export_snapshot(destination)

    def snapshot(self, key):
        with self._lock:
            return self._jobs[key][0]

    def _update(self, key, **changes):
        snap, token, future = self._jobs[key]
        self._jobs[key] = (replace(snap, **changes), token, future)

    def _state(self, key, state, **changes):
        self._update(key, state=transition(self.snapshot(key).state, state), **changes)
        self._audit.record(key, state.name)

    def _run(self, key, task, token):
        with self._lock:
            if token.is_set():
                self._state(key, JobState.CANCELLED)
                return
            self._state(key, JobState.RUNNING)
        def progress(value):
            with self._lock:
                snap = self.snapshot(key)
                if snap.state != JobState.RUNNING or token.is_set():
                    return
                if type(value) is not int or not snap.progress <= value <= 100:
                    raise ValueError("Invalid progress")
                self._update(key, progress=value)
        try:
            result = task(token, progress)
        except Exception as exc:
            with self._lock:
                self._state(key, JobState.FAILED,
                            error=type(exc).__name__)
            return
        with self._lock:
            if token.is_set():
                self._state(key, JobState.CANCELLED)
                return
            self._state(key, JobState.COMPLETED, progress=100)
        return result

    def cancel(self, key):
        with self._lock:
            snap, token, future = self._jobs[key]
            if snap.state not in (JobState.QUEUED, JobState.RUNNING):
                return False
            token.set()
            if future.cancel():
                self._state(key, JobState.CANCELLED)
            return True

    def wait(self, key, timeout=None):
        with self._lock:
            future = self._jobs[key][2]
        from concurrent.futures import CancelledError
        try:
            future.result(timeout=timeout)
        except CancelledError:
            pass
        return self.snapshot(key)

    def close(self):
        with self._lock:
            self._closed = True
            for key in self._jobs:
                self.cancel(key)
        self._pool.shutdown(wait=True)
