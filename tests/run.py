"""Run all offline tests without a game or a real input device."""
import os
from pathlib import Path
import subprocess
import sys

tests = Path(__file__).resolve().parent
common = tests.parent / "src/common"
paths = [str(common), str(tests / "common"), str(tests)]
if not __debug__:
    raise SystemExit("Enable assertions before running the tests")
skipped = []
found = sorted(tests.glob("*/test_*.py"))
if not found:
    raise SystemExit("No tests found")
for path in found:
    print("Running", path.relative_to(tests), flush=True)
    command = [sys.executable, "-B"]
    if sys.flags.isolated:
        # Embedded Python ignores PYTHONPATH. Use only this checkout's test paths.
        command.extend(["-c", "import runpy,sys; sys.path[:0]=sys.argv[1:4]; "
                        "sys.argv=sys.argv[4:]; runpy.run_path(sys.argv[0],run_name='__main__')", *paths])
    result = subprocess.run([*command, path], cwd=common,
                            env=dict(os.environ, PYTHONPATH=os.pathsep.join(paths)))
    if result.returncode == 77:
        skipped.append(str(path.relative_to(tests)))
    else:
        result.check_returncode()
print("Skipped:", len(skipped), *skipped)
if skipped:
    raise SystemExit(77)
