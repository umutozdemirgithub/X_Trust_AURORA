"""Local transactional registry. Not an authorization boundary for arbitrary SQL clients."""
import sqlite3
from contextlib import closing
from pathlib import Path
from xtrust.domain.artifacts import digest, canonical_json

class Store:
    def __init__(self, path: Path):
        self.path = path
        with closing(self.connect()) as db, db:
            db.execute("PRAGMA journal_mode=WAL")
            db.executescript("""
            CREATE TABLE IF NOT EXISTS artifacts(id TEXT PRIMARY KEY, payload BLOB NOT NULL);
            CREATE TABLE IF NOT EXISTS edges(child TEXT REFERENCES artifacts(id), parent TEXT REFERENCES artifacts(id), PRIMARY KEY(child,parent));
            CREATE TABLE IF NOT EXISTS consumption(dataset TEXT NOT NULL, test_identity TEXT NOT NULL, protocol TEXT NOT NULL, PRIMARY KEY(dataset,test_identity));
            """)
    def connect(self):
        db = sqlite3.connect(self.path, timeout=10)
        db.execute("PRAGMA foreign_keys=ON")
        return db
    def put(self, payload: bytes, parents=()):
        with closing(self.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            return self.put_in_transaction(db, payload, parents)

    def put_in_transaction(self, db, payload: bytes, parents=()):
        """Join the caller's transaction; never commit independently."""
        if not db.in_transaction:
            raise ValueError("Active transaction required")
        parents = sorted(set(parents))
        key = digest(canonical_json({"payload":digest(payload),"parents":parents}))
        old = db.execute("SELECT payload FROM artifacts WHERE id=?", (key,)).fetchone()
        if old is not None:
            if self.read_in_transaction(db, key) != payload or self.parents(db, key) != parents:
                raise ValueError("Artifact integrity conflict")
            return key
        db.execute("INSERT INTO artifacts VALUES (?,?)",(key,payload))
        db.executemany("INSERT INTO edges VALUES (?,?)", [(key,p) for p in parents])
        return key

    @staticmethod
    def parents(db, key):
        return [r[0] for r in db.execute("SELECT parent FROM edges WHERE child=? ORDER BY parent",(key,))]

    def read_in_transaction(self, db, key):
        row = db.execute("SELECT payload FROM artifacts WHERE id=?",(key,)).fetchone()
        if row is None:
            raise KeyError(key)
        if digest(canonical_json({"payload":digest(row[0]),"parents":self.parents(db, key)})) != key:
            raise ValueError("Artifact integrity conflict")
        return row[0]

    def read(self, key):
        with closing(self.connect()) as db, db:
            db.execute("BEGIN")
            return self.read_in_transaction(db, key)

    def reserve_test(self, dataset, test_identity, protocol):
        for value in (dataset,test_identity,protocol):
            if not isinstance(value,str) or len(value)!=64 or any(c not in "0123456789abcdef" for c in value):
                raise ValueError("Expected canonical SHA-256 identity")
        with closing(self.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("INSERT INTO consumption VALUES (?,?,?)",(dataset,test_identity,protocol))
