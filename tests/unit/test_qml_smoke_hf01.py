import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

class QmlSmokeHF01Tests(unittest.TestCase):
    def test_native_qml_loads_in_subprocess(self):
        with tempfile.TemporaryDirectory() as directory:
            receipt = Path(directory) / "smoke.json"
            env = dict(os.environ, XTRUST_SMOKE_RECEIPT=str(receipt), QT_QPA_PLATFORM="offscreen")
            result = subprocess.run([sys.executable, "-m", "xtrust"], env=env,
                                    capture_output=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stderr.decode(errors="replace"))
            self.assertTrue(receipt.is_file())
            self.assertGreater(json.loads(receipt.read_text(encoding="utf-8"))["width"], 0)
