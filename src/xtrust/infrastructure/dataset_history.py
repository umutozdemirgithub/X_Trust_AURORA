"""Internal dataset version references, append-only events, and lineage metadata.

SQLite integrity/transaction guarantees only. Not a production security boundary.
"""
from contextlib import closing
import re
from xtrust.domain.artifacts import canonical_json,digest
from xtrust.domain.gates import valid_hash
from xtrust.domain.hub_lineage import trace_lineage
from .dataset_registry import DatasetRegistry

class DatasetHistory:
    def __init__(self,store):
        self.store=store
        self.registry=DatasetRegistry(store)
        with closing(store.connect()) as db, db:
            db.executescript('''
              CREATE TABLE IF NOT EXISTS dataset_refs(name TEXT PRIMARY KEY, head TEXT NOT NULL REFERENCES artifacts(id), event TEXT NOT NULL REFERENCES artifacts(id));
              CREATE TABLE IF NOT EXISTS dataset_tags(name TEXT PRIMARY KEY, target TEXT NOT NULL REFERENCES artifacts(id));
            ''')

    @staticmethod
    def _name(name):
        if type(name) is not str or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,63}',name):
            raise ValueError('Invalid dataset reference name')
        return name

    def head(self,name):
        with closing(self.store.connect()) as db:
            row=db.execute('SELECT head,event FROM dataset_refs WHERE name=?',(self._name(name),)).fetchone()
            if row is None: raise KeyError(name)
            return {'dataset':row[0],'event':row[1]}

    def move(self,name,target,*,expected_event=None):
        """Compare-and-swap ref; rollback is a new event pointing to an old immutable snapshot."""
        name=self._name(name)
        if not valid_hash(target): raise ValueError('Invalid dataset id')
        self.registry.read(target)
        with closing(self.store.connect()) as db, db:
            db.execute('BEGIN IMMEDIATE')
            self.store.read_in_transaction(db,target)
            old=db.execute('SELECT head,event FROM dataset_refs WHERE name=?',(name,)).fetchone()
            if (old[1] if old else None)!=expected_event: raise PermissionError('Stale reference event')
            if old:
                self.store.read_in_transaction(db,old[1])
            payload=canonical_json({'format':'xtrust.dataset.ref-event.v1','name':name,
                'before':old[0] if old else None,'after':target,'previous_event':old[1] if old else None})
            event=self.store.put_in_transaction(db,payload,tuple([target]+([old[1]] if old else [])))
            db.execute('INSERT INTO dataset_refs VALUES (?,?,?) ON CONFLICT(name) DO UPDATE SET head=excluded.head,event=excluded.event',(name,target,event))
            return {'dataset':target,'event':event}

    def tag(self,name,target):
        name=self._name(name)
        self.registry.read(target)
        with closing(self.store.connect()) as db, db:
            db.execute('BEGIN IMMEDIATE')
            self.store.read_in_transaction(db,target)
            db.execute('INSERT INTO dataset_tags VALUES (?,?)',(name,target))
        return target

    def trace(self,key,*,direction='downstream'):
        if not valid_hash(key): raise ValueError('Invalid artifact key')
        with closing(self.store.connect()) as db:
            db.execute('BEGIN')
            self.store.read_in_transaction(db,key)
            edges=db.execute('SELECT parent,child FROM edges LIMIT 10001').fetchall()
            result=trace_lineage(edges,key,direction=direction)
            for node in result['reachable']:
                self.store.read_in_transaction(db,node)
            return result
