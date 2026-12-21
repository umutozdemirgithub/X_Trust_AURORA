"""Pure dataset role, schema, immutable binding and split specifications.

No production read, write, or OS-isolation authorization is exposed here.
A split PLAN must not be mistaken for a trusted G02 split decision.
"""
from dataclasses import dataclass
import math
from .artifacts import canonical_json, digest
from .dataset import Dataset, Role
from .schema import Kind

@dataclass(frozen=True)
class DatasetContract:
    dataset_hash: str
    schema_hash: str
    role_hash: str
    contract_hash: str
    features: tuple[str, ...]
    targets: tuple[str, ...]
    id_columns: tuple[str, ...]
    group_columns: tuple[str, ...]
    time_columns: tuple[str, ...]
    sensitive_columns: tuple[str, ...]


def bind_contract(data: Dataset, kinds: tuple[Kind, ...]) -> DatasetContract:
    if type(data) is not Dataset or type(kinds) is not tuple or len(kinds) != len(data.columns) or any(type(k) is not Kind for k in kinds):
        raise ValueError('Invalid dataset/schema')
    by_role = lambda r: tuple(c for c, role in zip(data.columns, data.roles) if role is r)
    if len(by_role(Role.TARGET)) > 64 or set(by_role(Role.FEATURE)).intersection(by_role(Role.TARGET)):
        raise ValueError('Invalid role conflict')
    schema_hash = digest(canonical_json([(name, kind.value) for name, kind in zip(data.columns, kinds)]))
    role_hash = digest(canonical_json([(name, role.value) for name, role in zip(data.columns, data.roles)]))
    contract_hash = digest(canonical_json({'data': data.data_hash, 'schema': schema_hash, 'roles': role_hash}))
    return DatasetContract(data.data_hash, schema_hash, role_hash, contract_hash,
                           by_role(Role.FEATURE), by_role(Role.TARGET), by_role(Role.ID),
                           by_role(Role.GROUP), by_role(Role.TIME), by_role(Role.SENSITIVE))


@dataclass(frozen=True)
class SplitPlan:
    contract_hash: str
    train: tuple[int, ...]
    validation: tuple[int, ...]
    test: tuple[int, ...]
    method: str
    seed: int | None
    split_hash: str
    trusted: bool = False  # NEVER automatically become trusted on plan construction.


def plan_split(data: Dataset, contract: DatasetContract, train, validation, test, *, method: str, seed: int | None = None) -> SplitPlan:
    """Validate disjoint row-index plans; group/time restrictions enforce hard boundaries.

    SPLIT PLAN ONLY: G02 and holdout access still require separate trusted evidence.
    """
    if type(data) is not Dataset or type(contract) is not DatasetContract or contract.dataset_hash != data.data_hash:
        raise ValueError('Stale dataset binding')
    if type(method) is not str or method not in ('random','stratified','group','temporal','rolling'):
        raise ValueError('Unsupported split method')
    if seed is not None and (type(seed) is not int or not 0 <= seed < 2**64):
        raise ValueError('Invalid seed')
    partitions = []
    for seq in (train, validation, test):
        if type(seq) not in (list, tuple) or any(type(i) is not int or i < 0 or i >= len(data.rows) for i in seq):
            raise ValueError('Invalid partition indices')
        values = tuple(seq)
        if len(set(values)) != len(values):
            raise ValueError('Repeated observation in partition')
        partitions.append(values)
    a, b, c = partitions
    if not a or not b or not c or len(set(a+b+c)) != len(a)+len(b)+len(c) or set(a+b+c) != set(range(len(data.rows))):
        raise ValueError('Split overlap, empty partition or omitted rows')
    if method == 'group':
        if len(contract.group_columns) != 1: raise ValueError('Exactly one group column required')
        gi=data.columns.index(contract.group_columns[0])
        groups=[{data.rows[i][gi] for i in part} for part in partitions]
        if any(None in g for g in groups) or (groups[0]&groups[1] or groups[0]&groups[2] or groups[1]&groups[2]):
            raise ValueError('Group leakage or missing group')
    if method in ('temporal','rolling'):
        if len(contract.time_columns) != 1: raise ValueError('Exactly one time column required')
        ti=data.columns.index(contract.time_columns[0]); time=[r[ti] for r in data.rows]
        if any(v is None or type(v) not in (int,float,str) for v in time): raise ValueError('Missing or invalid timestamps')
        if not all(time[i] <= time[j] for i,j in zip(sorted(a)[:-1],sorted(a)[1:])):
            raise ValueError('Train time nonmonotonic')
        try:
            if not (max(time[i] for i in a) < min(time[i] for i in b) and max(time[i] for i in b) < min(time[i] for i in c)):
                raise ValueError('Temporal leakage or tied boundary')
        except TypeError as exc: raise ValueError('Incomparable timestamps') from exc
    payload = {'contract':contract.contract_hash,'method':method,'seed':seed,'train':a,'validation':b,'test':c}
    return SplitPlan(contract.contract_hash,a,b,c,method,seed,digest(canonical_json(payload)))


def require_train_only(data: Dataset, plan: SplitPlan, contract: DatasetContract, indices) -> tuple[tuple, ...]:
    """Internal synthetic computation: rejects all validation/test rows, even if supplied mixed."""
    if type(data) is not Dataset or type(plan) is not SplitPlan or type(contract) is not DatasetContract or plan.contract_hash != contract.contract_hash or contract.dataset_hash != data.data_hash:
        raise PermissionError('Stale split or dataset')
    try:
        expected = plan_split(data, contract, plan.train, plan.validation, plan.test, method=plan.method, seed=plan.seed)
    except (ValueError, TypeError, IndexError) as exc:
        raise PermissionError("Invalid split plan") from exc
    if expected != plan:
        raise PermissionError("Altered split plan")
    if type(indices) not in (list, tuple) or any(type(i) is not int for i in indices):
        raise PermissionError('Invalid analysis indices')
    if not set(indices).issubset(set(plan.train)):
        raise PermissionError('Train-only analysis violated')
    return tuple(data.rows[i] for i in indices)
