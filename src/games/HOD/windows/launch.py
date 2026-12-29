"""Start the Windows copy of GOG HOD."""
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "common"))
from windows.gog import launch

if __name__ == "__main__":
    if not os.getenv("TOUCH2AIM_HOD_DIR"):
        sys.exit("Set TOUCH2AIM_HOD_DIR to the external Windows HOD directory")
    game = Path(os.environ["TOUCH2AIM_HOD_DIR"]).resolve()
    os.environ.setdefault("TOUCH2AIM_HOD_CREDITS", "1")
    launch(game / "The House of the Dead Remake.exe", "HOD", "The House of the Dead Remake")
