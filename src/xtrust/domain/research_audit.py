"""Local append-only research receipt journal; integrity checks, not OS isolation."""
import sqlite3
from contextlib import closing
import json
import hashlib
from datetime import datetime, timezone
from .research_planner import run_fixture, _canonical

class ResearchJournal:
    def __init__(self, path):
        self.path = path
        with closing(sqlite3.connect(path)) as db, db:
            db.execute('CREATE TABLE IF NOT EXISTS receipts (seq INTEGER PRIMARY KEY, payload TEXT NOT NULL, previous TEXT NOT NULL, digest TEXT NOT NULL)')
    @staticmethod
    def _digest(previous, payload):
        return hashlib.sha256((previous + payload).encode()).hexdigest()
    def append(self, record):
        payload = _canonical(record)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute('BEGIN IMMEDIATE')
            previous = self._verify(db)
            digest = self._digest(previous, payload)
            db.execute('INSERT INTO receipts(payload,previous,digest) VALUES (?,?,?)', (payload,previous,digest))
        return digest
    def _verify(self, db):
        previous = '0'*64
        for seq,payload,link,digest in db.execute('SELECT seq,payload,previous,digest FROM receipts ORDER BY seq'):
            if link != previous or digest != self._digest(previous,payload):
                raise ValueError(f'Journal integrity failure at {seq}')
            previous = digest
        return previous
    def verify(self):
        with closing(sqlite3.connect(self.path)) as db, db:
            return self._verify(db)
    def verify_record(self, anchor, record):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute('BEGIN')
            self._verify(db)
            row = db.execute('SELECT payload FROM receipts WHERE digest=?', (anchor,)).fetchone()
            if row is None or row[0] != _canonical(record):
                raise ValueError('Receipt not found in verified journal')

    def verify_completion(self, anchor, run_id, result_digest):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute('BEGIN')
            self._verify(db)
            row = db.execute('SELECT payload FROM receipts WHERE digest=?', (anchor,)).fetchone()
            if row is None:
                raise ValueError('Unknown completion anchor')
            record = json.loads(row[0])
            if (record.get('status'), record.get('run_id'), record.get('result_digest')) != ('completed', run_id, result_digest):
                raise ValueError('Completion mismatch')

    def verify_anchor(self, expected):
        """Compare against an independently retained journal head."""
        if self.verify() != expected:
            raise ValueError('External journal head mismatch')
        return expected

    def run_synthetic(self, plan, inputs):
        base = dict(plan_digest=plan.digest, scope='SYNTHETIC_FIXTURE_ONLY', timestamp=datetime.now(timezone.utc).isoformat())
        self.append(dict(base,status='started'))
        try:
            result = run_fixture(plan, inputs)
            # Do not persist raw data or result values.
            result_hash = hashlib.sha256(_canonical(result).encode()).hexdigest()
        except Exception as exc:
            self.append(dict(base,status='failed',error_type=type(exc).__name__))
            raise
        self.append(dict(base,status='completed',result_digest=result_hash))
        return result
