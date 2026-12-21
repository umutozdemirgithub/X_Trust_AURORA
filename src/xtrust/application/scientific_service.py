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

    def _verified_plan(self, branch, kinds):
        """Bridge verified legacy G01/G02 evidence to the v2.2 train engine.

        Calibration is deliberately not collapsed into validation. Unsupported
        four-way plans are refused rather than changing their meaning.
        """
        from xtrust.domain.dataset import Dataset, Role
        from xtrust.domain.dataset_contract import bind_contract, plan_split
        from xtrust.domain.provenance import Snapshot
        root, tip = self._bound_snapshot(branch)
        controller = self._workflow.controller
        controller.authorize(root, tip, Scope.TRAIN, Purpose.ANALYSIS)
        records = controller.load(root, tip)
        if len(records) != 2 or records[1].gate is not Gate.SPLIT_PLAN:
            raise PermissionError('Verified G02 required')
        c = json.loads(self._store.read(records[0].evidence))
        split = json.loads(self._store.read(records[1].evidence))
        if 'schema_kinds' in c and c['schema_kinds'] != [k.value for k in kinds]:
            raise PermissionError('Verified G01 schema mismatch')
        if split['calibration']:
            raise PermissionError('Four-way split needs dedicated calibration integration')
        raw = self._store.read(root)
        obj = json.loads(raw)
        roles = []
        for name in obj['columns']:
            matches = [role for role, selected in (
                (Role.FEATURE, name in c['features']),
                (Role.TARGET, name in c['targets']),
                (Role.GROUP, name == c.get('group_column')),
                (Role.TIME, name == c.get('time_column')),
                (Role.SENSITIVE, name in c.get('sensitive_columns', [])),
                (Role.ID, name in c.get('id_columns', [])),
            ) if selected]
            if len(matches) > 1:
                raise PermissionError('Conflicting verified roles')
            roles.append(matches[0] if matches else Role.IGNORE)
        data = Dataset(tuple(obj['columns']),tuple(tuple(r) for r in obj['rows']),tuple(roles))
        ids = Snapshot(raw).row_ids
        index = {key:i for i,key in enumerate(ids)}
        parts = [tuple(sorted(index[key] for key in split[name])) for name in ('train','validation','test')]
        plan = plan_split(data,bind_contract(data,kinds),*parts,
                          method={'chronological':'temporal','random':'random','group':'group'}[split['method']])
        return data,plan,records

    def parameterized_analysis(self, branch, kinds, *, method, columns, options=None):
        from xtrust.domain.train_engine import analyze
        data,plan,records=self._verified_plan(branch,kinds)
        result = analyze(data,kinds,plan,method=method,columns=columns,options=options)
        from xtrust.domain.artifacts import digest, canonical_json
        result['payload']['verified_g01'] = records[0].identity
        result['payload']['verified_g02'] = records[1].identity
        result['sha256'] = digest(canonical_json(result['payload']))
        return result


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

    def parameterized_analysis(self, branch, kinds, *, method, columns, options=None):
        self._authorize()
        return super().parameterized_analysis(branch,kinds,method=method,columns=columns,options=options)
