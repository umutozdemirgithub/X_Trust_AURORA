"""Bounded in-memory diagnostic lifecycle audit; never records scientific data."""
from collections import deque
from dataclasses import dataclass
from threading import RLock
from time import monotonic_ns

@dataclass(frozen=True)
class ExecutionEvent:
    sequence: int
    monotonic_ns: int
    run_id: str
    state: str

class ExecutionAudit:
    def __init__(self, capacity=256):
        if type(capacity) is not int or not 1 <= capacity <= 65536:
            raise ValueError('Invalid audit capacity')
        self._events = deque(maxlen=capacity)
        self._sequence = 0
        self._lock = RLock()

    def record(self, run_id, state):
        with self._lock:
            self._sequence += 1
            self._events.append(ExecutionEvent(self._sequence, monotonic_ns(), run_id, state))

    def snapshot(self):
        with self._lock:
            return tuple(self._events)
