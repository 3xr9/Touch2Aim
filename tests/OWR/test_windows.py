"""Feed Windows touch reports to the bridge without opening a game."""
from pathlib import Path
from unittest.mock import Mock, patch
import os
import runpy
import sys
import tempfile

from bridge import hold_due
from windows import gog, rawtouch, win_contact

games = Path(__file__).resolve().parents[2] / "src/games"
names = {"OWR": "OperationWolf.exe", "HOD": "The House of the Dead Remake.exe",
         "HOD2": "THE HOUSE OF THE DEAD 2 Remake.exe"}


def play(title, reports):
    events = []
    proc = Mock(pid=9, args=[names[title]])
    proc.poll.side_effect = [None, 0]
    reader = Mock()
    reader.events.return_value = [(8, "touch", points) for points in reports]
    with patch.object(rawtouch, "Reader", return_value=reader), \
            patch.object(rawtouch, "foreground", return_value=8), \
            patch.object(rawtouch, "geometry", return_value=(0,0,100,100)), \
            patch.object(rawtouch, "u", create=True) as user, patch("builtins.print"):
        user.GetSystemMetrics.return_value = 100
        win_contact.run_windows(proc, lambda *e: events.append(e), hold_due)
    return events


a = {1:(.25,.5)}
b = {2:(.75,.5)}
ab = {**a, **b}
moved = {1:(.5,.75)}
reports = [a, ab, {**b, **moved}, moved, {}]
for title in ("HOD", "HOD2"):
    assert play(title, reports) == [(0,.25,.5),(1,.5,.75),(2,0,0)]
assert play("OWR", reports) == [(0,.25,.5),(5,0,0),(1,.5,.75),(6,0,0),(2,0,0)]


def phases(reports):
    return [e[0] for e in play("OWR", reports)]


assert phases([a,ab,ab,b,b,{}]) == [0,5,2,6]
assert phases([a,ab,b,ab,a,ab,{}]) == [0,5,2,7,6,7]
assert phases([a,ab,{}]) == [0,5,2,6]
assert phases([ab,a,{}]) == [0,5,6,2]
assert phases([a,ab,a,ab,a,{}]) == [0,5,6,5,6,2]
assert phases([a,ab,{**ab,3:(.2,.2)},ab,a,{}]) == [0,5,6,2]
assert phases([a,ab,{**a,3:(.2,.2)},a,{}]) == [0,5,6,2]
assert phases([a,ab,{**b,1:(1.1,.1)},{}]) == [0,5,3]
rapid = play("OWR", [a, ab, b, {}, b, ab, b, {}] * 20)
assert [event[0] for event in rapid] == [0,5,2,6,0,5,6,2] * 20
assert [event[1] for event in rapid if event[0] == 0] == [.25,.75] * 20
events = []
contact = win_contact.OwrContact(lambda *e: events.append(e[0]), hold_due)
contact.update(ab, (0,0,100,100), (100,100), 0)
contact.tick(31)
contact.cancel()
contact.update(a, (0,0,100,100), (100,100), 32)
assert events == [0,5,4,3]
events.clear()
contact.update({}, (0,0,100,100), (100,100), 33)
contact.update(ab, (0,0,100,100), (100,100), 34)
contact.update(b, (0,0,100,100), (100,100), 34.5)
contact.tick(35)
contact.cancel()
contact.update({}, (0,0,100,100), (100,100), 36)
assert events == [0,5,2,4,3]
print("Windows OWR aim, second finger, hold, cancel and HOD isolation OK")

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    for title, name in names.items():
        script = games / title / "windows/launch.py"
        game = root / "runtime" / title / "Touch"
        with patch.object(gog,"launch") as launch, patch("layout.LOCAL",root), \
                patch.dict(os.environ, TOUCH2AIM_HOD_DIR=str(game)), patch.object(sys,"path",sys.path[:]):
            runpy.run_path(str(script), run_name="__main__")
            assert launch.call_args.args[:2] == (game/name,title)
        assert (script.parent / "Touch2Aim.bat").is_file()
print("Windows game paths OK")

# Exercise the real --check path without loading Windows APIs or starting Unity.
import hashlib
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    folder = root / "runtime/OWR/Touch"
    managed = folder / "OperationWolf_Data/Managed"
    door = folder / "winhttp.dll"
    script = games / "OWR/windows/launch.py"
    for path in (folder/names["OWR"], door, folder/"BepInEx/plugins/Touch2Aim.dll",
                 managed/"Assembly-CSharp.dll", managed/"Virtuallyz.dll", managed/"Virtuallyz.VRShooter.dll", managed/"Virtuallyz.OperationWolf.dll"):
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(b"test")
    with patch("layout.LOCAL",root), patch.object(sys,"argv",[str(script),"--check"]), \
            patch.object(sys,"path",sys.path[:]), \
            patch.dict(gog.DEPENDENCIES, {"winhttp.dll":hashlib.sha256(door.read_bytes()).hexdigest()}):
        runpy.run_path(str(script),run_name="__main__")
        for name in ("Virtuallyz.dll", "Virtuallyz.VRShooter.dll", "Virtuallyz.OperationWolf.dll"):
            (managed/name).unlink()
            try:
                runpy.run_path(str(script),run_name="__main__")
            except RuntimeError as exc:
                assert name in str(exc)
            else:
                raise AssertionError("OWR accepted an incomplete game")
            (managed/name).write_bytes(b"test")
print("Windows OWR file checks OK")
