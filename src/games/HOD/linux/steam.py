"""Start Steam HOD through Proton."""
from pathlib import Path
import os
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from steam_check import COMMON, EXE, game, runtime

LINUX = COMMON / "linux"


def main(args):
    fix = args[:1] == ["--amd-fix"]
    if fix:
        args = args[1:]
    gpu_only = args[:1] == ["--gpu-only"]
    if gpu_only:
        args = args[1:]
        if not fix:
            raise SystemExit("GPU-only requires --amd-fix at setup")
    check = args[:1] == ["--check-files"]
    if check:
        args = args[1:]
    elif not args or args[0].startswith("-"):
        raise SystemExit("Start HOD from Steam using %command%")
    matches = [a for a in args if Path(a).name == EXE]
    if len(matches) != 1:
        raise SystemExit("Expected exactly one Steam HOD executable")
    game(matches[0], launching=not check)
    pre = runtime(gpu_only, fix)
    if check:
        print("Steam HOD files OK:", pre)
        return
    old = os.environ.get("WINEDLLOVERRIDES", "")
    os.environ["WINEDLLOVERRIDES"] = "winhttp=n,b" + (";" + old if old else "")
    if fix:
        os.environ.update(DXVK_CONFIG="d3d11.maxFeatureLevel = 11_0", DXVK_FRAME_RATE="60")
    command = args + ["--doorstop-enabled", "true", "--doorstop-target-assembly",
                      "Z:" + str(pre).replace("/", "\\")]
    if not gpu_only:
        python = [sys.executable, "-B"]
        command = (python + [str(LINUX / "resolution.py"), "--resolution", "1920x1080"]
                   + python + ["-u", str(COMMON / "bridge.py")] + command)
    print("Steam HOD", "GPU only" if gpu_only else "Touch", flush=True)
    os.execvp(command[0], command)


if __name__ == "__main__":
    main(sys.argv[1:])
