"""A missing, old or mixed log must not pass as a new test."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import re
import play


def session(game):
    source = (play.tests.parent / "src/games" / game / "Touch2Aim.cs").read_text(encoding="utf-8")
    version = re.search(r'BepInPlugin\(.*?"([\d.]+)"\)', source)[1]
    return f"Loading [Touch2Aim {version}]\nInput ready, player 1 only\nTouch holds read by game=0\n"


def fake_build(game, managed, core, folder, *args):
    dll = folder / "Touch2Aim.dll"
    dll.write_bytes(b"guide")
    return dll


def must_stop(action):
    try:
        action()
    except SystemExit:
        return
    raise AssertionError("Unsafe test action was allowed")


with redirect_stdout(StringIO()), TemporaryDirectory() as tmp:
    text = session("HOD2") + "Weapon total fire=10\nFire inputs=10\nShots from touch calls=10\nTouch ray refreshes=10\n"
    assert play.report("HOD2", ["fire"], text + "stale=0\n")
    assert not play.report("HOD2", ["fire"], text + "stale=0\nstale=1\nstale=0\n")
    assert not play.report("HOD2", ["aim"], text + "stale=7\n")
    assert not play.report("HOD2", ["fire"], text.replace("fire=10", "fire=20"))
    assert not play.report("HOD2", ["fire"], text + text)
    assert not play.report("HOD2", ["character"], text)
    assert not play.report("HOD2", ["hold"], text)
    assert not play.report("HOD", ["menu"], text)
    assert not play.report("HOD", ["menu"], "")
    normal = session("HOD") + "Aim totals taps=5 shots=5 offTapFrame=0 nativeButtons=0 duplicates=0\n"
    # Totals alone can hide a duplicate and a missing call.
    assert not play.report("HOD", ["fire"], normal)
    for frame in range(5):
        normal += (f"Target f={frame} tap=(1,2) aim=(1,2)\n"
                   f"Shot f={frame} ok=True tapFrame=True pos=(1,2)\n"
                   f"Aim f={frame} down={frame} up={frame} held=False before=(1,2) native=(1,2)\n")
    def result(sample):
        output = StringIO()
        with redirect_stdout(output):
            ok = play.report("HOD", ["fire"], sample)
        row = next(line for line in output.getvalue().splitlines() if "Log result" in line)
        assert ok == row.startswith("[PASS]")
        return row.split()[0]
    assert result(normal) == "[PASS]"
    guided = normal + "Loading [Touch2Aim Guide 1.0.0]\nGuide session run-a\nGuide drawn 1280x720\n"
    assert result(guided) == "[PASS]"
    assert result(guided + session("HOD")) == "[CHECK]"
    ten = guided.replace("taps=5 shots=5", "taps=10 shots=10")
    for frame in range(5, 10):
        ten += (f"Target f={frame} tap=(3,4) aim=(3,4)\n"
                f"Shot f={frame} ok=True tapFrame=True pos=(3,4)\n"
                f"Aim f={frame} down={frame} up={frame} held=False before=(3,4) native=(3,4)\n")
    assert play.report("HOD", ["aim"], ten, "run-a")
    assert not play.report("HOD", ["aim"], ten + ten, "run-a")
    assert result(normal.replace("Shot f=1", "Shot f=2")) == "[FAIL]"
    denied = normal.replace("ok=True", "ok=False", 1).replace("shots=5", "shots=4")
    assert result(denied) == "[CHECK]"
    assert result(normal.replace("shots=5", "shots=4")) == "[CHECK]"
    assert result(session("HOD") + "Aim totals taps=197 shots=195 offTapFrame=0") == "[CHECK]"
    assert not play.report("HOD", ["fire"], normal.replace("shots=5", "shots=10"))
    assert not play.report("HOD", ["fire"], normal.replace("offTapFrame=0", "offTapFrame=1"))

    root = Path(tmp)
    work = root / "test"
    plugin = root / "BepInEx/plugins/Touch2Aim.dll"
    plugin.parent.mkdir(parents=True)
    original = b"\x14local.touch2aim.hod2\0"
    plugin.write_bytes(original)
    log = root / "BepInEx/LogOutput.log"
    with patch.object(play, "build_guide", fake_build), patch.dict(
            play.os.environ, {"LOCALAPPDATA": str(root / "AppData/Local")}):
        def install():
            return play.prepare(root, work, "HOD2", root, "title", "steps", ["fire"], True)
        with patch.object(play.os, "replace", side_effect=PermissionError):
            try:
                install()
            except PermissionError:
                pass
            else:
                raise AssertionError("Locked DLL was replaced")
        assert plugin.read_bytes() == original and (work / "active.json").exists()
        assert not play.finish(root, work, "HOD2")
        assert not (work / "active.json").exists()
        folder = install()
        must_stop(install)
        plugin.write_bytes(b"unrelated update")
        must_stop(lambda: play.finish(root, work, "HOD2"))
        assert plugin.read_bytes() == b"unrelated update"
        plugin.write_bytes(b"guide")
        log.write_text(text + "Guide session old\nGuide drawn 1280x720")
        assert not play.finish(root, work, "HOD2")
        assert plugin.read_bytes() == original
        folder = install()
        log.write_text(text + "Guide session " + folder.name + "\nGuide drawn 1280x720")
        assert play.finish(root, work, "HOD2")
        assert plugin.read_bytes() == original and (folder / "test.log").exists()
    # The plugin log can stop before the final counts reach Player.log.
    player = root / "Prefix/drive_c/users" / "test/AppData/LocalLow/MegaPixel Studio/Game/Player.log"
    player.parent.mkdir(parents=True)
    log.write_text("Guide session run-new\n")
    # Check the Linux prefix even when the test runs on Windows.
    with patch.object(play.sys, "platform", "linux"):
        player.write_text("Guide session run-old\n" + text)
        assert play.session_log(root, "run-new")[0] == log
        player.write_text("Guide session run-new\n" + text)
        assert play.session_log(root, "run-new")[0] == player
    # A Windows Player.log must be from this exact test, even on Steam.
    low = root / "AppData/LocalLow"
    win = low / "MegaPixel Studio S_A_/Game/Player.log"
    win.parent.mkdir(parents=True)
    with patch.object(play.sys, "platform", "win32"), patch.dict(play.os.environ, {
            "LOCALAPPDATA": str(root / "AppData/Local")}):
        for marker in ("run-newer", "run-new\nGuide session run-other", "run-old"):
            win.write_text("Guide session " + marker + "\n" + text)
            assert play.session_log(root, "run-new")[0] == log
        win.write_text("Guide session run-new\n" + text)
        assert play.session_log(root, "run-new")[0] == win
        with patch.object(play, "build_guide", fake_build):
            folder = install()
            marker = "Guide session " + folder.name + "\nGuide drawn 1920x1080\n"
            log.write_text(marker)
            win.write_text(marker + text)
            assert play.finish(root, work, "HOD2")
            assert (folder / "test.log").read_text() == marker + text
            assert plugin.read_bytes() == original
    # Use a copy outside the default runtime, as in the Windows GOG guide.
    copy = root / "Game copy"
    dll = copy / "BepInEx/plugins/Touch2Aim.dll"
    dll.parent.mkdir(parents=True)
    hod = b"\x13local.touch2aim.hod\0"
    dll.write_bytes(hod)
    with patch.object(play.sys, "platform", "win32"), patch.object(play, "LOCAL", root), \
            patch.dict(play.os.environ, {"TOUCH2AIM_HOD_DIR": str(copy)}), \
            patch.object(play, "build_guide", fake_build):
        with patch("sys.argv", ["play.py","HOD","--case","fire","--managed",str(root),"--install"]):
            assert play.main() and dll.read_bytes() == b"guide"
        with patch("sys.argv", ["play.py","HOD","--finish"]):
            # The same normal DLL in another copy must not end this test.
            other = root / "Other copy/BepInEx/plugins/Touch2Aim.dll"
            other.parent.mkdir(parents=True)
            other.write_bytes(hod)
            with patch.dict(play.os.environ, {"TOUCH2AIM_HOD_DIR": str(root / "Other copy")}):
                must_stop(play.main)
            assert other.read_bytes() == hod
            assert dll.read_bytes() == b"guide" and plugin.read_bytes() == original
            assert not play.main() and dll.read_bytes() == hod
print("Play checks, stale logs and plugin restore OK")

# Keep the character-only test on the menu. Continue only for later tests.
for extra in ([], ["--case", "aim"]):
    output = StringIO()
    with patch("sys.argv", ["play.py", "HOD2", "--case", "character", *extra]), redirect_stdout(output):
        assert play.main()
    guide = output.getvalue()
    assert guide.isascii() and "Tap Start, then No." in guide and "EXIT" in guide
    assert ("Tap Start again." in guide) == bool(extra)

# K3: Downs include menus. The fixed HOD2 DLL has no separate game-only
# down count. A PASS here cannot prove that all six taps reached Fire.
with redirect_stdout(StringIO()):
    six = session("HOD2") + ("Weapon total fire=5 reload=5 downs=6\n"
          "Shots from touch calls=5\nTouch ray refreshes=5 changed=5\nFire inputs=5 reload inputs=5\n")
    assert play.report("HOD2", ["fire"], six), "K3 changed: review the down count rule"
print("[KNOWN K3] HOD2 counts can pass with 6 downs and 5 shots. Check the play report.")

with redirect_stdout(StringIO()), TemporaryDirectory() as tmp:
    root = Path(tmp)
    work = root / "work"
    plugin = root / "BepInEx/plugins/Touch2Aim.dll"
    plugin.parent.mkdir(parents=True)
    original = b"\x13local.touch2aim.owr\0"
    plugin.write_bytes(original)
    with patch.object(play, "build_guide", fake_build):
        folder = play.prepare(root, work, "OWR", root, "title", "steps", ["retap"], True)
    owr = session("OWR").splitlines()[0] + "\nOWR input ready. Native fire and reload.\n"
    owr += ("Guide session " + folder.name + "\nGuide drawn 1280x720 Arial\n"
            "OWR test grenade prepared\nOWR test grenade shoot\n"
            "OWR taps=2 moves=12 updates=45 presses=2 withAim=2 holdFrames=25 gapsOver100ms=0\n"
            "OWR secondTaps=1 grenadeRequests=1 releases=1 quickRetaps=1\n")
    assert play.report("OWR", ["retap"], owr)
    for bad in (owr + owr, owr.replace("releases=1","releases=0"),
                owr.replace("withAim=2","withAim=1"), owr.replace("OWR test grenade prepared","")):
        assert not play.report("OWR", ["retap"], bad)
    assert not play.report("OWR", ["grenade"], owr)
    shot = "OWR test grenade shoot\n"
    prepared = "OWR test grenade prepared\n"
    explosion = "ExplodesRoutine Grenade_projectile(Clone)\n"
    assert not play.report("OWR", ["retap"], owr.replace(shot, ""))
    assert not play.report("OWR", ["retap"], owr + shot)
    legacy = owr.replace(shot, "OWR trace 1798806722100 projectile-shoot down=False\n")
    assert play.report("OWR", ["retap"], legacy)
    assert not play.report("OWR", ["retap"], legacy + shot)
    assert not play.report("OWR", ["retap"], owr + explosion * 2)
    rapid = (owr.split(prepared)[0] +
             "OWR taps=40 moves=12 updates=45 presses=40 withAim=40 holdFrames=25 gapsOver100ms=0\n"
             "OWR secondTaps=25 grenadeRequests=0 releases=0 quickRetaps=0\n")
    assert play.report("OWR", ["fire"], rapid)
    # A normal log cannot rule out a shot from a native right click.
    def without_guide(log):
        return "".join(line for line in log.splitlines(True) if not line.startswith("Guide "))

    assert not play.report("OWR", ["fire"], without_guide(rapid))
    assert not play.report("OWR", ["retap"], without_guide(owr))
    assert play.report("OWR", ["menu"], without_guide(rapid) +
                       "OWR intro waiting Menu\nOWR intro native\n")
    for extra in (shot, prepared, explosion, prepared + shot):
        assert not play.report("OWR", ["fire"], rapid + extra)
    pair = (owr.split("OWR secondTaps=")[0] +
            "OWR secondTaps=2 grenadeRequests=2 releases=2 quickRetaps=0\n" +
            prepared + shot + explosion * 2)
    assert play.report("OWR", ["grenade"], pair)
    assert not play.report("OWR", ["grenade"], pair + shot)
    for path in ("native", "assisted"):
        intro = "OWR intro waiting MainMenuBehaviour_Menu\nOWR intro " + path + "\n"
        assert play.report("OWR", ["menu"], rapid + intro)
        assert not play.report("OWR", ["menu"], rapid + intro + "OWR intro assisted\n")
    assert not play.report("OWR", ["menu"], rapid)
    print("OWR native grenade detection and intro counts OK")
    assert not play.report("OWR", ["fire"], owr.replace("=2 ", "=5 "))
    low = root / "Prefix/drive_c/users" / "test" / "AppData/LocalLow"
    source = low / "Virtuallyz Gaming/Operation Wolf Returns First Mission/Player.log"
    source.parent.mkdir(parents=True)
    source.write_text(owr)
    with patch.object(play.sys, "platform", "linux"):
        assert play.finish(root, work, "OWR")
    assert plugin.read_bytes() == original and (folder / "test.log").exists()
    with patch.object(play.sys, "platform", "win32"), patch.dict(play.os.environ, {"LOCALAPPDATA":str(low.parent/"Local")}):
        assert play.session_log(root, folder.name, "OWR")[0] == source
print("OWR session, grenade counts, Linux and Windows log paths and restore OK")
