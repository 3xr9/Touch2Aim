"""Mono compiler for game tests and the on-screen guide."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from layout import LOCAL

tests = Path(__file__).resolve().parents[1]
root = Path(os.environ.get("MONO_ROOT") or LOCAL / "deps/mono")
env = os.environ.copy()
facade = "netstandard"
if (root / "bin/mono.exe").is_file():
    mono = str(root / "bin/mono.exe")
    lib = root / "lib/mono/4.5"
    compiler = [mono, str(lib / "mcs.exe")]
    facade = lib / "Facades/netstandard.dll"
elif (root / "usr/bin/mono").is_file():
    mono = str(root / "usr/bin/mono")
    lib = root / "usr/lib/mono/4.5"
    facade = lib / "Facades/netstandard.dll"
    env.update(MONO_PATH=str(lib), MONO_CFG_DIR=str(root / "etc"))
    compiler = [mono, str(lib / "mcs.exe")]
elif shutil.which("mono") and shutil.which("mcs"):
    mono = shutil.which("mono")
    compiler = [shutil.which("mcs")]
    for folder in (Path(mono).resolve().parents[1], Path("/usr")):
        path = folder / "lib/mono/4.5/Facades/netstandard.dll"
        if path.is_file():
            facade = path
            break
else:
    mono = compiler = None

def run_model(game, files):
    if not compiler:
        print("SKIP", game, "C# tests: Mono and mcs are required")
        raise SystemExit(77)
    with tempfile.TemporaryDirectory() as tmp:
        exe = Path(tmp) / "InputTest.exe"
        subprocess.run([*compiler, "-out:" + str(exe), tests / "common/Model.cs",
                        *files], env=env, check=True)
        subprocess.run([mono, exe], env=env, check=True)

def build_guide(game, managed, core, folder, session, title, steps, font, trace):
    """Build a separate test copy. The normal build never includes the guide."""
    import json
    if not compiler:
        raise RuntimeError("Mono and mcs are required")
    source = tests.parent / "src/games" / game
    plan = folder / "Plan.cs"
    fields = dict(Title=title, Steps=steps, Font=font, Id=session)
    plan.write_text("static class Plan {\n" + "".join(
        f"public const string {key} = {json.dumps(value, ensure_ascii=False)};\n"
        for key, value in fields.items()) + "}\n", encoding="utf-8")
    files = [source / "Touch2Aim.cs", tests / "common/TestGuide.cs", plan]
    modules = ["Assembly-CSharp", "UnityEngine.CoreModule", "UnityEngine",
               "UnityEngine.IMGUIModule", "UnityEngine.TextRenderingModule", "UnityEngine.UI"]
    if game == "OWR":
        files.extend([source / "Aim.cs", tests / "OWR/GrenadeGuide.cs"])
        modules.extend(["Virtuallyz", "Virtuallyz.VRShooter", "Virtuallyz.OperationWolf"])
    elif game == "HOD2":
        files.append(source / "Menu.cs")
        modules.append("Unity.InputSystem")
    else:
        modules.extend(["Rewired_Core", "UnityEngine.InputLegacyModule"])
        if trace:
            # Set this only in the test copy for aim or fire, before the game reads it.
            src = files[0].read_text(encoding="utf-8")
            flag = 'Environment.GetEnvironmentVariable("TOUCH2AIM_AIM_TRACE")=="1"'
            if src.count(flag) != 1:
                raise RuntimeError("Check the HOD trace switch")
            files[0] = folder / "Touch2Aim.cs"
            files[0].write_text(src.replace(flag, "true"), encoding="utf-8")
    refs = [core / "BepInEx.dll", core / "0Harmony.dll"]
    refs.extend(managed / (m + ".dll") for m in modules)
    output = folder / "Touch2Aim.dll"
    subprocess.run([*compiler, "-target:library", "-codepage:65001", "-out:" + str(output),
                    *("-r:" + str(r) for r in [facade, *refs]), *files], env=env, check=True)
    return output
