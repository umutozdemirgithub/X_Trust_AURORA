import unittest
from pathlib import Path

class SandboxPreflightContract(unittest.TestCase):
    def test_preflight_never_authorizes(self):
        script = (Path(__file__).resolve().parents[2] / 'packaging' / 'probe_s002_sandbox.ps1').read_text()
        self.assertIn("scientific_access='BLOCKED'", script)
        self.assertIn("$result.status='REVIEW_REQUIRED'", script)
        self.assertNotIn('Start-Process', script)
        self.assertIn('finally', script)
