"""Resolve private paths for both workspace and standalone checkouts."""
import os
from pathlib import Path

COMMON = Path(__file__).resolve().parent
SRC = COMMON.parent
REPO = SRC.parent
GAMES = SRC / "games"
override = os.getenv("TOUCH2AIM_LOCAL")
if override and not Path(override).is_absolute():
    raise RuntimeError("TOUCH2AIM_LOCAL must be absolute")
LOCAL = (Path(override) if override else REPO.with_name(
    "local" if REPO.name == "public" else REPO.name + "-local")).resolve()
if LOCAL == REPO or REPO in LOCAL.parents or LOCAL in REPO.parents:
    raise RuntimeError("Keep local data separate from the source tree")
