import os
import tempfile
import unittest
from pathlib import Path
from xtrust.infrastructure.sandbox_launcher import _bounded_read

class HandleGuardTests(unittest.TestCase):
    def test_exact_limit(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)/'data'; p.write_bytes(b'abc')
            self.assertEqual(_bounded_read(p, 3), b'abc')
            with self.assertRaises(ValueError): _bounded_read(p, 2)

    def test_hardlink(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)/'data'; p.write_bytes(b'abc')
            os.link(p, Path(tmp)/'alias')
            with self.assertRaises(ValueError): _bounded_read(p, 3)
