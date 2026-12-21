import unittest
import xml.etree.ElementTree as ET
from xtrust.infrastructure.sandbox_config import build_config


class SandboxConfigTests(unittest.TestCase):
    def test_restrictions(self):
        root = ET.fromstring(build_config(r'C:\stage\input', r'C:\stage\output'))
        for key in ('Networking', 'VGpu', 'AudioInput', 'VideoInput', 'ClipboardRedirection', 'PrinterRedirection'):
            self.assertEqual(root.findtext(key), 'Disable')
        self.assertEqual(root.findtext('ProtectedClient'), 'Enable')
        self.assertIsNone(root.find('LogonCommand'))

    def test_mappings(self):
        root = ET.fromstring(build_config(r'C:\stage\in & data', r'C:\stage\out'))
        mappings = root.findall('MappedFolders/MappedFolder')
        self.assertEqual(len(mappings), 2)
        self.assertEqual(mappings[0].findtext('HostFolder'), r'C:\stage\in & data')
        self.assertEqual([m.findtext('ReadOnly') for m in mappings], ['true', 'false'])

    def test_overlap(self):
        for target in (r'C:\STAGE\INPUT', r'C:\stage\input\child', r'C:\stage'):
            with self.subTest(target=target), self.assertRaises(ValueError):
                build_config(r'C:\stage\input', target)

    def test_invalid_paths(self):
        for path in ('relative', 'C:\\', r'\\server\share\input', r'C:\stage\..\input', r'C:\stage\NUL', r'C:\stage\input:stream'):
            with self.subTest(path=path), self.assertRaises(ValueError):
                build_config(path, r'C:\stage\output')
