import hashlib
import os
from contextlib import contextmanager
from unittest.mock import Mock, patch
import tempfile
import unittest
from pathlib import Path
from xtrust.infrastructure.sandbox_staging import stage_probe
from xtrust.infrastructure.sandbox_launcher import verify_stage, _bounded_read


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


    def test_bounded_read_uses_actual_file_size_not_max_budget(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'small.bin'
            path.write_bytes(b'probe')
            fdopen = os.fdopen
            calls = []

            @contextmanager
            def tracked(fd, mode):
                with fdopen(fd, mode) as stream:
                    proxy = Mock(wraps=stream)
                    calls.append(proxy)
                    yield proxy

            with patch('xtrust.infrastructure.sandbox_launcher.os.fdopen', tracked):
                self.assertEqual(_bounded_read(path, 256_000_000), b'probe')
            calls[0].read.assert_called_once_with(6)

    def test_bounded_read_rejects_over_budget(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'large.bin'
            path.write_bytes(b'12345')
            with self.assertRaises(ValueError):
                _bounded_read(path, 4)

    def test_bounded_read_still_detects_growth(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'changing.bin'
            path.write_bytes(b'probe')
            fdopen = os.fdopen

            @contextmanager
            def growing(fd, mode):
                with fdopen(fd, mode) as stream:
                    proxy = Mock(wraps=stream)
                    def read(size):
                        with path.open('ab') as writer:
                            writer.write(b'!')
                        return stream.read(size)
                    proxy.read.side_effect = read
                    yield proxy

            with patch('xtrust.infrastructure.sandbox_launcher.os.fdopen', growing):
                with self.assertRaisesRegex(ValueError, 'File changed'):
                    _bounded_read(path, 256_000_000)
