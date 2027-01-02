"""Plan a short test, prepare a guide, or check one session after EXIT.

Use touch only for shooting tests. Use a pistol for HOD and HOD2. PASS covers the log only.
FAIL means a test rule was broken. CHECK means more evidence is needed.
Even one rejected shot needs review. Only the team can approve a release.
"""
import argparse
import hashlib
import importlib
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile

tests = Path(__file__).resolve().parent
sys.path[:0] = [str(tests / "common"), str(tests.parent / "src/common"), str(tests)]
from layout import LOCAL
from mono_build import build_guide


def report(game, selected, text, session=None):
    module = importlib.import_module(game + ".play")
    source = (tests.parent / "src/games" / game / "Touch2Aim.cs").read_text(encoding="utf-8")
    version = re.search(r'BepInPlugin\(.*?"([\d.]+)"\)', source)[1]
    passed = True

    def check(label, pattern, rule=lambda: True, multiple=False):
        nonlocal passed
        rows = list(re.finditer(pattern, text))
        ok = bool(rows) and (multiple or len(rows) == 1) and rule(*map(int, rows[0].groups()))
        passed &= ok
        print("[PASS]" if ok else "[CHECK]", label, rows[0][0] if rows else "(no record)")

    check("one launch", r"Loading \[Touch2Aim [\d.]+\]")
    check("version", re.escape("Loading [Touch2Aim " + version + "]"))
    check("input", "OWR input ready" if game == "OWR" else "Input ready, player 1 only")
    if session:
        check("session", "Guide session " + re.escape(session) + r"(?![\w-])")
    if session or "Guide session " in text:
        check("one guide", r"Guide session ")
        check("guide", r"Guide drawn \d+x\d+")
    if game != "OWR":
        check("shutdown summary", r"Touch holds read by game=(\d+)",
              lambda n: "hold" not in selected or n > 0)
        if game == "HOD2":
            check("HOD2 summary", r"Weapon total fire=")
        else:
            check("HOD summary", r"Aim totals taps=")
    shooting = module.inspect_log(text, selected, check)
    result = "PASS" if passed else "CHECK"
    if shooting and shooting != "PASS":
        result = shooting
    print(f"[{result}] Log result")
    for name in selected:
        print("[USER]", module.cases[name][1])
    print("[AI] Check EXIT, display and any errors separately. Log checks alone do not prove success.")
    return result == "PASS"


def replace_dll(path, data):
    # Keep the live file intact if the write fails.
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        new = Path(tmp) / "copy"
        new.write_bytes(data)
        shutil.copymode(path, new)
        os.replace(new, path)


def prepare(runtime, work, game, managed, title, steps, selected, install):
    bep = runtime / "BepInEx"
    plugin = bep / "plugins/Touch2Aim.dll"
    active = work / "active.json"
    if active.exists() or plugin.is_symlink() or not plugin.is_file():
        raise SystemExit("Check the existing test or Touch2Aim.dll before setup")
    original = plugin.read_bytes()
    # The plugin attribute stores the ID as a short length-prefixed string.
    plugin_id = ("local.touch2aim." + game.lower()).encode()
    plugin_id = bytes([len(plugin_id)]) + plugin_id
    if plugin_id not in original or b"local.touch2aim.guide" in original:
        raise SystemExit("Expected the normal plugin for this game")
    work.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="run-", dir=work))
    font = "Arial"
    output = build_guide(game, managed, bep / "core", folder, folder.name,
                         title, steps, font, bool({"aim", "fire"}.intersection(selected)))
    print("Test build:", output)
    if install:
        backup = folder / "original.dll"
        backup.write_bytes(original)
        if backup.read_bytes() != original or plugin.read_bytes() != original:
            raise SystemExit("Check the backup and the current plugin")
        with active.open("x", encoding="utf-8") as stream:
            json.dump(dict(run=folder.name, selected=selected, runtime=str(runtime.resolve()),
                           backup=hashlib.sha256(original).hexdigest()), stream)
        if plugin.read_bytes() != original:
            raise SystemExit("Plugin changed during build. Check the backup.")
        replace_dll(plugin, output.read_bytes())
        print("Use the normal touch launcher once. After EXIT run --finish with the same game and store.")
    return folder


def same_run(text, run):
    return re.findall(r"Guide session ([^\s]+)", text) == [run]


def player_logs(runtime, game=None):
    pattern = ("Virtuallyz Gaming/Operation Wolf Returns First Mission/Player.log"
               if game == "OWR" else "MegaPixel*/*/Player.log")
    if sys.platform == "win32":
        local = os.environ.get("LOCALAPPDATA")
        low = Path(local).parent / "LocalLow" if local else Path.home() / "AppData/LocalLow"
        yield from low.glob(pattern)
    else:
        users = runtime / "Prefix/drive_c/users"
        yield from users.glob("*/AppData/LocalLow/" + pattern)


