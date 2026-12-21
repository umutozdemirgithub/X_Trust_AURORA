"""Focused regression using the actual source namespace, without mocking packages."""
import sys
from pathlib import Path
import json
import unittest
import importlib

root = Path(__file__).resolve().parents[1]
src = root / 'src'
sys.path.insert(0, str(src))
# The repository has a legacy root-level namespace. Exclude the root itself.
sys.path[:] = [p for p in sys.path if Path(p or '.').resolve() != root]
for name in ('xtrust.domain', 'xtrust.application', 'xtrust.infrastructure'):
    module = importlib.import_module(name)
    if not Path(module.__file__).resolve().is_relative_to(src):
        raise RuntimeError(f'Wrong source: {module.__file__}')
    print(name, module.__file__, flush=True)
suite = unittest.defaultTestLoader.discover(str(root/'tests'/'unit'), pattern='test_s002*.py')
result = unittest.TextTestRunner(verbosity=2).run(suite)
counts = dict(total=result.testsRun, failures=len(result.failures), errors=len(result.errors), skipped=len(result.skipped), expected_failures=len(result.expectedFailures), unexpected_successes=len(result.unexpectedSuccesses))
Path(sys.argv[1]).write_text(json.dumps(counts, indent=2), encoding='utf-8')
sys.exit(0 if result.wasSuccessful() and not result.skipped and not result.expectedFailures and result.testsRun == 199 else 1)
