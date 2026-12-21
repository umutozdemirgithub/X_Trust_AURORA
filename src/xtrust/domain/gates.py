"""Gate chain contracts. Evidence must be issued by trusted validators, not UI."""
from dataclasses import dataclass
from enum import IntEnum, Enum
from xtrust.domain.artifacts import canonical_json, digest

class Gate(IntEnum):
    DATA_CONTRACT = 1
    SPLIT_PLAN = 2
    PROTOCOL = 3
    CHAMPION = 4
    FINAL_LOCK = 5
    FINAL_EVALUATION = 6
    ARCHIVE = 7

def valid_hash(value: str) -> bool:
    return isinstance(value, str) and len(value) == 64 and all(c in "0123456789abcdef" for c in value)

@dataclass(frozen=True)
class GateRecord:
    gate: Gate
    dependency: str
    evidence: str
    passed: bool
    def __post_init__(self):
        if not isinstance(self.gate, Gate) or not valid_hash(self.dependency) or not valid_hash(self.evidence) or type(self.passed) is not bool:
            raise ValueError("Invalid gate record")
    @property
    def identity(self):
        return digest(canonical_json({"gate":int(self.gate),"dependency":self.dependency,"evidence":self.evidence,"passed":self.passed}))

def verified_prefix(records: tuple[GateRecord, ...], root: str, evidence_check) -> int:
    if not valid_hash(root):
        raise ValueError("Invalid workflow root")
    previous = root
    count = 0
    for record in records:
        if count == 7 or int(record.gate) != count + 1 or record.dependency != previous or not record.passed:
            break
        if evidence_check(record) is not True:
            break
        previous = record.identity
        count += 1
    return count

class Scope(str, Enum):
    STRUCTURE = "STRUCTURE"
    TRAIN = "TRAIN"
    VALIDATION = "VALIDATION"
    CALIBRATION = "CALIBRATION"
    TEST = "TEST"

class Purpose(str, Enum):
    ANALYSIS = "ANALYSIS"
    TRAINING = "TRAINING"
    SELECTION = "SELECTION"
    CALIBRATION = "CALIBRATION"
    FINAL_EVALUATION = "FINAL_EVALUATION"

def ordinary_access(scope: Scope, purpose: Purpose, prefix: int) -> bool:
    if type(prefix) is not int or not 0 <= prefix <= 7 or not isinstance(scope, Scope) or not isinstance(purpose, Purpose):
        return False
    if scope is Scope.STRUCTURE:
        return purpose is Purpose.ANALYSIS
    if scope is Scope.TRAIN:
        return (purpose is Purpose.ANALYSIS and prefix >= 2) or (purpose is Purpose.TRAINING and prefix >= 3)
    if scope is Scope.VALIDATION:
        return purpose is Purpose.SELECTION and prefix >= 3
    # Dedicated calibration and final-test services are not implemented.
    return False
