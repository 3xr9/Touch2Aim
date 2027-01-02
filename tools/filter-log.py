"""Show a log with repeated Wine touch errors counted. Never edit the log."""
import argparse
from pathlib import Path
import sys

# In GE-Proton 11-20, both calls returned ERROR_CALL_NOT_IMPLEMENTED (120).
# Unity can log thousands of these lines during a drag. Touch2Aim reads
# XInput2 events separately, so these lines alone do not show lost input.
# Match only the exact Japanese messages seen in Player.log. Keep other
# errors, including a new reason from either API, for review.
NOT_IMPLEMENTED = (
    "\u547c\u3073\u51fa\u3057\u306f\u5b9f\u88c5\u3055"
    "\u308c\u3066\u3044\u307e\u305b\u3093\u3002"
).encode("utf-8")
KNOWN = {
    b"GetPointerTouchInfo failed: " + NOT_IMPLEMENTED: "GetPointerTouchInfo",
    b"GetPointerTouchInfoHistory failed to determine number of touch events: "
    + NOT_IMPLEMENTED: "GetPointerTouchInfoHistory",
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", type=Path)
    args = parser.parse_args()
    counts = dict.fromkeys(KNOWN.values(), 0)
    with args.log.open("rb") as source:
        for line in source:
            body = line[:-2] if line.endswith(b"\r\n") else line.removesuffix(b"\n")
            name = KNOWN.get(body)
            if name:
                counts[name] += 1
                if counts[name] > 1:
                    continue
            sys.stdout.buffer.write(line)
    for name, total in counts.items():
        print(f"{name} (not implemented): {total} seen, {max(0, total-1)} repeats hidden",
              file=sys.stderr)


if __name__ == "__main__":
    main()
