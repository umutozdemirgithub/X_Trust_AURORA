import json
import tempfile
import unittest
from pathlib import Path
from contextlib import closing
from unittest.mock import patch

from xtrust.domain.artifacts import canonical_json, digest
from xtrust.infrastructure.projects import Projects
from xtrust.infrastructure.project_checkpoint import ProjectCheckpoints, validate, source_match, publish_new, read_checkpoint


class CheckpointTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.projects = Projects(self.root / "origin.db")
        self.service = ProjectCheckpoints(self.projects)
        self.first = self.projects.create("Solar")
        self.last = self.projects.save(self.first["project"], "Wind", "Expert", self.first["revision"])
        self.projects.save_draft(self.last["project"], "Draft", self.last["revision"])
        self.path, self.sha = self.service.export(self.last["project"], self.last["revision"], self.root / "exports")

    def target(self):
        return ProjectCheckpoints(Projects(self.root / "target.db"))

    def test_exact_roundtrip_and_draft(self):
        target = self.target()
        self.assertEqual(target.dry_run(self.path, self.sha)["revisions"], 2)
        self.assertEqual(target.projects.list(), [])
        restored = target.restore(self.path, self.sha)
        self.assertEqual(restored["revision"], self.last["revision"])
        self.assertEqual(target.projects.history(restored["project"]), self.projects.history(restored["project"]))
        self.assertEqual(target.projects.draft(restored["project"], restored["revision"]), "Draft")
        self.assertEqual(target.pending_count(), 0)

    def test_existing_refuses_overwrite(self):
        with self.assertRaises(ValueError):
            self.service.dry_run(self.path, self.sha)
        with self.assertRaises(ValueError):
            self.service.restore(self.path, self.sha)
        self.assertEqual(self.projects.open(self.last["project"]), self.last)

    def test_hash_mismatch(self):
        with self.assertRaises(ValueError):
            self.target().restore(self.path, "0"*64)

    def test_rehashed_invalid_lineage(self):
        obj = json.loads(self.path.read_bytes())
        obj["revisions"][1]["payload"]["parent"] = None
        raw = canonical_json(obj)
        with self.assertRaises(ValueError):
            validate(raw, digest(raw))

    def test_rehashed_scientific_scope(self):
        obj = json.loads(self.path.read_bytes())
        obj["scope"] = "SCIENTIFIC"
        raw = canonical_json(obj)
        with self.assertRaises(ValueError):
            validate(raw, digest(raw))

    def test_duplicate_keys(self):
        raw = b'{"schema":1,"schema":1}'
        with self.assertRaises(ValueError):
            validate(raw, digest(raw))

    def test_stale_export(self):
        with self.assertRaises(ValueError):
            self.service.export(self.first["project"], self.first["revision"], self.root)

    def test_idempotent_content_address(self):
        path, sha = self.service.export(self.last["project"], self.last["revision"], self.root / "exports")
        self.assertEqual((path,sha),(self.path,self.sha))

    def test_no_overwrite(self):
        p = self.root / "collision.json"
        p.write_bytes(b"old")
        with self.assertRaises(ValueError):
            publish_new(p, b"new")
        self.assertEqual(p.read_bytes(), b"old")

    def test_failed_restore_rollback_and_ledger_preserved(self):
        t = self.target()
        t.store.reserve_test("1"*64,"2"*64,"3"*64)
        with patch.object(t.projects, "_write_draft", side_effect=RuntimeError("injected")):
            with self.assertRaises(RuntimeError):
                t.restore(self.path,self.sha)
        self.assertEqual(t.projects.list(),[])
        with self.assertRaises(Exception):
            t.store.reserve_test("1"*64,"2"*64,"3"*64)
        with closing(t.store.connect()) as db:
            self.assertEqual(db.execute("SELECT state FROM checkpoint_journal").fetchone()[0],"FAILED")

    def test_journal_survives_reopen(self):
        self.service._begin("EXPORT")
        reopened = ProjectCheckpoints(Projects(self.root / "origin.db"))
        self.assertEqual(reopened.pending_count(),1)

    def test_source_match_fail_closed(self):
        a,b,c = "a"*40,"b"*40,"c"*64
        self.assertEqual(source_match(a,b,a,b,c,c),"MATCH")
        self.assertEqual(source_match(a,b,None,b,c,c),"BLOCKED")
        self.assertEqual(source_match(a,b,b,b,c,c),"CONFLICT")

    def test_bounded_read(self):
        p=self.root/"huge.json"
        p.write_bytes(b"x" * (2*1024*1024+1))
        with self.assertRaises(ValueError):
            read_checkpoint(p, digest(p.read_bytes()))

    def test_bridge_export_and_dry_run(self):
        from xtrust.ui.project_bridge import ProjectBridge
        b=ProjectBridge(self.projects)
        self.assertTrue(b.open(self.last["project"]))
        self.assertTrue(b.exportCheckpoint())
        target=ProjectBridge(self.target().projects)
        self.assertFalse(target.restoreCheckpoint(b.checkpointPath,b.checkpointDigest))
        self.assertTrue(target.dryRunCheckpoint(b.checkpointPath,b.checkpointDigest))
        self.assertTrue(target.restoreCheckpoint(b.checkpointPath,b.checkpointDigest))
        self.assertEqual(len(target.projects),1)

    def test_native_checkpoint_probe(self):
        import os, subprocess, sys
        receipt = self.root / "probe.json"
        proc = subprocess.run([sys.executable,"-m","xtrust"], env=dict(os.environ,
                              QT_QPA_PLATFORM="offscreen", XTRUST_CHECKPOINT_RECEIPT=str(receipt)),
                              capture_output=True,timeout=30)
        self.assertEqual(proc.returncode,0,proc.stderr.decode(errors="replace"))
        self.assertTrue(json.loads(receipt.read_text())["roundtrip"])
