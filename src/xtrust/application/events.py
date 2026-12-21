"""Thread-safe bounded event journal; consumers poll by sequence."""
from collections import deque
from dataclasses import dataclass
from threading import Lock

@dataclass(frozen=True)
class Event:
    sequence: int
    topic: str
    value: str

class EventBus:
    def __init__(self, capacity=256):
        if type(capacity) is not int or capacity < 1:
            raise ValueError("Invalid capacity")
        self._events = deque(maxlen=capacity)
        self._sequence = 0
        self._lock = Lock()

    def publish(self, topic, value):
        if not isinstance(topic, str) or not topic or not isinstance(value, str):
            raise ValueError("Invalid event")
        with self._lock:
            self._sequence += 1
            event = Event(self._sequence, topic, value)
            self._events.append(event)
            return event

    def since(self, cursor=0):
        with self._lock:
            if type(cursor) is not int or not 0 <= cursor <= self._sequence:
                raise ValueError("Invalid cursor")
            if self._events and cursor < self._events[0].sequence - 1:
                raise OverflowError("Event history expired; resynchronize")
            return tuple(event for event in self._events if event.sequence > cursor)

    def recent(self):
        with self._lock:
            return tuple(self._events)
