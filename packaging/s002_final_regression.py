"""Run the focused suite from src and preserve accurate skip accounting."""
import importlib, json, sys, unittest
from pathlib import Path
root=Path(__file__).resolve().parents[1]
src=root/'src'
sys.path[:]=[str(src)]+[p for p in sys.path if Path(p or '.').resolve()!=root]
for name in ('xtrust.domain','xtrust.application','xtrust.infrastructure'):
    if not Path(importlib.import_module(name).__file__).resolve().is_relative_to(src):
        raise RuntimeError('Wrong source namespace')
if __name__ == '__main__':
    suite=unittest.defaultTestLoader.discover(str(root/'tests/unit'),pattern='test_s002*.py')
    r=unittest.TextTestRunner(verbosity=2).run(suite)
    counts=dict(total=r.testsRun,passed=r.testsRun-len(r.failures)-len(r.errors)-len(r.skipped)-len(r.expectedFailures)-len(r.unexpectedSuccesses),
                failures=len(r.failures),errors=len(r.errors),skipped=len(r.skipped),expected_failures=len(r.expectedFailures),unexpected_successes=len(r.unexpectedSuccesses),
                skips=[(str(test),reason) for test,reason in r.skipped])
    Path(sys.argv[1]).write_text(json.dumps(counts,indent=2),encoding='utf-8')
    # Skips are accurately reported but not considered a clean Windows qualification.
    sys.exit(0 if r.wasSuccessful() and not r.expectedFailures else 1)