def session_log(runtime, run, game=None):
    # Unity may write the final counts after BepInEx closes its log.
    log = runtime / "BepInEx/LogOutput.log"

    def read(path):
        if path.is_symlink() or not path.is_file():
            return ""
        try:
            return path.read_text(encoding="utf-8-sig", errors="replace")
        except OSError:
            return ""

    def finished(text):
        if game == "OWR":
            return same_run(text, run) and "OWR taps=" in text and "OWR secondTaps=" in text
        return (same_run(text, run) and "Touch holds read by game=" in text
                and ("Aim totals taps=" in text or "Weapon total fire=" in text))

    text = read(log)
    if not finished(text):
        for player in player_logs(runtime, game):
            candidate = read(player)
            if finished(candidate):
                return player, candidate
    return log, text


def finish(runtime, work, game):
    active = work / "active.json"
    info = json.loads(active.read_text(encoding="utf-8"))
    if not re.fullmatch(r"run-[a-z0-9_]+", info["run"]):
        raise SystemExit("Invalid session")
    folder = work / info["run"]
    plugin = runtime / "BepInEx/plugins/Touch2Aim.dll"
    if "runtime" in info and runtime.resolve() != Path(info["runtime"]):
        raise SystemExit("Use the same game folder as for --install.")
    if plugin.is_symlink() or not plugin.is_file():
        raise SystemExit("Check the plugin path before restoring.")
    original = (folder / "original.dll").read_bytes()
    if hashlib.sha256(original).hexdigest() != info["backup"]:
        raise SystemExit("Backup changed. No files replaced.")
    current = plugin.read_bytes()
    if current == original and "runtime" in info:
        active.rename(folder / "session.json")
        print("[CHECK] Original DLL already in place. No result recorded.")
        return False
    if current != (folder / "Touch2Aim.dll").read_bytes():
        raise SystemExit("Plugin changed. Keep the backup and inspect it before restoring.")
    replace_dll(plugin, original)
    active.rename(folder / "session.json")
    print("Original restored. Test folder:", folder)
    log, text = session_log(runtime, info["run"], game)
    if not same_run(text, info["run"]):
        print("[CHECK] No log for this test. No result recorded.")
        return False
    print("Log source:", log.name)
    (folder / "test.log").write_text(text, encoding="utf-8")
    return report(game, info["selected"], text, info["run"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game", choices=["HOD", "HOD2", "OWR"], nargs="?")
    parser.add_argument("--store", choices=["gog", "steam"], default="gog")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--list", action="store_true")
    mode.add_argument("--case", action="append", help="Repeat to combine related tests")
    mode.add_argument("--all", action="store_true", help="Basic tests only")
    mode.add_argument("--finish", action="store_true", help="Restore after EXIT, then read the test log")
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--managed", type=Path, help="Build using this game's Managed directory")
    action.add_argument("--log", type=Path, help="Review a saved log without changing files")
    parser.add_argument("--install", action="store_true", help="Back up and install the test DLL with the game closed")
    args = parser.parse_args()
    if (args.list or args.finish) and (args.log or args.managed):
        parser.error("Use --list or --finish separately")
    if args.install and not args.managed:
        parser.error("--install needs --managed")
    if args.list and not (args.managed or args.log):
        for game in [args.game] if args.game else ["HOD", "HOD2", "OWR"]:
            for key, pair in importlib.import_module(game + ".play").cases.items():
                print(game, key, pair[0])
        return True
    game = args.game
    if not game or (game != "HOD" and args.store == "steam"):
        parser.error("Choose HOD GOG/Steam, HOD2 GOG or OWR GOG")
    runtime = LOCAL / "runtime" / game / ("Steam/Touch" if args.store == "steam" else "Touch")
    if sys.platform == "win32" and game == "HOD" and args.store == "gog" and (args.managed or args.finish):
        directory = os.getenv("TOUCH2AIM_HOD_DIR")
        if not directory or not Path(directory).is_absolute():
            parser.error("Set TOUCH2AIM_HOD_DIR to the full path of the Windows GOG copy.")
        runtime = Path(directory).resolve()
    work = LOCAL / "play-tests" / game / args.store
    if args.finish and not (args.managed or args.log):
        return finish(runtime, work, game)
    cases = importlib.import_module(game + ".play").cases
    requested = set(args.case or [])
    if requested - cases.keys():
        parser.error("Unknown case. See --list")
    selected = [key for key in cases if args.all or key in requested]
    if not selected:
        parser.error("Choose --case from --list or use --all")
    if args.log:
        return report(game, selected, args.log.read_text(encoding="utf-8-sig", errors="replace"))
    title = game + " / " + args.store + " / " + ", ".join(selected)
    lines = []
    for name in selected:
        step = cases[name][0]
        if name == "character" and selected[-1] != name:
            step += " Tap Start again."
        lines.append("- " + step)
    lines.append("- Use EXIT to finish. Use the mouse if needed.")
    steps = "\n".join(lines)
    print(title, steps, sep="\n")
    if args.managed:
        prepare(runtime, work, game, args.managed.resolve(), title, steps, selected, args.install)
    return True


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
