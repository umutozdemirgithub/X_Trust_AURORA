"""Internal dataset persistence primitive; not exposed to UI or worker dispatch.
Only trusted synthetic fixtures may use this until scientific isolation is qualified.
"""
import json
from xtrust.domain.dataset import Dataset, Role
from xtrust.domain.artifacts import canonical_json
from .store import Store

class DatasetRegistry:
    def __init__(self, store: Store):
        self.store = store

    def put(self, dataset: Dataset, parent: str | None = None) -> str:
        if type(dataset) is not Dataset:
            raise ValueError('Expected Dataset')
        if parent is not None:
            self.read(parent)
        payload = canonical_json({'format': 'xtrust.dataset.v1', 'columns': dataset.columns,
                                  'rows': dataset.rows, 'roles': [r.value for r in dataset.roles],
                                  'version': dataset.version_hash})
        return self.store.put(payload, () if parent is None else (parent,))

    def read(self, key: str) -> Dataset:
        payload = self.store.read(key)
        if len(payload) > 16_000_000:
            raise ValueError('Dataset payload budget exceeded')
        obj = json.loads(payload)
        if type(obj) is not dict or set(obj) != {'format','columns','rows','roles','version'} or obj['format'] != 'xtrust.dataset.v1':
            raise ValueError('Invalid dataset artifact')
        if any(type(obj[k]) is not list for k in ('columns','rows','roles')) or any(type(r) is not list for r in obj['rows']):
            raise ValueError('Invalid dataset shape')
        dataset = Dataset(tuple(obj['columns']), tuple(tuple(r) for r in obj['rows']), tuple(Role(r) for r in obj['roles']))
        if dataset.version_hash != obj['version'] or canonical_json(obj) != payload:
            raise ValueError('Dataset integrity conflict')
        return dataset
