"""Use the real poll loop, hold gate and skip callbacks."""
import tempfile
from pathlib import Path
from mono_build import run_model, tests

src = (tests.parent / "src/games/HOD/Touch2Aim.cs").read_text(encoding="utf-8")
# Only open the test copy to the model and its callbacks.
for name in ("Begin", "BeginEnding", "BeforeTimer", "End", "EndEnding"):
    src = src.replace("static void " + name + "(", "public static void " + name + "(")
with tempfile.TemporaryDirectory() as folder:
    copy = Path(folder) / "Touch2Aim.cs"
    copy.write_text(src.replace("public class Touch2Aim :", "public partial class Touch2Aim :"),
                    encoding="utf-8")
    run_model("HOD", [tests / "HOD/Hold.cs", copy])
