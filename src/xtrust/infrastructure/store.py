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
        parents = sorted(set(parents))
        key = digest(canonical_json({"payload":digest(payload),"parents":parents}))
        with closing(self.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            old = db.execute("SELECT payload FROM artifacts WHERE id=?", (key,)).fetchone()
            if old is not None:
                actual = [r[0] for r in db.execute("SELECT parent FROM edges WHERE child=? ORDER BY parent",(key,))]
                if old[0] != payload or actual != parents:
                    raise ValueError("Artifact integrity conflict")
                return key
            db.execute("INSERT INTO artifacts VALUES (?,?)",(key,payload))
            db.executemany("INSERT INTO edges VALUES (?,?)", [(key,p) for p in parents])
        return key
    def read(self, key):
        with closing(self.connect()) as db, db:
            row = db.execute("SELECT payload FROM artifacts WHERE id=?",(key,)).fetchone()
            if row is None:
                raise KeyError(key)
            parents = [r[0] for r in db.execute("SELECT parent FROM edges WHERE child=? ORDER BY parent",(key,))]
            if digest(canonical_json({"payload":digest(row[0]),"parents":parents})) != key:
                raise ValueError("Artifact integrity conflict")
            return row[0]
    def reserve_test(self, dataset, test_identity, protocol):
        for value in (dataset,test_identity,protocol):
            if not isinstance(value,str) or len(value)!=64 or any(c not in "0123456789abcdef" for c in value):
                raise ValueError("Expected canonical SHA-256 identity")
        with closing(self.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("INSERT INTO consumption VALUES (?,?,?)",(dataset,test_identity,protocol))
