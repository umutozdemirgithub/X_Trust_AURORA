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
        return (plan['dataset'] == self.identity and plan['contract'] == digest(canonical_json(json.loads(contract_payload)))
                and len(ids) == len(set(ids)) and set(plan['rows']) == set(ids)
                and plan['method'] == 'random')
        # Group/time provenance is intentionally denied until derived from trusted columns.
