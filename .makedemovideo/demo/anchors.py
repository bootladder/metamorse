"""Named anchors → frame rects, resolved live on the stage.

osd | osd.{where,status,footer} | osd.row.<letter>   geometry from the OSD's own widgets (stage/osd_probe.py)
term | browser | xeyes                               windows by WM_CLASS
"""
import json
import time
from dataclasses import dataclass
from pathlib import Path

from . import xwin
from .host import SIZE
from .model import Rect

CLASSES = {"term": "^Alacritty$", "browser": "^firefox", "xeyes": "^XEyes$"}
OSD_NAME = "^metamorse$"  # the OSD toplevel's WM_NAME
POLL, MIN_COLOURS = 0.08, 3  # an unpainted surface shows the flat desktop beneath it


@dataclass(frozen=True)
class Stage:
    run: Path

    def osd(self) -> dict | None:
        f = self.run / "osd.json"
        return json.loads(f.read_text()) if f.exists() else None


def on_screen(r: Rect) -> bool:
    return r.x < SIZE[0] and r.y < SIZE[1] and r.x + r.w > 0 and r.y + r.h > 0


def osd_part(facts: dict, part: str) -> list[int] | None:
    if not part:
        return facts["window"]
    head, _, letter = part.partition(".")
    return facts["rows"].get(letter) if head == "row" else facts.get(head)


def osd(part: str, st: Stage) -> tuple[str, Rect] | None:
    """Only while shown: the OSD stays mapped, parked off-screen, between menus."""
    facts, found = st.osd(), xwin.search("--name", OSD_NAME)
    if facts is None or found is None or not on_screen(Rect(*facts["window"])):
        return None
    r = osd_part(facts, part)
    return None if r is None else (found[0], Rect(*r))


def resolve(name: str, st: Stage) -> tuple[str, Rect] | None:
    head, _, rest = name.partition(".")
    return osd(rest, st) if head == "osd" else xwin.search("--class", CLASSES[head])


def settle(name: str, timeout: float, stage: Stage, samples: int = 2) -> tuple[Rect, float] | None:
    """(rect, wall time) once the anchor's window is painted and identical across `samples` polls
    (1: first painted frame, for marks; 2: stopped changing, before acting)."""
    deadline, prev, streak = time.time() + timeout, None, 0
    while time.time() < deadline:
        found = resolve(name, stage)
        digest, colours = xwin.content(found[0]) if found else (None, 0)
        painted = colours >= MIN_COLOURS
        streak = streak + 1 if painted and digest == prev else int(painted)
        if streak >= samples:
            return found[1], time.time()
        prev = digest
        time.sleep(POLL)
    return None


def gone(name: str, until: float, stage: Stage) -> float:
    """Wall time the anchor stops resolving, or `until`."""
    while time.time() < until and resolve(name, stage) is not None:
        time.sleep(POLL)
    return min(time.time(), until)
