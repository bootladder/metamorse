"""Window facts on the stage display (xdotool, ImageMagick)."""
import subprocess

from .host import XENV
from .model import Rect


def _x(*cmd: str) -> str:
    return subprocess.run(cmd, env=XENV, capture_output=True, text=True).stdout


def geometry(wid: str) -> Rect:
    g = dict(kv.split("=") for kv in _x("xdotool", "getwindowgeometry", "--shell", wid).split())
    return Rect(int(g["X"]), int(g["Y"]), int(g["WIDTH"]), int(g["HEIGHT"]))


def search(*query: str) -> tuple[str, Rect] | None:
    """Largest visible window matching an xdotool search (helpers share names and classes with the real one)."""
    found = [(wid, geometry(wid)) for wid in _x("xdotool", "search", "--onlyvisible", *query).split()]
    return max(found, key=lambda f: f[1].w * f[1].h, default=None)


def content(wid: str) -> tuple[str, int]:
    """(pixel hash, distinct colours) of a window's image."""
    out = _x("import", "-window", wid, "-format", "%#|%k", "info:")
    digest, _, colours = out.partition("|")
    return digest, int(colours or 0)
