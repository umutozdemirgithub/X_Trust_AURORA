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

    def export_snapshot(self, destination):
        """Atomically publish a bounded diagnostic snapshot, not a durable event journal."""
        import hashlib
        import json
        import os
        import tempfile
        from dataclasses import asdict
        from pathlib import Path
        target = Path(destination)
        with self._lock:
            payload = {'schema': 1, 'last_sequence': self._sequence,
                       'events': [asdict(event) for event in self._events]}
        encoded = json.dumps(payload, sort_keys=True, separators=(',', ':')).encode('utf-8')
        digest = hashlib.sha256(encoded).hexdigest()
        envelope = json.dumps({'payload': payload, 'sha256': digest}, sort_keys=True).encode('utf-8')
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as stream:
                temporary = stream.name
                stream.write(envelope)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, target)
        finally:
            if temporary is not None and os.path.exists(temporary):
                os.unlink(temporary)
        return digest


def verify_snapshot(source, expected_digest):
    """Check against an independently retained digest; no authenticity claim."""
    import hashlib
    import hmac
    import json
    from pathlib import Path
    with Path(source).open('rb') as stream:
        raw = stream.read(16 * 1024 * 1024 + 1)
    if len(raw) > 16 * 1024 * 1024:
        raise ValueError('Audit snapshot too large')
    envelope = json.loads(raw)
    payload = envelope['payload']
    encoded = json.dumps(payload, sort_keys=True, separators=(',', ':')).encode('utf-8')
    actual = hashlib.sha256(encoded).hexdigest()
    if not (hmac.compare_digest(actual, expected_digest) and
            hmac.compare_digest(actual, envelope['sha256'])):
        raise ValueError('Audit snapshot digest mismatch')
    return payload
