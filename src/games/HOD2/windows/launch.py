"""Start the Windows copy of GOG HOD2."""
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "common"))
from layout import LOCAL
from windows.gog import launch

if __name__ == "__main__":
    game = LOCAL / "runtime/HOD2/Touch"
    os.environ.setdefault("TOUCH2AIM_HOD2_CREDITS", "1")
    launch(game / "THE HOUSE OF THE DEAD 2 Remake.exe", "HOD2", "THE HOUSE OF THE DEAD 2: Remake")
