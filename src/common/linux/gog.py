"""Linux entry point. Heroic supplies the runner and game command."""
import ctypes as ct
import json
import os
from pathlib import Path, PureWindowsPath
import re
import shutil
import subprocess
import sys

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE.parent))
from checks import DEPENDENCIES, check_gog, require
from layout import LOCAL, COMMON, GAMES
HOD2 = sys.argv[1:2] == ["--hod2"]
OWR = sys.argv[1:2] == ["--owr"]
TITLE = "OWR" if OWR else "HOD2" if HOD2 else "HOD"
GAME = LOCAL / "runtime" / TITLE / "Touch"
WRAPPER = GAMES/TITLE/"linux/heroic-touch2aim.sh"
EXE_NAME = "THE HOUSE OF THE DEAD 2 Remake.exe" if HOD2 else "The House of the Dead Remake.exe"
if OWR:
    EXE_NAME = "OperationWolf.exe"
PRELOADER = GAME / "BepInEx/core/BepInEx.Preloader.dll"
PLUGIN = GAME / "BepInEx/plugins/Touch2Aim.dll"
PATCH = GAME / "BepInEx/patchers/SkipWarmup.dll"
ASSEMBLY = EXE_NAME[:-4]+"_Data/Managed/Assembly-CSharp.dll"
PYTHON = sys.executable


def installed_exe(name=EXE_NAME):
    store = Path.home() / ".config/heroic/gog_store/installed.json"
    matches = set()
    if store.is_file():
        for entry in json.loads(store.read_text()).get("installed", []):
            folder = Path(entry.get("install_path") or "")
            exe = folder / name
            if folder.is_absolute() and exe.is_file():
                matches.add(exe.resolve())
    if len(matches) != 1:
        raise RuntimeError(f"{name}: found {len(matches)} games. Specify the exe path.")
    return matches.pop()


def verify_game(exe):
    if exe.name != EXE_NAME or exe.parent == GAME:
        raise RuntimeError(f"Expected the GOG game: {EXE_NAME}")
    check_gog(exe)
    if OWR:
        for name in ("Virtuallyz.dll", "Virtuallyz.VRShooter.dll", "Virtuallyz.OperationWolf.dll"):
            require((exe.parent / ASSEMBLY).with_name(name))


def doorstop(folder, install=False):
    source = GAME / "winhttp.dll"
    target = folder / source.name
    for f in folder.iterdir():
        if f.name.casefold() in ("bepinex","doorstop_config.ini") or (
            f.name.casefold() == "winhttp.dll" and f.name != target.name
        ):
            raise RuntimeError(f"An existing mod conflicts with Touch2Aim: {f}")
    require(source, DEPENDENCIES["winhttp.dll"])
    data = source.read_bytes()
    if not os.path.lexists(target):
        if not install:
            print("Will add on first launch:",target)
            return
        with target.open("xb") as out:
            out.write(data)
        print("Doorstop added:",target,flush=True)
    elif target.is_symlink() or not target.is_file() or target.read_bytes() != data:
        raise RuntimeError(f"Stopped because a different winhttp.dll already exists: {target}")
    else:
        print("Doorstop reused:",target,flush=True)


def inspect(exe, files_only=False):
    print("Session:", os.getenv("XDG_SESSION_TYPE"), os.getenv("XDG_CURRENT_DESKTOP"))
    print("Executable:", exe)
    print("Prefix:", os.environ.get("WINEPREFIX") or "See the Heroic settings for the touch version")
    print("Wrapper:", WRAPPER)
    print("SkipWarmup:", "ON" if PATCH.is_file() else "OFF")
    verify_game(exe)
    for f in (PRELOADER, PLUGIN, GAME/"BepInEx/core/BepInEx.dll"):
        require(f)
    if HOD2 or OWR:
        for folder in ("patchers", "plugins"):
            for file in (GAME/"BepInEx"/folder).rglob("*"):
                if file.is_symlink() or (file.suffix.lower()==".dll" and file!=PLUGIN):
                    raise RuntimeError(f"Unexpected {TITLE} mod: {file}")
    elif not PATCH.exists() and not (GAME/"SkipWarmup.dll.off").exists():
        raise RuntimeError("SkipWarmup.dll missing. See docs/gog-linux.md")
    if files_only:
        return
    if not os.environ.get("DISPLAY"):
        raise RuntimeError("DISPLAY missing. Run under XWayland.")
    import bridge
    # Exercise the same device discovery as gameplay without starting an event loop.
    class Probe:
        def poll(self): return 0
    bridge.bridge(Probe(), None, None, None)
    x = ct.CDLL("libX11.so.6")
    x.XOpenDisplay.restype = ct.c_void_p
    display = ct.c_void_p(x.XOpenDisplay(None))
    if not display: raise RuntimeError("X display unavailable")
    try:
        screen = x.XDefaultScreen(display)
        return f"{x.XDisplayWidth(display,screen)}x{x.XDisplayHeight(display,screen)}"
    finally:
        x.XCloseDisplay(display)

