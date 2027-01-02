"""Check that only repeats of the two exact messages are hidden."""
from pathlib import Path
import subprocess
import sys
import tempfile

tool = Path(__file__).resolve().parents[2] / "tools/filter-log.py"
reason = ("\u547c\u3073\u51fa\u3057\u306f\u5b9f\u88c5\u3055"
          "\u308c\u3066\u3044\u307e\u305b\u3093\u3002").encode()
a = b"GetPointerTouchInfo failed: " + reason
b = b"GetPointerTouchInfoHistory failed to determine number of touch events: " + reason
other = (b"GetPointerTouchInfo failed: access denied\n"
         b"GetPointerTouchInfoHistory failed to retrieve touch events: " + reason + b"\r\n"
         + b"prefix " + a + b"\n" + b + b" extra\n" + b"\xff\n") * 2
first = a + b"\r\n" + b + b"\n"
with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp) / "Player log.txt"
    for data, expected, totals in [
        (other, other, (0, 0)),
        (first + a + b"\n" + other + b + b"\r\n" + b, first + other, (2, 3)),
        (a, a, (1, 0)),
    ]:
        path.write_bytes(data)
        result = subprocess.run([sys.executable, "-B", tool, path], capture_output=True, check=True)
        assert result.stdout == expected and path.read_bytes() == data
        for line, n in zip(result.stderr.decode().splitlines(), totals):
            assert f"{n} seen, {max(0,n-1)} repeats hidden" in line
        assert len(result.stderr.splitlines()) == 2
print("Log filter keeps other errors and the original file")
