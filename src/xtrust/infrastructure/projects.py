"""Local project metadata and append-only revisions in the shared registry.
No scientific gate can be advanced by project metadata operations.
"""
import json
from datetime import datetime, timezone
from contextlib import closing
from uuid import uuid4
from xtrust.domain.artifacts import canonical_json
from xtrust.infrastructure.store import Store

MODES = ('Automatic', 'Smart Guided', 'Expert')

class Projects:
    def __init__(self, path):
        self.store = Store(path)
        with closing(self.store.connect()) as db, db:
            db.executescript('''CREATE TABLE IF NOT EXISTS projects(id TEXT PRIMARY KEY, head TEXT NOT NULL REFERENCES artifacts(id));
            CREATE TABLE IF NOT EXISTS project_session(slot INTEGER PRIMARY KEY CHECK(slot=1), project TEXT REFERENCES projects(id));
            CREATE TABLE IF NOT EXISTS project_revisions(project TEXT REFERENCES projects(id), revision TEXT REFERENCES artifacts(id), ordinal INTEGER NOT NULL, PRIMARY KEY(project,ordinal), UNIQUE(project,revision));''')

    def _record(self, key, project):
        item = json.loads(self.store.read(key))
        if item['project'] != project or item['mode'] not in MODES:
            raise ValueError('Invalid project revision')
        return dict(item, revision=key, label=f"{item['name']} · {item.get('created_utc', 'legacy')[:19]} · {key[:12]}")

    def create(self, name, mode='Smart Guided'):
        project = uuid4().hex
        return self._save(project, name, mode, None)

    def _save(self, project, name, mode, expected):
        name = name.strip()
        if not name or len(name)>120 or any(ord(c)<32 for c in name) or mode not in MODES:
            raise ValueError('Invalid project name or mode')
        payload = canonical_json(dict(project=project,name=name,mode=mode,parent=expected,nonce=uuid4().hex,created_utc=datetime.now(timezone.utc).isoformat()))
        key = self.store.put(payload, (expected,) if expected else ())
        with closing(self.store.connect()) as db, db:
            db.execute('BEGIN IMMEDIATE')
            row = db.execute('SELECT head FROM projects WHERE id=?',(project,)).fetchone()
            if expected is None:
                if row: raise ValueError('Project already exists')
                db.execute('INSERT INTO projects VALUES (?,?)',(project,key))
            else:
                if not row or row[0]!=expected: raise ValueError('STALE project revision')
                self._record(expected,project)
                db.execute('UPDATE projects SET head=? WHERE id=?',(key,project))
            ordinal=db.execute('SELECT COUNT(*) FROM project_revisions WHERE project=?',(project,)).fetchone()[0]
            db.execute('INSERT INTO project_revisions VALUES (?,?,?)',(project,key,ordinal))
        return self._record(key,project)

    def save(self, project, name, mode, expected):
        if not expected: raise ValueError('Expected revision required')
        return self._save(project,name,mode,expected)

    def history(self, project):
        with closing(self.store.connect()) as db:
            keys=[r[0] for r in db.execute('SELECT revision FROM project_revisions WHERE project=? ORDER BY ordinal',(project,))]
            head=db.execute('SELECT head FROM projects WHERE id=?',(project,)).fetchone()
        if not head or not keys or head[0]!=keys[-1]: raise ValueError('Invalid project history')
        records=[self._record(k,project) for k in keys]
        for i,r in enumerate(records):
            if r['parent']!=(keys[i-1] if i else None): raise ValueError('Broken project lineage')
        return records

    def open(self, project):
        return self.history(project)[-1]

    def list(self):
        with closing(self.store.connect()) as db:
            ids=[r[0] for r in db.execute('SELECT id FROM projects ORDER BY id')]
        return [self.open(p) for p in ids]

    def restore(self, project, revision, expected):
        records=self.history(project)
        old=next((r for r in records if r['revision']==revision),None)
        if old is None: raise ValueError('Unknown project revision')
        return self.save(project,old['name'],old['mode'],expected)

    def remember(self, project):
        if project is not None: self.open(project)
        with closing(self.store.connect()) as db, db:
            db.execute('DELETE FROM project_session')
            if project is not None: db.execute('INSERT INTO project_session VALUES (1,?)',(project,))

    def recover(self):
        with closing(self.store.connect()) as db:
            row=db.execute('SELECT project FROM project_session WHERE slot=1').fetchone()
        return self.open(row[0]) if row else None

    def lineage(self, project):
        return [{'revision': r['revision'], 'parent': r['parent']} for r in self.history(project)]
