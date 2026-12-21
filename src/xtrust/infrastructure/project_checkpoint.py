"""Bounded portable project METADATA checkpoint, never scientific authorization.

No SQL from input, no untrusted archive extraction, no replacement of an
existing project. Expected SHA must be retained independently of the file.
"""
import json
import os
import re
import tempfile
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from xtrust.domain.artifacts import canonical_json, digest
from xtrust.domain.gates import valid_hash
from xtrust.infrastructure.projects import _validate

MAX_BYTES = 2 * 1024 * 1024
MAX_REVISIONS = 1000
SCOPE = "PROJECT_METADATA_ONLY"


def _unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("Duplicate JSON key")
        obj[key] = value
    return obj


def _id(value):
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{32}", value) is not None


def _utc():
    return datetime.now(timezone.utc).isoformat()


def validate(raw, expected):
    if not valid_hash(expected) or len(raw) > MAX_BYTES or digest(raw) != expected:
        raise ValueError("Checkpoint SHA-256 or size mismatch")
    try:
        obj = json.loads(raw, object_pairs_hook=_unique_object)
        if canonical_json(obj) != raw:
            raise ValueError("Noncanonical checkpoint")
        if set(obj) != {"schema", "scope", "project", "revisions", "draft"} or type(obj["schema"]) is not int or obj["schema"] != 1 or obj["scope"] != SCOPE or not _id(obj["project"]):
            raise ValueError("Unsupported checkpoint schema or scope")
        revisions = obj["revisions"]
        if not isinstance(revisions, list) or not 1 <= len(revisions) <= MAX_REVISIONS:
            raise ValueError("Invalid revision count")
        parent = None
        for item in revisions:
            if set(item) != {"revision", "payload"}:
                raise ValueError("Invalid revision envelope")
            payload = item["payload"]
            if set(payload) != {"project", "name", "mode", "parent", "nonce", "created_utc"} or payload["project"] != obj["project"] or payload["parent"] != parent or not _id(payload["nonce"]):
                raise ValueError("Invalid revision lineage")
            _validate(payload["name"], payload["mode"])
            dt = datetime.fromisoformat(payload["created_utc"])
            if dt.utcoffset() is None:
                raise ValueError("Revision timestamp must be timezone-aware")
            actual = digest(canonical_json({"payload": digest(canonical_json(payload)), "parents": [parent] if parent else []}))
            if item["revision"] != actual:
                raise ValueError("Revision digest mismatch")
            parent = actual
        if obj["draft"] is not None:
            _validate(obj["draft"], revisions[-1]["payload"]["mode"], draft=True)
        return obj
    except (AttributeError, KeyError, TypeError, RecursionError) as exc:
        raise ValueError("Malformed checkpoint") from exc


def read_checkpoint(path, expected):
    path = Path(path)
    if path.is_symlink() or not path.is_file():
        raise ValueError("Checkpoint must be a regular file")
    with path.open("rb") as stream:
        raw = stream.read(MAX_BYTES + 1)
    return validate(raw, expected)


