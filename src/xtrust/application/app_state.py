"""Thread-safe in-memory projection of application UI state."""
from threading import RLock
from xtrust.application.events import EventBus

class ApplicationState:
    def __init__(self):
        self._lock = RLock()
        self._bus = EventBus()
        self._values = {"module": "Overview", "mode": "Smart Guided",
                        "job": "NOT RUN", "run_id": "", "progress": "0"}

    def update(self, key, value):
        with self._lock:
            if key not in self._values or not isinstance(value, str):
                raise ValueError("Invalid state field")
            if self._values[key] == value:
                return False
            self._bus.publish(key, value)
            self._values[key] = value
            return True

    def snapshot(self):
        with self._lock:
            return dict(self._values)

    def events_since(self, cursor=0):
        with self._lock:
            return self._bus.since(cursor)
