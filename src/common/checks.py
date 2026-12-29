"""Check game files by role. Only third-party files have fixed hashes."""
import hashlib
from pathlib import Path

DEPENDENCIES = {}
for line in Path(__file__).with_name("BEPINEX.sha256").read_text().splitlines():
    digest, name = line.split("  ")
    DEPENDENCIES[name] = digest


def require(path, digest=None):
    if path.is_symlink() or not path.is_file() or not path.stat().st_size:
        raise RuntimeError(f"Missing or unsafe file: {path}")
    if digest and hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise RuntimeError(f"Unexpected dependency: {path}")


def check_gog(exe):
    # The Steam copy can have the same exe name.
    if exe.parent.parent.name.lower() == "common" and exe.parent.parent.parent.name.lower() == "steamapps":
        raise RuntimeError("Use the Steam launcher for a Steam installation")
    require(exe)
    require(exe.parent / (exe.stem + "_Data/Managed/Assembly-CSharp.dll"))
