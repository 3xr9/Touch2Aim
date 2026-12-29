"""Install the pinned dependencies and build local GOG or Steam HOD runtimes. No downloads."""
from pathlib import Path
import argparse, hashlib, subprocess, sys, zipfile
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"src/common"))
from checks import DEPENDENCIES
from layout import COMMON, LOCAL, GAMES

linux = COMMON/"linux"
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--zip", type=Path, default=LOCAL/"deps/BepInEx_win_x64_5.4.23.6.zip")
parser.add_argument("--exe", type=Path)
parser.add_argument("--update-plugins", action="store_true", help="Update the game plugins built from this project")
parser.add_argument("--steam", action="store_true", help="Prepare Steam HOD after explicit user consent")
parser.add_argument("--amd-fix", action="store_true", help="Steam: install SkipWarmup and GPU-only mode")
parser.add_argument("--hod2", action="store_true", help="Build the GOG version of HOD2")
args = parser.parse_args()
if args.hod2 and args.steam:
    parser.error("HOD2 supports GOG only")
game_args = ["--hod2"] if args.hod2 else []
title = "HOD2" if args.hod2 else "HOD"
game_linux = GAMES/title/"linux"
RUNTIME = LOCAL/"runtime"/title
BUILD = LOCAL/"build"/title
if args.amd_fix and not args.steam:
    parser.error("--amd-fix requires --steam")
exe = [str(args.exe.resolve())] if args.exe else []
if args.steam:
    if not exe:
        parser.error("--steam requires --exe")
    sys.path.insert(0, str(game_linux.parent))
    import steam_check as steam
    steam.game(exe[0], installing=True)
    modes = ["Steam/Touch"]
    if args.amd_fix:
        modes.append("Steam/GPU")
else:
    modes = ["Touch"]
    subprocess.run([sys.executable, "-B", linux/"gog.py", *game_args, "--managed-dir", *exe], check=True)

def put(p, data, update=False):
    if p.is_symlink() or LOCAL not in p.resolve().parents:
        raise SystemExit(f"Unsafe destination: {p}")
    if p.exists():
        if p.read_bytes()==data:
            return
        if not update:
            raise SystemExit(f"Conflict: {p}")
        import tempfile
        with tempfile.NamedTemporaryFile(dir=p.parent,delete=False) as f:
            f.write(data)
        Path(f.name).replace(p)
    else:
        p.parent.mkdir(parents=True,exist_ok=True)
        with p.open("xb") as f:
            f.write(data)

def sha(data):
    return hashlib.sha256(data).hexdigest()

if sha(args.zip.read_bytes())!="6c57a714a892efb4e9e1fef63d608a3391f30ec984031c465404e4ee381a0755":
    raise SystemExit("Unexpected BepInEx ZIP")
with zipfile.ZipFile(args.zip) as z:
    for name, digest in DEPENDENCIES.items():
        data = z.read(name)
        if sha(data)!=digest:
            raise SystemExit(name)
        for mode in modes:
            put(RUNTIME/mode/name,data)
if args.steam:
    import shlex
    subprocess.run(["/bin/bash", linux/"build.sh", "--steam", *exe], check=True)
    for mode in modes:
        bep = RUNTIME/mode/"BepInEx"
        if args.amd_fix:
            put(bep/"patchers/SkipWarmup.dll", (BUILD/"Steam/SkipWarmup.dll").read_bytes(), args.update_plugins)
        if mode == "Steam/Touch":
            put(bep/"plugins/Touch2Aim.dll", (BUILD/"Steam/Touch2Aim.dll").read_bytes(), args.update_plugins)
        steam.runtime(mode == "Steam/GPU", args.amd_fix)
    launcher = steam.ROOT/"launch.sh"
    command = ["/usr/bin/python3", "-B", str(game_linux/"steam.py")]
    if args.amd_fix:
        command.append("--amd-fix")
    script = f"""#!/bin/bash
set -eu
umask 077
export TOUCH2AIM_LOCAL={shlex.quote(str(LOCAL))}
logs="$TOUCH2AIM_LOCAL/runtime/HOD/Steam/logs"
mkdir -p "$logs"
if [[ " $* " != *" --check-files "* ]]; then
    exec >>"$logs/launch.log" 2>&1
    date
fi
exec {shlex.join(command)} "$@"
"""
    put(launcher, script.encode())
    launcher.chmod(0o700)
    print("Steam launch option:", shlex.quote(str(launcher)), "%command%")
    print("Check winhttp.dll beside the game before using --check-files.")
    sys.exit(0)

wrapper = game_linux / "heroic-touch2aim.sh"
if wrapper.is_symlink() or not wrapper.is_file():
    raise SystemExit("Check the Heroic wrapper")
# Some ZIP tools drop the execute bit. Heroic needs it for this wrapper.
if not wrapper.stat().st_mode & 0o100:
    wrapper.chmod(wrapper.stat().st_mode | 0o100)
subprocess.run(["/bin/bash",linux/"build.sh",*game_args,*exe],check=True)
bep = RUNTIME/"Touch/BepInEx"
if not args.hod2:
    put(bep/"patchers/SkipWarmup.dll",(BUILD/"SkipWarmup.dll").read_bytes(),args.update_plugins)
put(bep/"plugins/Touch2Aim.dll",(BUILD/"Touch2Aim.dll").read_bytes(),args.update_plugins)
subprocess.run([wrapper,"--check-files",*exe],check=True)
print("Local data:",LOCAL)
