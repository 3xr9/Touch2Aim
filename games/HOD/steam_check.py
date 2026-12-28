"""File checks for both Steam launchers."""
from pathlib import Path
import os
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "common"))
from checks import DEPENDENCIES, require
from layout import COMMON, LOCAL

ROOT = LOCAL / "runtime/HOD/Steam"
EXE = "The House of the Dead Remake.exe"



def check_install(folder, launching):
    # Steam supplies the ID at launch. During setup we only have the exe path.
    library = folder.parent.parent
    if folder.parent.name.lower() != "common":
        raise SystemExit("Expected a Steam library")
    if launching:
        app = os.getenv("SteamAppId", "")
        if not app.isdecimal() or int(app) == 0:
            raise SystemExit("Start HOD from Steam")
        manifests = [library / f"appmanifest_{app}.acf"]
    else:
        manifests = library.glob("appmanifest_*.acf")
    for manifest in manifests:
        if not manifest.is_file():
            continue
        text = manifest.read_text(encoding="utf-8", errors="replace")
        fields = dict(re.findall(r'(?im)^\s*"(appid|installdir)"\s+"([^"]+)"', text.lower()))
        app = fields.get("appid", "")
        if (app.isdecimal() and manifest.name == f"appmanifest_{app}.acf"
                and fields.get("installdir") == folder.name.lower()):
            return
    raise SystemExit("Steam installation does not match the game folder")


def game(path, installing=False, launching=False):
    exe = Path(path)
    if not exe.is_absolute() or exe.name != EXE or exe.is_symlink():
        raise SystemExit("Expected the absolute path to Steam HOD")
    folder = exe.resolve().parent
    check_install(folder, launching)
    require(exe)
    managed = folder / (exe.stem + "_Data") / "Managed"
    require(managed / "Assembly-CSharp.dll")
    for item in folder.iterdir():
        if item.name.lower() in {"doorstop_config.ini", "bepinex", "version.dll", "dinput8.dll", "dobby.dll", "melonloader"}:
            raise SystemExit(f"Possible MOD conflict: {item}")
        if item.name.lower() == "winhttp.dll":
            require(item, DEPENDENCIES["winhttp.dll"])
            if item.name != "winhttp.dll":
                raise SystemExit("Unexpected Doorstop file name")
    if not installing:
        require(folder / "winhttp.dll", DEPENDENCIES["winhttp.dll"])
    return managed


def runtime(gpu_only, fix):
    base = ROOT / ("GPU" if gpu_only else "Touch")
    bep = base / "BepInEx"
    expected = {base / name: digest for name, digest in DEPENDENCIES.items()}
    if fix:
        expected[bep / "patchers/SkipWarmup.dll"] = None
    if not gpu_only:
        expected[bep / "plugins/Touch2Aim.dll"] = None
    for path, digest in expected.items():
        require(path, digest)
    for path in bep.rglob("*"):
        if path.is_symlink() or (path.suffix.lower() == ".dll" and path not in expected):
            raise SystemExit(f"Unexpected MOD file: {path}")
    return bep / "core/BepInEx.Preloader.dll"
