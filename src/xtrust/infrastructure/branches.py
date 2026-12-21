"""Append-only branch snapshots and shared row reservations in one registry."""
from contextlib import closing
from uuid import uuid4
from xtrust.domain.gates import valid_hash

class BranchRegistry:
    def __init__(self, store):
        self.store = store
        with closing(store.connect()) as db, db:
            db.executescript('''
            CREATE TABLE IF NOT EXISTS branches(id TEXT PRIMARY KEY, parent TEXT REFERENCES branches(id), root TEXT NOT NULL, snapshot TEXT REFERENCES artifacts(id));
            CREATE TABLE IF NOT EXISTS consumed_rows(row_id TEXT PRIMARY KEY, branch TEXT NOT NULL REFERENCES branches(id), protocol TEXT NOT NULL);
            ''')

    def create(self, root, parent=None, snapshot=None):
        if not valid_hash(root):
            raise ValueError('Invalid root')
        key = uuid4().hex
        with closing(self.store.connect()) as db, db:
            db.execute('BEGIN IMMEDIATE')
            if parent is not None:
                row = db.execute('SELECT root FROM branches WHERE id=?',(parent,)).fetchone()
                if row is None or row[0] != root:
                    raise ValueError('Parent root mismatch')
            db.execute('INSERT INTO branches VALUES (?,?,?,?)',(key,parent,root,snapshot))
        return key

    def reserve_rows(self, branch, rows, protocol):
        rows = tuple(rows)
        if not rows or not all(valid_hash(x) for x in rows) or len(set(rows)) != len(rows) or not valid_hash(protocol):
            raise ValueError('Invalid reservation')
        with closing(self.store.connect()) as db, db:
            db.execute('BEGIN IMMEDIATE')
            db.executemany('INSERT INTO consumed_rows VALUES (?,?,?)',[(r,branch,protocol) for r in rows])
