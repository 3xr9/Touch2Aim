"""Run all offline tests without a game or a real input device."""
import os
from pathlib import Path
import subprocess
import sys

tests = Path(__file__).resolve().parent
common = tests.parent / "common"
paths = [str(common), str(tests / "common"), str(tests)]
if not __debug__:
    raise SystemExit("Enable assertions before running the tests")
skipped = []
for path in sorted(tests.glob("*/test_*.py")):
    print("Running", path.relative_to(tests), flush=True)
    result = subprocess.run([sys.executable, "-B", path], cwd=common,
                            env=dict(os.environ, PYTHONPATH=os.pathsep.join(paths)))
    if result.returncode == 77:
        skipped.append(str(path.relative_to(tests)))
    else:
        result.check_returncode()
print("Skipped:", len(skipped), *skipped)
if skipped:
    raise SystemExit(77)
