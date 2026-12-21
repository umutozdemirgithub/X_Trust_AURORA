import hashlib
import tempfile
import unittest
from pathlib import Path
from xtrust.infrastructure.sandbox_staging import stage_probe
from xtrust.infrastructure.sandbox_launcher import verify_stage


class LauncherTests(unittest.TestCase):
    def test_valid(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = stage_probe(Path(tmp), b'probe')
            self.assertEqual(verify_stage(root), hashlib.sha256(b'probe').hexdigest())

    def test_tamper(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = stage_probe(Path(tmp), b'probe')
            (root / 'input' / 'probe.bin').write_bytes(b'changed')
            with self.assertRaises(ValueError):
                verify_stage(root)

    def test_extra_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = stage_probe(Path(tmp), b'probe')
            (root / 'input' / 'secret').touch()
            with self.assertRaises(ValueError):
                verify_stage(root)

    def test_stale_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = stage_probe(Path(tmp), b'probe')
            (root / 'output' / 'evidence.json').touch()
            with self.assertRaises(ValueError):
                verify_stage(root)
