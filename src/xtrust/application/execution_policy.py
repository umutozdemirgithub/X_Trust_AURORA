"""Fail-closed foundation policy; no OS isolation is claimed or enabled."""
from dataclasses import dataclass
from enum import Enum
import math

class Operation(str, Enum):
    DIAGNOSTIC = 'diagnostic'
    SCIENTIFIC = 'scientific'

@dataclass(frozen=True)
class ExecutionPolicy:
    timeout_seconds: float = 20.0
    heartbeat_seconds: float = 5.0

    def __post_init__(self):
        for value in (self.timeout_seconds, self.heartbeat_seconds):
            if type(value) not in (int, float) or not math.isfinite(value) or value <= 0:
                raise ValueError('Invalid execution deadline')
        if self.heartbeat_seconds > self.timeout_seconds:
            raise ValueError('Heartbeat exceeds execution deadline')

    def authorize(self, operation: Operation) -> None:
        if operation is not Operation.DIAGNOSTIC:
            raise PermissionError('Scientific worker disabled pending verified OS isolation')
