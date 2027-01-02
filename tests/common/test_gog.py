"""Check the GOG setups without opening a game."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile
import hashlib
from unittest.mock import patch
from windows import gog

repo = Path(__file__).resolve().parents[2]
launcher = repo / "src/common/linux/gog.py"
with tempfile.TemporaryDirectory() as tmp:
    env = dict(os.environ, TOUCH2AIM_LOCAL=tmp)
    for title in ("HOD", "HOD2", "OWR"):
        flags = ["--" + title.lower()] if title != "HOD" else []
        code = """
import sys, runpy
from pathlib import Path
title, script = sys.argv[1:3]
sys.argv = [script, *sys.argv[3:]]
v = runpy.run_path(script)
assert v["GAME"] == Path(v["LOCAL"]) / "runtime" / title / "Touch"
assert v["WRAPPER"].is_file() and v["WRAPPER"].parents[1].name == title
from unittest.mock import patch
import json, os
prefix = str(v["GAME"] / "Prefix")
for key in ("WINEPREFIX", "STEAM_COMPAT_DATA_PATH"):
    with patch.dict(os.environ, {key: prefix}, clear=True):
        v["check_prefix"]()
for settings in ({}, {"WINEPREFIX": "original"}, {"STEAM_COMPAT_DATA_PATH": "original"},
                 {"WINEPREFIX": prefix, "STEAM_COMPAT_DATA_PATH": "original"}):
    with patch.dict(os.environ, settings, clear=True):
        try:
            v["check_prefix"]()
        except RuntimeError:
            continue
        raise AssertionError("Wrong prefix accepted")
# Stop at inspection. No game, display or files are needed here.
args = (["--" + title.lower()] if title != "HOD" else []) + [str(v["GAME"] / "Game" / v["EXE_NAME"])]
with patch("shutil.which", return_value=None), patch.dict(os.environ, {"WINEPREFIX": "wrong"}, clear=True):
    with patch.dict(v["main"].__globals__, inspect=lambda exe: sys.exit("prefix check missing")):
        try:
            v["main"](args)
        except RuntimeError as exc:
            assert "prefix" in str(exc)
        else:
            raise AssertionError("Launch did not check the prefix")
with patch.object(Path, "home", return_value=Path(v["LOCAL"])/title):
    store = Path.home()/".config/heroic/gog_store/installed.json"
    store.parent.mkdir(parents=True)
    folders = [Path.home()/n for n in ("first", "second")]
    store.write_text(json.dumps({"installed": [{"install_path": str(d)} for d in folders]}))
    for folder in folders:
        folder.mkdir()
        exe = folder/v["EXE_NAME"]
        exe.write_bytes(b"new game build")
        assembly = folder/v["ASSEMBLY"]
        assembly.parent.mkdir(parents=True)
        assembly.write_bytes(b"local version")
        if title == "OWR":
            for name in ("Virtuallyz.dll", "Virtuallyz.VRShooter.dll", "Virtuallyz.OperationWolf.dll"):
                try:
                    v["verify_game"](exe)
                except RuntimeError as exc:
                    assert name in str(exc)
                else:
                    raise AssertionError("Missing OWR dependency accepted")
                assembly.with_name(name).write_bytes(b"local version")
        v["verify_game"](exe)
        if folder == folders[0]:
            assert v["installed_exe"]() == exe
    try:
        v["installed_exe"]()
    except RuntimeError:
        pass
    else:
        raise AssertionError("Multiple installs must not be picked at random")
"""
        subprocess.run([sys.executable, "-B", "-c", code, title, launcher, *flags],
                       env=env, check=True)
    for flag in ("--steam", "--amd-fix"):
        result = subprocess.run([sys.executable, "-B", repo/"tools/setup-linux.py", "--hod2", flag],
                                env=env, capture_output=True)
        assert result.returncode == 2

    game = Path(tmp)
    exe = game/"test.exe"
    plugin = game/"BepInEx/plugins/Touch2Aim.dll"
    for file in (exe, game/"test_Data/Managed/Assembly-CSharp.dll", plugin):
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(b"local build")
    door = game/"winhttp.dll"
    door.write_bytes(b"test dependency")

    def reject():
        try:
            gog.verify(exe)
        except RuntimeError:
            return
        raise AssertionError("Invalid game files accepted")

    with patch.dict(gog.DEPENDENCIES, {"winhttp.dll": hashlib.sha256(door.read_bytes()).hexdigest()}):
        gog.verify(exe)
        plugin.write_bytes(b"rebuilt")
        gog.verify(exe)
        plugin.unlink()
        reject()
        plugin.write_bytes(b"rebuilt")
        door.write_bytes(b"wrong dependency")
        reject()
        door.write_bytes(b"test dependency")
        extra = game/"BepInEx/patchers/SkipWarmup.dll"
        extra.parent.mkdir()
        extra.touch()
        reject()
print("GOG game paths and options OK")
