"""Start the Windows Steam build with the shared Touch2Aim input bridge."""
import ctypes
import os
from pathlib import Path
import runpy
import sys
import time
import traceback

# Use the same Steam build and file checks as the Proton launcher.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import steam_check as steam


def command(args, check=False):
    if not args or Path(args[0]).name != steam.EXE:
        raise SystemExit("Expected Steam %command% starting with the game executable")
    if any(Path(arg).name == steam.EXE or arg.lower().startswith("--doorstop")
           for arg in args[1:]):
        raise SystemExit("Unexpected duplicate game or Doorstop arguments")
    steam.game(args[0], launching=not check)
    preloader = steam.runtime(False, False)
    return [*args, "--doorstop-enabled", "true", "--doorstop-target-assembly", str(preloader)]


def main(args):
    if args[:1] == ["--check-files"]:
        command(args[1:], check=True)
        print("Steam Windows HOD files OK")
        return
    logs = steam.LOCAL / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    log = logs / time.strftime("hod-steam-%Y%m%d-%H%M%S.log")
    sys.stdout = sys.stderr = log.open("w", encoding="utf8", buffering=1)
    try:
        cmd = command(args)
        from windows.rawtouch import Reader  # Check input support before starting the game.
        os.chdir(Path(cmd[0]).parent)
        os.environ.setdefault("TOUCH2AIM_HOD_CREDITS", "1")
        print("Steam HOD", "Windows")
        sys.argv = [str(steam.COMMON / "bridge.py"), *cmd]
        runpy.run_path(sys.argv[0], run_name="__main__")
    except (Exception, SystemExit) as error:
        if isinstance(error, SystemExit) and error.code in (None, 0):
            return
        traceback.print_exc()
        ctypes.windll.user32.MessageBoxW(None, "HOD on Steam failed to start or stopped with an error. See the log:\n" + str(log), "Touch2Aim", 16)
        sys.exit(1)


if __name__ == "__main__":
    main(sys.argv[1:])
