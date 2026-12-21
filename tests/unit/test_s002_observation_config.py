import base64
import unittest
from unittest.mock import patch
from pathlib import Path
import xml.etree.ElementTree as ET
from xtrust.infrastructure.sandbox_launcher import prepare_observation_config

class ObservationConfigTests(unittest.TestCase):
    def test_fixed_script_roundtrip(self):
        with patch('xtrust.infrastructure.sandbox_launcher.prepare_windows_config', return_value=b'<Configuration><Networking>Disable</Networking></Configuration>'):
            root=ET.fromstring(prepare_observation_config(Path('unused'), 'Write-Host "synthetic"'))
            self.assertEqual(root.findtext('Networking'),'Disable')
            self.assertEqual(base64.b64decode(root.findtext('LogonCommand/Command').split()[-1]).decode('utf-16-le'),'Write-Host "synthetic"')
    def test_size_guard(self):
        for value in ('', 'x'*8193, None):
            with self.assertRaises(ValueError): prepare_observation_config(Path('unused'),value)
