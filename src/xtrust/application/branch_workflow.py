"""Immutable workflow snapshots backed by the shared branch registry."""
import json
from contextlib import closing
from xtrust.domain.artifacts import canonical_json


class BranchWorkflow:
    def __init__(self, registry, controller):
        if registry.store is not controller.store:
            raise ValueError('Shared store required')
        self.registry = registry
        self.controller = controller

    def snapshot(self, branch):
        with closing(self.registry.store.connect()) as db:
            row = db.execute('SELECT root,snapshot FROM branches WHERE id=?', (branch,)).fetchone()
        if row is None:
            raise KeyError(branch)
        root, key = row
        tip = tuple(json.loads(self.registry.store.read(key))) if key else ()
        self.controller.load(root, tip)
        return root, tip

    def advance(self, branch, gate, evidence):
        root, tip = self.snapshot(branch)
        updated = self.controller.append(root, tip, gate, evidence)
        key = self.registry.store.put(canonical_json(updated), updated)
        return self.registry.create(root, parent=branch, snapshot=key)

    def authorize(self, branch, scope, purpose):
        root, tip = self.snapshot(branch)
        self.controller.authorize(root, tip, scope, purpose)
