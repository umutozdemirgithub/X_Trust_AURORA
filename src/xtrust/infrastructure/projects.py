"""Local metadata revisions and recoverable drafts. No scientific authorization."""
import json
from datetime import datetime, timezone
from contextlib import closing
from uuid import uuid4
from xtrust.domain.artifacts import canonical_json, digest
from xtrust.infrastructure.store import Store

MODES = ('Automatic', 'Smart Guided', 'Expert')


def _validate(name, mode, *, draft=False):
    if not isinstance(name, str) or len(name) > 120 or any(ord(c) < 32 for c in name):
        raise ValueError('Invalid project name')
    if (not draft and not name.strip()) or mode not in MODES:
        raise ValueError('Invalid project name or mode')


class Projects:
    def __init__(self, path):
        self.store = Store(path)
        with closing(self.store.connect()) as db, db:
            db.executescript('''CREATE TABLE IF NOT EXISTS projects(id TEXT PRIMARY KEY, head TEXT NOT NULL REFERENCES artifacts(id));
            CREATE TABLE IF NOT EXISTS project_session(slot INTEGER PRIMARY KEY CHECK(slot=1), project TEXT REFERENCES projects(id));
            CREATE TABLE IF NOT EXISTS project_revisions(project TEXT REFERENCES projects(id), revision TEXT REFERENCES artifacts(id), ordinal INTEGER NOT NULL, PRIMARY KEY(project,ordinal), UNIQUE(project,revision));
            CREATE TABLE IF NOT EXISTS project_drafts(project TEXT PRIMARY KEY REFERENCES projects(id), base TEXT NOT NULL REFERENCES artifacts(id), name TEXT NOT NULL, checksum TEXT NOT NULL);''')

    def _record(self, db, key, project):
        item = json.loads(self.store.read_in_transaction(db, key))
        if item['project'] != project:
            raise ValueError('Invalid project revision')
        _validate(item['name'], item['mode'])
        if self.store.parents(db, key) != ([item['parent']] if item['parent'] else []):
            raise ValueError('Project artifact edge mismatch')
        return dict(item, revision=key, label=f"{item['name']} · {item.get('created_utc', 'legacy')[:19]} · {key[:12]}")

    def _history(self, db, project):
        rows = list(db.execute('SELECT revision, ordinal FROM project_revisions WHERE project=? ORDER BY ordinal', (project,)))
        head = db.execute('SELECT head FROM projects WHERE id=?', (project,)).fetchone()
        if not head or not rows or head[0] != rows[-1][0]:
            raise ValueError('Invalid project history')
        records = []
        for i, (key, ordinal) in enumerate(rows):
            if ordinal != i:
                raise ValueError('Broken project revision order')
            record = self._record(db, key, project)
            if record['parent'] != (rows[i-1][0] if i else None):
                raise ValueError('Broken project lineage')
            records.append(record)
        return records

    def _expect(self, db, project, expected):
        current = self._history(db, project)[-1]
        if current['revision'] != expected:
            raise ValueError('STALE project revision; reopen project')
        return current

    @staticmethod
    def _draft_hash(project, base, name):
        return digest(canonical_json(dict(project=project, base=base, name=name)))

    def _write_draft(self, db, project, base, name):
        db.execute('INSERT OR REPLACE INTO project_drafts VALUES (?,?,?,?)',
                   (project, base, name, self._draft_hash(project, base, name)))

    def _read_draft(self, db, current):
        row = db.execute('SELECT base,name,checksum FROM project_drafts WHERE project=?', (current['project'],)).fetchone()
        if row is None:
            return None
        base, name, checksum = row
        if checksum != self._draft_hash(current['project'], base, name):
            raise ValueError('Draft integrity conflict; discard explicitly')
        if base != current['revision']:
            raise ValueError('STALE draft; discard explicitly before editing')
        _validate(name, current['mode'], draft=True)
        return name

    def create(self, name, mode='Smart Guided'):
        with closing(self.store.connect()) as db, db:
            db.execute('BEGIN IMMEDIATE')
            return self._append(db, uuid4().hex, name, mode, None, 0)

    def _append(self, db, project, name, mode, expected, ordinal):
        _validate(name, mode)
        name = name.strip()
        payload = canonical_json(dict(project=project, name=name, mode=mode, parent=expected,
                                      nonce=uuid4().hex, created_utc=datetime.now(timezone.utc).isoformat()))
        key = self.store.put_in_transaction(db, payload, (expected,) if expected else ())
        if expected is None:
            db.execute('INSERT INTO projects VALUES (?,?)', (project, key))
        else:
            db.execute('UPDATE projects SET head=? WHERE id=?', (key, project))
        db.execute('INSERT INTO project_revisions VALUES (?,?,?)', (project, key, ordinal))
        return self._record(db, key, project)

    def save(self, project, name, mode, expected):
        with closing(self.store.connect()) as db, db:
            db.execute('BEGIN IMMEDIATE')
            current = self._expect(db, project, expected)
            self._read_draft(db, current)
            ordinal = db.execute('SELECT COUNT(*) FROM project_revisions WHERE project=?', (project,)).fetchone()[0]
            result = self._append(db, project, name, mode, expected, ordinal)
            db.execute('DELETE FROM project_drafts WHERE project=?', (project,))
            return result

    def save_mode(self, project, mode, expected):
        """Preserve the name draft when committing a mode change."""
        with closing(self.store.connect()) as db, db:
            db.execute('BEGIN IMMEDIATE')
            current = self._expect(db, project, expected)
            draft = self._read_draft(db, current)
            if mode == current['mode']:
                return current
            ordinal = db.execute('SELECT COUNT(*) FROM project_revisions WHERE project=?', (project,)).fetchone()[0]
            result = self._append(db, project, current['name'], mode, expected, ordinal)
            if draft is not None:
                self._write_draft(db, project, result['revision'], draft)
            return result

    def save_draft(self, project, name, expected):
        with closing(self.store.connect()) as db, db:
            db.execute('BEGIN IMMEDIATE')
            current = self._expect(db, project, expected)
            self._read_draft(db, current)
            _validate(name, current['mode'], draft=True)
            if name == current['name']:
                db.execute('DELETE FROM project_drafts WHERE project=?', (project,))
            else:
                self._write_draft(db, project, expected, name)

    def draft(self, project, expected):
        with closing(self.store.connect()) as db, db:
            db.execute('BEGIN')
            return self._read_draft(db, self._expect(db, project, expected))

    def discard_draft(self, project, expected):
        with closing(self.store.connect()) as db, db:
            db.execute('BEGIN IMMEDIATE')
            self._expect(db, project, expected)
            db.execute('DELETE FROM project_drafts WHERE project=?', (project,))

    def history(self, project):
        with closing(self.store.connect()) as db, db:
            db.execute('BEGIN')
            return self._history(db, project)

    def open(self, project):
        return self.history(project)[-1]

    def list(self):
        with closing(self.store.connect()) as db, db:
            db.execute('BEGIN')
            ids = [r[0] for r in db.execute('SELECT id FROM projects ORDER BY id')]
            return [self._history(db, p)[-1] for p in ids]

    def restore(self, project, revision, expected):
        with closing(self.store.connect()) as db, db:
            db.execute('BEGIN IMMEDIATE')
            records = self._history(db, project)
            if records[-1]['revision'] != expected:
                raise ValueError('STALE project revision; reopen project')
            old = next((r for r in records if r['revision'] == revision), None)
            if old is None:
                raise ValueError('Unknown project revision')
            if db.execute('SELECT 1 FROM project_drafts WHERE project=?', (project,)).fetchone():
                raise ValueError('Save or discard draft before restoring')
            return self._append(db, project, old['name'], old['mode'], expected, len(records))

    def remember(self, project):
        with closing(self.store.connect()) as db, db:
            db.execute('BEGIN IMMEDIATE')
            if project is not None:
                self._history(db, project)
            db.execute('DELETE FROM project_session')
            if project is not None:
                db.execute('INSERT INTO project_session VALUES (1,?)', (project,))

    def recover(self):
        with closing(self.store.connect()) as db, db:
            db.execute('BEGIN')
            row = db.execute('SELECT project FROM project_session WHERE slot=1').fetchone()
            return self._history(db, row[0])[-1] if row else None

    def lineage(self, project):
        return [{'revision': r['revision'], 'parent': r['parent']} for r in self.history(project)]
