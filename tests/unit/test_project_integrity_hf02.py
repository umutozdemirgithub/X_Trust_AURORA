import json
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from xtrust.domain.artifacts import canonical_json
from xtrust.infrastructure.projects import Projects


class ProjectIntegrityTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / 'projects.db'
        self.projects = Projects(self.path)
        self.a = self.projects.create('Solar')

    def count(self):
        with closing(self.projects.store.connect()) as db:
            return db.execute('SELECT COUNT(*) FROM artifacts').fetchone()[0]

    def test_stale_write_never_creates_orphan(self):
        a = self.a
        self.projects.save(a['project'], 'PV', 'Expert', a['revision'])
        before = self.count()
        with self.assertRaises(ValueError):
            self.projects.save(a['project'], 'Old', 'Expert', a['revision'])
        self.assertEqual(self.count(), before)

    def test_insert_failure_rolls_back_artifact_and_head(self):
        a = self.a
        with closing(self.projects.store.connect()) as db, db:
            db.execute("CREATE TRIGGER reject_revision BEFORE INSERT ON project_revisions BEGIN SELECT RAISE(ABORT, 'injected'); END")
        with self.assertRaises(sqlite3.IntegrityError):
            self.projects.save(a['project'], 'PV', 'Expert', a['revision'])
        self.assertEqual(self.count(), 1)
        self.assertEqual(self.projects.open(a['project']), a)

    def test_draft_persists_without_revision(self):
        a = self.a
        self.projects.remember(a['project'])
        self.projects.save_draft(a['project'], 'Güneş', a['revision'])
        reopened = Projects(self.path)
        self.assertEqual(reopened.recover(), a)
        self.assertEqual(reopened.draft(a['project'], a['revision']), 'Güneş')
        self.assertEqual(self.count(), 1)

    def test_empty_draft_allowed_but_not_committed(self):
        a = self.a
        self.projects.save_draft(a['project'], '', a['revision'])
        self.assertEqual(self.projects.draft(a['project'], a['revision']), '')
        with self.assertRaises(ValueError):
            self.projects.save(a['project'], '', 'Expert', a['revision'])
        self.assertEqual(self.projects.draft(a['project'], a['revision']), '')

    def test_commit_removes_draft(self):
        a = self.a
        self.projects.save_draft(a['project'], 'PV', a['revision'])
        b = self.projects.save(a['project'], 'PV', 'Expert', a['revision'])
        self.assertIsNone(self.projects.draft(a['project'], b['revision']))
        self.assertEqual(b['name'], 'PV')

    def test_mode_change_keeps_draft_and_commits_only_mode(self):
        a = self.a
        self.projects.save_draft(a['project'], 'PV', a['revision'])
        b = self.projects.save_mode(a['project'], 'Expert', a['revision'])
        self.assertEqual(b['name'], 'Solar')
        self.assertEqual(b['mode'], 'Expert')
        self.assertEqual(self.projects.draft(a['project'], b['revision']), 'PV')

    def test_draft_isolation(self):
        a, b = self.a, self.projects.create('Wind')
        self.projects.save_draft(a['project'], 'PV', a['revision'])
        self.assertIsNone(self.projects.draft(b['project'], b['revision']))
        self.projects.remember(b['project'])
        self.assertEqual(self.projects.draft(a['project'], a['revision']), 'PV')

    def test_discard_and_revert_to_saved_name(self):
        a = self.a
        for action in (lambda: self.projects.discard_draft(a['project'], a['revision']),
                       lambda: self.projects.save_draft(a['project'], a['name'], a['revision'])):
            self.projects.save_draft(a['project'], 'PV', a['revision'])
            action()
            self.assertIsNone(self.projects.draft(a['project'], a['revision']))
        self.assertEqual(self.count(), 1)

    def test_restore_requires_draft_resolution(self):
        a = self.a
        b = self.projects.save(a['project'], 'PV', 'Expert', a['revision'])
        self.projects.save_draft(a['project'], 'New', b['revision'])
        with self.assertRaises(ValueError):
            self.projects.restore(a['project'], a['revision'], b['revision'])
        self.projects.discard_draft(a['project'], b['revision'])
        c = self.projects.restore(a['project'], a['revision'], b['revision'])
        self.assertEqual(c['name'], a['name'])
        self.assertEqual(c['parent'], b['revision'])

    def test_corrupt_draft_blocks_overwrite_until_discard(self):
        a = self.a
        self.projects.save_draft(a['project'], 'PV', a['revision'])
        with closing(self.projects.store.connect()) as db, db:
            db.execute("UPDATE project_drafts SET name='Tamper'")
        for action in (lambda: self.projects.draft(a['project'], a['revision']),
                       lambda: self.projects.save_draft(a['project'], 'Retry', a['revision']),
                       lambda: self.projects.save(a['project'], 'Retry', 'Expert', a['revision']),
                       lambda: self.projects.save_mode(a['project'], 'Expert', a['revision'])):
            with self.assertRaises(ValueError):
                action()
        self.projects.discard_draft(a['project'], a['revision'])
        self.assertIsNone(self.projects.draft(a['project'], a['revision']))

    def test_stale_draft_actor_cannot_modify_new_revision(self):
        a = self.a
        b = self.projects.save_mode(a['project'], 'Expert', a['revision'])
        with self.assertRaises(ValueError):
            self.projects.save_draft(a['project'], 'Old', a['revision'])
        self.assertIsNone(self.projects.draft(a['project'], b['revision']))

    def test_revision_ordinal_tampering_detected(self):
        a = self.a
        with closing(self.projects.store.connect()) as db, db:
            db.execute('UPDATE project_revisions SET ordinal=9')
        with self.assertRaises(ValueError):
            self.projects.open(a['project'])

    def test_valid_hash_wrong_parent_edge_detected(self):
        a = self.a
        payload = json.loads(self.projects.store.read(a['revision']))
        payload['parent'] = a['revision']
        forged = self.projects.store.put(canonical_json(payload))
        with closing(self.projects.store.connect()) as db, db:
            db.execute('INSERT INTO project_revisions VALUES (?,?,1)', (a['project'], forged))
            db.execute('UPDATE projects SET head=? WHERE id=?', (forged, a['project']))
        with self.assertRaises(ValueError):
            self.projects.open(a['project'])

    def test_open_checks_all_ancestors(self):
        a = self.a
        self.projects.save(a['project'], 'PV', 'Expert', a['revision'])
        with closing(self.projects.store.connect()) as db, db:
            db.execute('UPDATE artifacts SET payload=? WHERE id=?', (b'corrupt', a['revision']))
        with self.assertRaises(ValueError):
            self.projects.open(a['project'])

    def test_reject_control_characters_before_stripping(self):
        with self.assertRaises(ValueError):
            self.projects.create('Solar\n')
