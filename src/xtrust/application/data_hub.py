"""Fail-closed Data Hub facade; only pure synthetic previews are currently qualified."""
from xtrust.application.execution_policy import ExecutionPolicy, Operation
from xtrust.domain.dataset import Dataset, Role
from xtrust.domain.descriptive import describe
from xtrust.domain.schema import convert_schema, suggest_schema
from xtrust.domain.csv_contract import decode_csv
from xtrust.infrastructure.xlsx_contract import decode_xlsx
from xtrust.infrastructure.parquet_contract import decode_parquet


def summarize(dataset: Dataset):
    """Pure calculation, no storage or user-file access."""
    if type(dataset) is not Dataset:
        raise ValueError('Expected Dataset')
    numeric = {}
    for i, name in enumerate(dataset.columns):
        if dataset.roles[i] in (Role.ID, Role.IGNORE, Role.SENSITIVE):
            continue
        values = tuple(row[i] for row in dataset.rows)
        if any(v is not None for v in values) and all(v is None or type(v) in (int, float) for v in values):
            numeric[name] = describe(values)
    return {'version': dataset.version_hash, 'quality': dataset.quality(), 'numeric': numeric,
            'schema_suggestions': [k.value for k in suggest_schema(dataset)]}


class DataHub:
    """Production operations remain blocked until the isolation gate is qualified."""
    def __init__(self, registry):
        self._registry = registry

    def _authorize(self):
        ExecutionPolicy().authorize(Operation.SCIENTIFIC)

    def import_bytes(self, payload, format, *, delimiter=',', sheet=None):
        self._authorize()
        if format == 'csv':
            dataset = decode_csv(payload, delimiter=delimiter)
        elif format == 'xlsx':
            dataset = decode_xlsx(payload, sheet=sheet)
        elif format == 'parquet':
            dataset = decode_parquet(payload)
        else:
            raise ValueError('Unsupported format')
        return self._registry.put(dataset)

    def revise(self, key, roles, kinds=None):
        self._authorize()
        old = self._registry.read(key)
        revised = Dataset(old.columns, old.rows, roles)
        if kinds is not None:
            revised = convert_schema(revised, kinds)
        return self._registry.put(revised, parent=key)

    def analysis(self, key):
        self._authorize()
        return summarize(self._registry.read(key))

    def plan(self, key, kinds, **options):
        self._authorize()
        from xtrust.domain.split_generation import generate_split
        return generate_split(self._registry.read(key), kinds, **options)

    def card(self, key, kinds, metadata):
        self._authorize()
        from xtrust.domain.hub_operations import data_card
        return data_card(self._registry.read(key), kinds, metadata)

    def compare(self, before, after):
        self._authorize()
        from xtrust.domain.hub_operations import compare_versions
        return compare_versions(self._registry.read(before), self._registry.read(after))

    def mask(self, key, columns):
        self._authorize()
        from xtrust.domain.hub_operations import redact_columns
        masked = redact_columns(self._registry.read(key), columns)
        return self._registry.put(masked, parent=key)

    def constraints(self, key, schema):
        self._authorize()
        from xtrust.domain.hub_operations import check_constraints
        return check_constraints(self._registry.read(key), schema)