def publish_new(path, raw):
    """Atomic publication without replacing an existing checkpoint."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        # Local NTFS and POSIX support hard links; unsupported FS fails closed.
        try:
            os.link(temporary, path)
        except FileExistsError:
            if path.is_symlink() or not path.is_file():
                raise ValueError("Checkpoint destination is not a regular file")
            with path.open("rb") as stream:
                if stream.read(MAX_BYTES + 1) != raw:
                    raise ValueError("Checkpoint content-address collision")
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def source_match(expected_commit, expected_tree, remote_commit, remote_tree,
                 expected_archive, drive_archive):
    """Compare independently obtained identities; never fetch or authorize."""
    def git_id(v):
        return isinstance(v, str) and re.fullmatch(r"[0-9a-f]{40}", v) is not None
    if not all(git_id(v) for v in (expected_commit, expected_tree, remote_commit, remote_tree)) or not all(valid_hash(v) for v in (expected_archive, drive_archive)):
        return "BLOCKED"
    return "MATCH" if (expected_commit, expected_tree, expected_archive) == (remote_commit, remote_tree, drive_archive) else "CONFLICT"


class ProjectCheckpoints:
    def __init__(self, projects):
        self.projects = projects
        self.store = projects.store
        with closing(self.store.connect()) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS checkpoint_journal(
                id TEXT PRIMARY KEY, operation TEXT NOT NULL, state TEXT NOT NULL,
                started_utc TEXT NOT NULL, ended_utc TEXT, digest TEXT)""")

    def _begin(self, operation):
        key = uuid4().hex
        with closing(self.store.connect()) as db, db:
            db.execute("INSERT INTO checkpoint_journal VALUES (?,?,?,?,?,?)",
                       (key, operation, "STARTED", _utc(), None, None))
        return key

    def _finish(self, key, state, fingerprint=None):
        with closing(self.store.connect()) as db, db:
            db.execute("UPDATE checkpoint_journal SET state=?, ended_utc=?, digest=? WHERE id=? AND state='STARTED'",
                       (state, _utc(), fingerprint, key))

    def pending_count(self):
        with closing(self.store.connect()) as db:
            return db.execute("SELECT COUNT(*) FROM checkpoint_journal WHERE state='STARTED'").fetchone()[0]

    def export(self, project, expected_revision, directory):
        key = self._begin("EXPORT")
        try:
            with closing(self.store.connect()) as db, db:
                db.execute("BEGIN")
                records = self.projects._history(db, project)
                if records[-1]["revision"] != expected_revision:
                    raise ValueError("STALE project revision")
                if len(records) > MAX_REVISIONS:
                    raise ValueError("Checkpoint revision limit exceeded")
                revisions = [{"revision": r["revision"], "payload": json.loads(self.store.read_in_transaction(db, r["revision"]))} for r in records]
                raw = canonical_json({"schema":1,"scope":SCOPE,"project":project,"revisions":revisions,
                                      "draft":self.projects._read_draft(db, records[-1])})
            fingerprint = digest(raw)
            validate(raw, fingerprint)
            path = Path(directory) / ("project-" + fingerprint + ".json")
            publish_new(path, raw)
            read_checkpoint(path, fingerprint)
        except Exception:
            self._finish(key, "FAILED")
            raise
        self._finish(key, "COMPLETED", fingerprint)
        return path, fingerprint

    def dry_run(self, path, expected):
        obj = read_checkpoint(path, expected)
        with closing(self.store.connect()) as db:
            existing = db.execute("SELECT 1 FROM projects WHERE id=?", (obj["project"],)).fetchone()
        if existing:
            raise ValueError("Project already exists; restore refuses overwrite")
        return {"project":obj["project"], "revisions":len(obj["revisions"]), "scope":SCOPE, "sha256":expected}

    def restore(self, path, expected):
        obj = read_checkpoint(path, expected)
        key = self._begin("RESTORE")
        try:
            with closing(self.store.connect()) as db, db:
                db.execute("BEGIN IMMEDIATE")
                project = obj["project"]
                if db.execute("SELECT 1 FROM projects WHERE id=?", (project,)).fetchone():
                    raise ValueError("Project already exists; restore refuses overwrite")
                previous = None
                for ordinal, item in enumerate(obj["revisions"]):
                    revision = self.store.put_in_transaction(db, canonical_json(item["payload"]), (previous,) if previous else ())
                    if revision != item["revision"]:
                        raise ValueError("Revision integrity mismatch")
                    if ordinal == 0:
                        db.execute("INSERT INTO projects VALUES (?,?)", (project,revision))
                    else:
                        db.execute("UPDATE projects SET head=? WHERE id=?", (revision, project))
                    db.execute("INSERT INTO project_revisions VALUES (?,?,?)", (project,revision,ordinal))
                    previous = revision
                if obj["draft"] is not None:
                    self.projects._write_draft(db, project, previous, obj["draft"])
                result = self.projects._history(db, project)[-1]
                self.projects._read_draft(db, result)
                # Journal commit is atomic with restored revision publication.
                db.execute("UPDATE checkpoint_journal SET state='COMPLETED', ended_utc=?, digest=? WHERE id=?", (_utc(),expected,key))
        except Exception:
            self._finish(key, "FAILED")
            raise
        return result
