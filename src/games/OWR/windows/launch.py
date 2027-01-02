"""Start the GOG screen game on Windows. Never start the VR game."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "common"))
from layout import LOCAL
from windows.gog import launch

if __name__ == "__main__":
    game = LOCAL / "runtime/OWR/Touch"
    launch(game / "OperationWolf.exe", "OWR", "Operation Wolf Returns: First Mission")
