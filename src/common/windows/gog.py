"""Start a private copy of a GOG game on Windows."""
import ctypes
import os
import runpy
import sys
import time
import traceback

from checks import DEPENDENCIES, check_gog, require
from layout import COMMON, LOCAL


def verify(exe):
    check_gog(exe)
    if exe.name == "OperationWolf.exe":
        managed = exe.parent / "OperationWolf_Data/Managed"
        for name in ("Virtuallyz.dll", "Virtuallyz.VRShooter.dll", "Virtuallyz.OperationWolf.dll"):
            require(managed / name)
    require(exe.parent / "winhttp.dll", DEPENDENCIES["winhttp.dll"])
    require(exe.parent / "BepInEx/plugins/Touch2Aim.dll")
    if (exe.parent / "BepInEx/patchers/SkipWarmup.dll").exists():
        raise RuntimeError("Remove the Linux-only patch from the Windows copy")


def launch(exe, title, window):
    if sys.argv[1:] == ["--check"]:
        verify(exe)
        print("GOG files OK:", exe)
        return
    if len(sys.argv) != 1:
        sys.exit("Only --check is supported")

    user = ctypes.WinDLL("user32")
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateMutexW.restype = ctypes.c_void_p
    mutex = kernel.CreateMutexW(None, 0, "Local\\Touch2Aim" + title + "Win")
    # Unity and the store may use different titles for the same OWR window.
    windows = (window, window.replace(":", "")) if title == "OWR" else (window,)
    if not mutex or ctypes.get_last_error() == 183 or any(user.FindWindowW(None, name) for name in windows):
        user.MessageBoxW(None, f"Please close {title} first.", "Touch2Aim", 0x40)
        sys.exit(1)

    logs = LOCAL / "logs"
    logs.mkdir(exist_ok=True, parents=True)
    prefix = {"HOD2": "hod2-", "OWR": "owr-"}.get(title, "")
    log = logs / time.strftime(prefix + "bridge-%Y%m%d-%H%M%S.log")
    sys.stdout = sys.stderr = log.open("w", encoding="utf8", buffering=1)
    try:
        verify(exe)
        from windows.rawtouch import Reader  # Check input before starting Unity.
        os.chdir(exe.parent)
        sys.argv = [str(COMMON / "bridge.py"), str(exe)]
        runpy.run_path(sys.argv[0], run_name="__main__")
    except Exception:
        traceback.print_exc()
        user.MessageBoxW(None, f"Could not start {title}. See the log:\n{log}", "Touch2Aim", 16)
        sys.exit(1)
