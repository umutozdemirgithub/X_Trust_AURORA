"""Snapshot-bound gate verification. Higher scientific gates remain locked."""
from xtrust.domain.gates import Gate
from xtrust.domain.provenance import Snapshot
from xtrust.application.workflow import WorkflowController


class TrustedWorkflow(WorkflowController):
    def __init__(self, store, dataset_key):
        super().__init__(store, {})
        self.dataset_key = dataset_key

    def _check_chain(self, root, records):
        if root != self.dataset_key:
            return False
        try:
            snapshot = Snapshot(self.store.read(root))
            contract = None
            for index, record in enumerate(records, 1):
                if int(record.gate) != index or not record.passed:
                    return False
                payload = self.store.read(record.evidence)
                if record.gate == Gate.DATA_CONTRACT:
                    if not snapshot.verify_contract(payload):
                        return False
                    contract = payload
                elif record.gate == Gate.SPLIT_PLAN:
                    if contract is None or not snapshot.verify_split(payload, contract):
                        return False
                else:
                    return False
            return True
        except (ValueError, KeyError, TypeError, AttributeError):
            return False

    def append(self, root, tip, gate, evidence):
        from xtrust.domain.gates import GateRecord
        from xtrust.domain.artifacts import canonical_json
        records = self.load(root, tip)
        if not isinstance(gate, Gate) or int(gate) != len(records)+1:
            raise PermissionError('Invalid gate order')
        previous = records[-1].identity if records else root
        record = GateRecord(gate, previous, evidence, True)
        if not self._check_chain(root, (*records, record)):
            raise PermissionError('Unverified scientific provenance')
        key = self.store.put(canonical_json(dict(gate=int(gate),dependency=previous,evidence=evidence,passed=True)), (root,evidence,*tuple(tip)[-1:]))
        return (*tip,key)

    def authorize(self, root, tip, scope, purpose):
        from xtrust.domain.gates import ordinary_access
        records = self.load(root, tip)
        if not self._check_chain(root, records) or not ordinary_access(scope,purpose,len(records)):
            raise PermissionError('Scope locked or provenance invalid')
