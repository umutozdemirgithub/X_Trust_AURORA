"""Application-level workflow policy; no raw data access is provided."""
import json
from xtrust.domain.gates import Gate, GateRecord, Scope, Purpose, verified_prefix, ordinary_access, valid_hash
from xtrust.domain.artifacts import canonical_json
from xtrust.infrastructure.store import Store

class WorkflowController:
    def __init__(self, store: Store, validators):
        self.store = store
        self.validators = dict(validators)

    def _verify(self, record):
        validator = self.validators.get(record.gate)
        if validator is None:
            return False
        try:
            return validator(self.store.read(record.evidence)) is True
        except (ValueError, KeyError):
            return False

    def load(self, root, tip=None):
        if not valid_hash(root):
            raise ValueError("Invalid root")
        records = []
        previous = root
        # tip is an explicit ordered immutable snapshot, not a mutable branch head.
        for key in tip or ():
            raw = json.loads(self.store.read(key))
            record = GateRecord(Gate(raw["gate"]),raw["dependency"],raw["evidence"],raw["passed"])
            if record.dependency != previous:
                raise ValueError("Broken lineage")
            records.append(record)
            previous = record.identity
        return tuple(records)

    def append(self, root, tip, gate, evidence):
        records = self.load(root, tip)
        count = verified_prefix(records, root, self._verify)
        if count != len(records) or count >= 7 or not isinstance(gate, Gate) or int(gate) != count + 1:
            raise PermissionError("Gate sequence invalid or stale")
        previous = records[-1].identity if records else root
        record = GateRecord(gate, previous, evidence, True)
        if not self._verify(record):
            raise PermissionError("Scientific evidence not verified")
        payload = canonical_json({"gate":int(gate),"dependency":previous,"evidence":evidence,"passed":True})
        key = self.store.put(payload, (evidence, *tuple(tip)[-1:]))
        return (*tip, key)

    def authorize(self, root, tip, scope: Scope, purpose: Purpose):
        records = self.load(root, tip)
        count = verified_prefix(records, root, self._verify)
        if count != len(records) or not ordinary_access(scope,purpose,count):
            raise PermissionError("Scope locked or stale")
