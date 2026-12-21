import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from xtrust.infrastructure.sandbox_staging import stage_probe


class StagingTests(unittest.TestCase):
    def test_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = stage_probe(Path(tmp), b'synthetic')
            manifest = json.loads((root / 'manifest.json').read_text())
            self.assertEqual(manifest['sha256'], hashlib.sha256(b'synthetic').hexdigest())
            self.assertEqual(manifest['purpose'], 'SYNTHETIC_ONLY')
            self.assertEqual((root / 'input/probe.bin').read_bytes(), b'synthetic')
            self.assertEqual(list((root / 'output').iterdir()), [])

    def test_unique(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertNotEqual(stage_probe(Path(tmp), b'a'), stage_probe(Path(tmp), b'a'))

    def test_invalid_payload(self):
        with tempfile.TemporaryDirectory() as tmp:
            for payload in (b'', b'x' * 65537, 'text'):
                with self.assertRaises(ValueError):
                    stage_probe(Path(tmp), payload)
            self.assertEqual(list(Path(tmp).iterdir()), [])

    def test_missing_parent(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                stage_probe(Path(tmp) / 'missing', b'a')
