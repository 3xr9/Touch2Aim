"""Offline checks. Never run Proton or change the desktop."""
from pathlib import Path
import os
import runpy
import sys
import tempfile
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src/games/HOD/linux"))
import steam
import steam_check as checks


def blocked(func, *args):
    try:
        func(*args)
    except (SystemExit, RuntimeError):
        return
    raise AssertionError("Unexpected acceptance")


with tempfile.TemporaryDirectory(prefix="steam test ") as tmp:
    root = Path(tmp)
    folder = root / "common/HOD test"
    folder.mkdir(parents=True)
    exe = folder / steam.EXE
    app = "42"
    manifest = root / f"appmanifest_{app}.acf"
    exe.write_bytes(b"new build")
    managed = folder / (exe.stem + "_Data/Managed")
    managed.mkdir(parents=True)
    assembly = managed / "Assembly-CSharp.dll"
    assembly.write_bytes(b"updated game")
    content = '"appid" "{}"\n"installdir" "HOD test"\n"buildid" "any"\n'
    manifest.write_text(content.format("0"))
    blocked(steam.game, exe, True)
    manifest.write_text(content.format(app))
    assert steam.game(exe, installing=True) == managed
    blocked(steam.game, exe)
    with patch.dict(os.environ, {"SteamAppId": "0"}):
        blocked(checks.check_install, folder, True)
        os.environ["SteamAppId"] = "43"
        blocked(checks.check_install, folder, True)
        os.environ["SteamAppId"] = app
        checks.check_install(folder, True)
    (folder / "BepInEx").mkdir()
    blocked(steam.game, exe, True)
    (folder / "BepInEx").rmdir()
    assembly.unlink()
    blocked(steam.game, exe, True)
    with patch.object(checks, "ROOT", root), patch.object(checks, "DEPENDENCIES", {}):
        plugin = root / "Touch/BepInEx/plugins/Touch2Aim.dll"
        plugin.parent.mkdir(parents=True)
        blocked(steam.runtime, False, False)
        plugin.write_bytes(b"local build")
        steam.runtime(False, False)
        (plugin.parent / "extra.DLL").touch()
        blocked(steam.runtime, False, False)
    args = ["proton", "waitforexitandrun", str(exe), "two words"]
    with patch.dict(os.environ, {"SteamAppId": "0"}), patch.object(os, "execvp") as run, \
            patch.object(steam, "game"), patch.object(steam, "runtime", return_value=root / "pre.dll"):
        os.environ["SteamAppId"] = app
        blocked(steam.main, ["--gpu-only", *args])
        blocked(steam.main, args + [str(exe)])
        steam.main(["--check-files", str(exe)])
        run.assert_not_called()
        steam.main(["--amd-fix", *args])
        cmd = run.call_args.args[1]
        assert Path(cmd[2]).is_file() and Path(cmd[2]) == steam.LINUX / "resolution.py" and "1920x1080" in cmd
        assert Path(cmd[8]).is_file() and Path(cmd[8]) == steam.COMMON / "bridge.py" and cmd[9:13] == args
        assert cmd[-4:-1] == ["--doorstop-enabled", "true", "--doorstop-target-assembly"]
        assert cmd[-1] == "Z:" + str(root / "pre.dll").replace("/", "\\")
        steam.main(["--amd-fix", "--gpu-only", *args])
        assert run.call_args.args[1][:-4] == args
print("Steam launch and rejection tests OK")

# Load the Windows file by path because both launchers are named steam.py.
windows_launcher = Path(__file__).resolve().parents[2] / "src/games/HOD/windows/steam.py"
windows_command = runpy.run_path(str(windows_launcher))["command"]

with patch.dict(os.environ, {"SteamAppId": "0"}), patch.object(checks, "game") as game, \
        patch.object(checks, "runtime", return_value=Path("private files/pre.dll")) as runtime:
    args = [str(exe), "two words"]
    windows_command(args, check=True)
    os.environ["SteamAppId"] = app
    blocked(windows_command, [])
    blocked(windows_command, args + [str(exe)])
    blocked(windows_command, args + ["--doorstop-enabled", "false"])
    cmd = windows_command(args)
    game.assert_called_with(str(exe), launching=True)
    runtime.assert_called_with(False, False)
    assert cmd == args + ["--doorstop-enabled", "true", "--doorstop-target-assembly", str(runtime.return_value)]
print("Windows Steam command and rejection tests OK")
