"""Persistent fixed-fixture snapshots. Not a production vault or OS boundary."""
import hashlib
import json
import sqlite3
from pathlib import Path

_FIXTURES = {'baseline': [{'feature': 1, 'target': 0}], 'revised': [{'feature': 2, 'target': 0}]}

class SyntheticStore:
    def __init__(self, path: Path):
        self.path = path
        with sqlite3.connect(path) as db:
            db.execute('CREATE TABLE IF NOT EXISTS snapshots (sha TEXT PRIMARY KEY, payload BLOB NOT NULL)')

    def save_fixture(self, name: str) -> str:
        if name not in _FIXTURES:
            raise ValueError('Only fixed synthetic fixtures are allowed')
        payload = json.dumps(_FIXTURES[name], sort_keys=True, separators=(',', ':')).encode()
        sha = hashlib.sha256(payload).hexdigest()
        with sqlite3.connect(self.path) as db:
            db.execute('INSERT OR IGNORE INTO snapshots VALUES (?, ?)', (sha, payload))
        self.read(sha)
        return sha

    def read(self, sha: str):
        with sqlite3.connect(self.path) as db:
            row = db.execute('SELECT payload FROM snapshots WHERE sha = ?', (sha,)).fetchone()
        if row is None:
            raise KeyError(sha)
        payload = row[0]
        if not isinstance(payload, bytes) or hashlib.sha256(payload).hexdigest() != sha:
            raise ValueError('Snapshot integrity failure')
        if payload not in [json.dumps(v, sort_keys=True, separators=(',', ':')).encode() for v in _FIXTURES.values()]:
            raise ValueError('Non-fixture payload rejected')
        return json.loads(payload)
