import io
import unittest
import zipfile
from xtrust.infrastructure.archive_guard import inspect_zip
from xtrust.application.execution_policy import ExecutionPolicy

class SecurityTests(unittest.TestCase):
    def archive(self, names):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as z:
            for name, value in names:
                z.writestr(name.replace("\\", "~"), value)
        # Inject literal backslashes into both ZIP headers after writing.
        # Windows ZipInfo normalizes separators during construction.
        if any("\\" in name for name, _ in names):
            buf = io.BytesIO(buf.getvalue().replace(b"a~b", b"a\\b"))
        buf.seek(0)
        return buf

    def test_valid(self):
        self.assertEqual(inspect_zip(self.archive([('folder/a.txt', b'abc')])), (1,3))

    def test_unsafe_paths(self):
        for name in ('../a','/a','C:/a','a\\b','a/../b','NUL.txt','a.','a:stream'):
            with self.subTest(name=name), self.assertRaises(ValueError):
                inspect_zip(self.archive([(name,b'x')]))

    def test_case_collision(self):
        with self.assertRaises(ValueError):
            inspect_zip(self.archive([('A',b'a'),('a',b'b')]))

    def test_expansion(self):
        with self.assertRaises(ValueError):
            inspect_zip(self.archive([('a',b'0'*100000)]))

    def test_total(self):
        with self.assertRaises(ValueError):
            inspect_zip(self.archive([('a',b'123')]),max_bytes=2)

    def test_count(self):
        with self.assertRaises(ValueError):
            inspect_zip(self.archive([('a',b'a'),('b',b'b')]),max_entries=1)

    def test_invalid_deadlines(self):
        for value in (0,-1,float('nan'),float('inf'),True):
            with self.subTest(value=value), self.assertRaises(ValueError):
                ExecutionPolicy(timeout_seconds=value)

    def test_heartbeat_order(self):
        with self.assertRaises(ValueError):
            ExecutionPolicy(timeout_seconds=1,heartbeat_seconds=2)

    def test_file_directory_collision(self):
        for names in [('A', 'a/b'), ('a/b', 'A')]:
            with self.subTest(names=names), self.assertRaises(ValueError):
                inspect_zip(self.archive([(n,b'x') for n in names]))

    def test_explicit_directory(self):
        self.assertEqual(inspect_zip(self.archive([('a/',b''),('a/b',b'x')])), (2,1))

    def test_directory_payload(self):
        with self.assertRaises(ValueError):
            inspect_zip(self.archive([('a/',b'x')]))