def check_prefix():
    paths = [os.getenv(key) for key in ("WINEPREFIX", "STEAM_COMPAT_DATA_PATH")]
    expected = (GAME / "Prefix").resolve()
    if not any(paths) or any(Path(p).resolve() != expected for p in paths if p):
        raise RuntimeError(f"Select the separate {TITLE} touch prefix: {expected}")


def main(args):
    if HOD2 or OWR:
        args=args[1:]
    if OWR and args in (["--check-files"], ["--managed-dir"], ["--check"]):
        args.append(str(GAME / "Game" / EXE_NAME))
    if args[:1] == ["--check-files"]:
        exe = Path(args[1]).resolve() if len(args)>1 else installed_exe()
        inspect(exe, files_only=True)
        doorstop(exe.parent)
        return 0
    if args[:1] == ["--managed-dir"]:
        exe = Path(args[1]).resolve() if len(args)>1 else installed_exe()
        verify_game(exe)
        print((exe.parent / ASSEMBLY).parent)
        return 0
    if args[:1] == ["--check"]:
        exe = Path(args[1]).resolve() if len(args) > 1 else installed_exe()
        print("X screen:", inspect(exe), flush=True)
        doorstop(exe.parent)
        return 0
    size = None
    if args and args[0].startswith("--resolution "):
        args[:1] = args[0].split()
    if args[:1] == ["--resolution"]:
        if len(args)<2 or not re.fullmatch(r'[1-9][0-9]{2,4}x[1-9][0-9]{2,4}',args[1]):
            raise RuntimeError("Use --resolution 1920x1080")
        size,args = args[1],args[2:]
    if not args: raise RuntimeError("Heroic wrapper required. For inspection use --check")
    if shutil.which("pgrep") and subprocess.run(["pgrep","-if",r"^[XZ]:.*"+re.escape(EXE_NAME)],stdout=subprocess.DEVNULL).returncode==0:
        raise RuntimeError(f"{TITLE} is already running")
    index = next((i for i, arg in enumerate(args) if Path(arg).name == EXE_NAME), None)
    if index is None:
        raise RuntimeError(f"Select the {TITLE} executable in Heroic.")
    exe = Path(args[index]).resolve()
    args[index] = str(exe)
    if OWR and exe != (GAME / "Game" / EXE_NAME).resolve():
        raise RuntimeError("Use OperationWolf.exe in the separate OWR Game folder")
    check_prefix()
    if HOD2 or OWR:
        # Wine can print many messages for each touch.
        os.environ["WINEDEBUG"] = "-all"
        # Skip the long stack trace for each Wine touch error.
        args.extend(["-stackTraceLogType", "None"])
    current = inspect(exe)
    print("X screen:", current, flush=True)
    os.chdir(exe.parent)
    args.extend(["--doorstop-enabled", "true", "--doorstop-target-assembly",
                 "Z:" + str(PureWindowsPath(PRELOADER))])
    os.environ.update(TOUCH2AIM_GAME=TITLE,GAMEID="umu-0",STORE="gog")
    overrides=os.environ.get("WINEDLLOVERRIDES","")
    os.environ["WINEDLLOVERRIDES"]="winhttp=n,b"+(";" + overrides if overrides else "")
    entry = COMMON/"bridge.py"
    cmd=[PYTHON,"-B","-u",str(entry),*args]
    if size and current==size:
        w,h=size.split("x")
        cmd.extend(["-screen-width",w,"-screen-height",h])
    elif size:
        if "GNOME" not in os.getenv("XDG_CURRENT_DESKTOP","").upper():
            raise RuntimeError(f"Set desktop to {size} before starting, or clear --resolution")
        cmd=[PYTHON,"-B",str(BASE/"resolution.py"),"--resolution",size,*cmd]
    doorstop(exe.parent, install=True)
    logs = LOCAL/"logs"
    logs.mkdir(parents=True,exist_ok=True)
    logfile = "touch.log" if TITLE == "HOD" else TITLE.lower() + "-touch.log"
    with (logs/logfile).open("a") as log:
        os.dup2(log.fileno(),1)
        os.dup2(log.fileno(),2)
    os.execv(PYTHON,cmd)

if __name__=="__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except Exception as e:
        print(f"{TITLE} Touch2Aim:",e,file=sys.stderr)
        if shutil.which("notify-send"):
            subprocess.run(["notify-send",f"{TITLE} Touch2Aim",str(e)])
        sys.exit(1)
