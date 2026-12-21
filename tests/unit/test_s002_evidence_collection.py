import tempfile
import unittest
from pathlib import Path
from xtrust.infrastructure.sandbox_staging import stage_probe
from xtrust.infrastructure.sandbox_launcher import collect_evidence, verify_stage

class CollectionTests(unittest.TestCase):
    def test_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = stage_probe(Path(tmp), b'probe')
            with self.assertRaises(ValueError):
                collect_evidence(root, verify_stage(root))

    def test_oversized(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = stage_probe(Path(tmp), b'probe')
            digest = verify_stage(root)
            (root / 'output' / 'evidence.json').write_bytes(b'x' * 8193)
            with self.assertRaises(ValueError):
                collect_evidence(root, digest)

    def test_duplicate_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = stage_probe(Path(tmp), b'probe')
            path = root / 'manifest.json'
            path.write_text(path.read_text().replace('"schema": 1', '"schema": 1, "schema": 1'))
            with self.assertRaises(ValueError):
                verify_stage(root)
