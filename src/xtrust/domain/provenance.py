"""Canonical tabular snapshot provenance; not a raw-data access boundary."""
import json
from xtrust.domain.artifacts import canonical_json, digest
from xtrust.domain.validation import data_contract, split_plan


class Snapshot:
    def __init__(self, payload: bytes):
        data = json.loads(payload)
        columns = data['columns']
        rows = data['rows']
        if not isinstance(columns, list) or not columns or not all(isinstance(c, str) and c.strip() for c in columns) or len(set(columns)) != len(columns):
            raise ValueError('Invalid columns')
        if not isinstance(rows, list) or not rows or any(not isinstance(r, list) or len(r) != len(columns) for r in rows):
            raise ValueError('Invalid rows')
        self._payload = canonical_json({'columns': columns, 'rows': rows})

    @property
    def identity(self):
        return digest(self._payload)

    @property
    def row_ids(self):
        data = json.loads(self._payload)
        # Identical records deliberately share an identity for conservative leakage detection.
        return tuple(digest(canonical_json(dict(zip(data['columns'], row)))) for row in data['rows'])

    def verify_contract(self, payload):
        if not data_contract(payload):
            return False
        contract = json.loads(payload)
        return contract['dataset'] == self.identity and contract['columns'] == json.loads(self._payload)['columns']

    def verify_split(self, payload, contract_payload):
        if not self.verify_contract(contract_payload) or not split_plan(payload):
            return False
        plan = json.loads(payload)
        # Duplicate rows must be resolved before this strict split representation is used.
        ids = self.row_ids
        if not (plan['dataset'] == self.identity and plan['contract'] == digest(canonical_json(json.loads(contract_payload)))
                and len(ids) == len(set(ids)) and set(plan['rows']) == set(ids)):
            return False
        method = plan['method']
        if method == 'random':
            return True
        contract = json.loads(contract_payload)
        data = json.loads(self._payload)
        role, field = ('group_column', 'groups') if method == 'group' else ('time_column', 'timestamps')
        column = contract.get(role)
        if not isinstance(column, str) or column not in data['columns'] or column in contract['targets']:
            return False
        index = data['columns'].index(column)
        values = [row[index] for row in data['rows']]
        if method == 'group':
            if not all(isinstance(v, str) and v.strip() for v in values):
                return False
        elif not all(type(v) is int for v in values):
            return False
        return plan[field] == dict(zip(ids, values))
