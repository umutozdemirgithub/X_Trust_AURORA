"""Branch-bound analysis facade. No training, calibration or test export."""
import json
from xtrust.application.trusted import TrustedWorkflow
from xtrust.application.branch_workflow import BranchWorkflow
from xtrust.infrastructure.branches import BranchRegistry
from xtrust.domain.gates import Gate, Scope, Purpose


class _BranchAnalysisCore:
    def __init__(self, store, dataset_key):
        self._store = store
        self._root = dataset_key
        self._workflow = BranchWorkflow(BranchRegistry(store), TrustedWorkflow(store, dataset_key))

    def start(self):
        from xtrust.domain.provenance import Snapshot
        Snapshot(self._store.read(self._root))
        return self._workflow.registry.create(self._root)

    def advance(self, branch, gate, evidence):
        self._bound_snapshot(branch)
        return self._workflow.advance(branch, gate, evidence)

    def _bound_snapshot(self, branch):
        root, tip = self._workflow.snapshot(branch)
        if root != self._root:
            raise PermissionError("Foreign dataset branch")
        return root, tip

    def training_analysis_rows(self, branch):
        root, tip = self._bound_snapshot(branch)
        controller = self._workflow.controller
        controller.authorize(root, tip, Scope.TRAIN, Purpose.ANALYSIS)
        records = controller.load(root, tip)
        if len(records) != 2 or records[1].gate is not Gate.SPLIT_PLAN:
            raise PermissionError('Split required')
        plan = json.loads(self._store.read(records[1].evidence))
        raw = self._store.read(root)
        from xtrust.domain.provenance import Snapshot
        data = json.loads(raw)
        allowed = set(plan['train'])
        return tuple(tuple(row) for key, row in zip(Snapshot(raw).row_ids, data['rows']) if key in allowed)


class ScientificService(_BranchAnalysisCore):
    """Production facade: deny before reading any scientific artifact."""
    @staticmethod
    def _authorize():
        from xtrust.application.execution_policy import ExecutionPolicy, Operation
        ExecutionPolicy().authorize(Operation.SCIENTIFIC)

    def start(self):
        self._authorize()
        return super().start()

    def advance(self, branch, gate, evidence):
        self._authorize()
        return super().advance(branch, gate, evidence)

    def training_analysis_rows(self, branch):
        self._authorize()
        return super().training_analysis_rows(branch)
