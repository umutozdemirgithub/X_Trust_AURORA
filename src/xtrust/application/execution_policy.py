"""Fail-closed foundation policy; no OS isolation is claimed or enabled."""
from dataclasses import dataclass
from enum import Enum

class Operation(str, Enum):
    DIAGNOSTIC = 'diagnostic'
    SCIENTIFIC = 'scientific'

@dataclass(frozen=True)
class ExecutionPolicy:
    timeout_seconds: float = 20.0
    def authorize(self, operation: Operation) -> None:
        if operation is not Operation.DIAGNOSTIC:
            raise PermissionError('Scientific worker disabled pending verified OS isolation')
