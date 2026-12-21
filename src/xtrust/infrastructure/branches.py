"""Append-only branch snapshots and shared row reservations in one registry."""
import json
from contextlib import closing
from uuid import uuid4
from xtrust.domain.gates import valid_hash, Gate, GateRecord
from xtrust.domain.artifacts import canonical_json

class BranchRegistry:
    def __init__(self, store):
        self.store = store
        with closing(store.connect()) as db, db:
            db.executescript('''
            CREATE TABLE IF NOT EXISTS branches(id TEXT PRIMARY KEY, parent TEXT REFERENCES branches(id), root TEXT NOT NULL, snapshot TEXT REFERENCES artifacts(id));
            CREATE TABLE IF NOT EXISTS consumed_rows(row_id TEXT PRIMARY KEY, branch TEXT NOT NULL REFERENCES branches(id), protocol TEXT NOT NULL);
            ''')

    def _tip(self, root, key):
        if key is None:
            return ()
        raw = self.store.read(key)
        tip = json.loads(raw)
        if not isinstance(tip, list) or len(tip) > 7 or not all(valid_hash(x) for x in tip):
            raise ValueError('Invalid snapshot')
        if raw != canonical_json(tip):
            raise ValueError('Noncanonical snapshot')
        previous = root
        for index, artifact in enumerate(tip, 1):
            item = json.loads(self.store.read(artifact))
            record = GateRecord(Gate(item['gate']), item['dependency'], item['evidence'], item['passed'])
            if int(record.gate) != index or record.dependency != previous or not record.passed:
                raise ValueError('Broken snapshot lineage')
            previous = record.identity
        return tuple(tip)

    def create(self, root, parent=None, snapshot=None):
        if not valid_hash(root):
            raise ValueError('Invalid root')
        key = uuid4().hex
        with closing(self.store.connect()) as db, db:
            db.execute('BEGIN IMMEDIATE')
            if parent is not None:
                row = db.execute('SELECT root,snapshot FROM branches WHERE id=?',(parent,)).fetchone()
                if row is None or row[0] != root:
                    raise ValueError('Parent root mismatch')
                old = self._tip(root, row[1])
                if snapshot is None:
                    snapshot = row[1]
                new = self._tip(root, snapshot)
                if new[:len(old)] != old or len(new) > len(old) + 1:
                    raise ValueError('Snapshot must preserve parent prefix')
            elif snapshot is not None:
                raise ValueError('Root branch must start empty')
            db.execute('INSERT INTO branches VALUES (?,?,?,?)',(key,parent,root,snapshot))
        return key

    def reserve_rows(self, branch, rows, protocol):
        rows = tuple(rows)
        if not rows or not all(valid_hash(x) for x in rows) or len(set(rows)) != len(rows) or not valid_hash(protocol):
            raise ValueError('Invalid reservation')
        with closing(self.store.connect()) as db, db:
            db.execute('BEGIN IMMEDIATE')
            db.executemany('INSERT INTO consumed_rows VALUES (?,?,?)',[(r,branch,protocol) for r in rows])
