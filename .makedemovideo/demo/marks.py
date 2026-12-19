"""Placed attention marks (pulses, banner) → ASS events."""
from functools import singledispatch

from .ass import Event, pop, pulse, rounded_rect, shape
from .host import SIZE
from .model import Banner, Pulse, Rect
from .timeline import Placed

RING = "&H79D4FF&"  # gold
GROW = 4  # ring sits just outside the anchor


def centre(r: Rect) -> tuple[int, int]:
    return r.x + r.w // 2, r.y + r.h // 2


def label(text: str, r: Rect, t0: float, t1: float) -> list[Event]:
    """Beside the ring, on the side facing the frame centre."""
    if not text:
        return []
    _, y = centre(r)
    right_half = r.x + r.w / 2 > SIZE[0] / 2
    x, align, s = (r.x - 14, 6, f"{text} →") if right_half else (r.x + r.w + 14, 4, f"← {text}")
    return [Event(t0, t1, "Label", f"{{\\an{align}\\pos({x},{y})\\fad(150,200)}}{s}", 2)]


@singledispatch
def _events(mark, p: Placed) -> list[Event]:
    raise TypeError(mark)


@_events.register
def _(m: Pulse, p: Placed) -> list[Event]:
    r = Rect(p.rect.x - GROW, p.rect.y - GROW, p.rect.w + 2 * GROW, p.rect.h + 2 * GROW)
    x, y = centre(r)
    tags = (f"\\an5\\pos({x},{y})\\1a&HFF&\\3c{RING}\\bord5\\blur2\\shad0"
            f"{pop(118, (120, 220))}{pulse(round((p.t1 - p.t0) * 1000))}\\fad(0,200)")
    return [Event(p.t0, p.t1, "Shape", shape(rounded_rect(r.w, r.h, 10), tags), 2), *label(m.label, r, p.t0, p.t1)]


@_events.register
def _(m: Banner, p: Placed) -> list[Event]:
    x, y = SIZE[0] // 2, SIZE[1] // 2
    return [Event(p.t0, p.t1, "Banner", f"{{\\an5\\pos({x},{y}){pop(150, (140, 260))}\\fad(0,300)}}{m.text}", 2)]


def events(p: Placed) -> list[Event]:
    return _events(p.mark, p)
