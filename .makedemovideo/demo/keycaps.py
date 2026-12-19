"""Keycasts, bottom centre: popping keycaps with '+' between; Morse as a Meta cap lit per mark under a trail of
dots and dashes, each letter in gold once it resolves."""
from functools import singledispatch
from itertools import accumulate, pairwise

from .ass import Event, pop, rounded_rect, shape
from .host import SIZE
from .model import Cast, Keyed

FONT_PX = 50
CHAR_W = 0.6 * FONT_PX  # JetBrains Mono advance
PAD, MIN_W, H, SEP = 28, 88, 86, 58
Y = SIZE[1] - 125
X = SIZE[0] - 320  # right of the OSD, which sits centred at 70% height
MODS = {"Super", "Ctrl", "Alt", "Shift", "Meta"}
FACE = {True: ("&HEE687B&", "&HB03F4B&", "&HFFFFFF&"), False: ("&HF2F2F2&", "&H988F8A&", "&H231D1B&")}  # fill, edge, ink
LIT = ("&H79D4FF&", "&H2E8FC9&", "&H231D1B&")  # held: gold

META_W = 190
TRAIL_Y = Y - 112
DOT, DASH, MARK_H, MARK_SEP, LETTER_W, LETTER_SEP = 26, 78, 26, 16, 44, 40
INK, GOLD = "&HF2F2F2&", "&H79D4FF&"


def widths(keys: tuple[str, ...]) -> list[float]:
    return [max(MIN_W, len(k) * CHAR_W + 2 * PAD) for k in keys]


def centres(ws: list[float], sep: float = SEP) -> list[float]:
    left = X - (sum(ws) + sep * (len(ws) - 1)) / 2
    starts = accumulate((w + sep for w in ws[:-1]), initial=left)
    return [s + w / 2 for s, w in zip(starts, ws)]


def body(w: float, x: float, colours: tuple[str, str, str], tags: str) -> str:
    fill, edge, _ = colours
    return shape(rounded_rect(w, H, 14), f"\\an5\\pos({x:.0f},{Y})\\1c{fill}\\bord0\\xshad0\\yshad7\\4c{edge}{tags}")


def cap(key: str, w: float, x: float, t0: float, t1: float, colours: tuple, tags: str, layer: int = 3) -> list[Event]:
    face = f"{{\\an5\\pos({x:.0f},{Y - 2})\\1c{colours[2]}{tags}}}{key}"
    return [Event(t0, t1, "Shape", body(w, x, colours, tags), layer), Event(t0, t1, "Cap", face, layer + 1)]


@singledispatch
def events(c) -> list[Event]:
    raise TypeError(c)


@events.register
def _(c: Cast) -> list[Event]:
    ws = widths(c.keys)
    xs = centres(ws)
    anim = f"{pop() if c.pop else ''}\\fad(0,120)"
    caps = [e for k, w, x in zip(c.keys, ws, xs) for e in cap(k, w, x, c.t0, c.t1, FACE[k in MODS], anim)]
    pluses = [Event(c.t0, c.t1, "Plus", f"{{\\an5\\pos({(a + wa / 2 + b - wb / 2) / 2:.0f},{Y})\\fad(0,120)}}+", 4)
              for (a, wa), (b, wb) in pairwise(zip(xs, ws))]
    return caps + pluses


def trail_layout(codes: tuple[str, ...]) -> tuple[list[float], list[float]]:
    """Centres of every mark and of every letter, laid out for the whole keyed path."""
    items = [w for code in codes for w in (*(DOT if s == "." else DASH for s in code), LETTER_W)]
    seps = [LETTER_SEP if i and (prev == LETTER_W or w == LETTER_W) else MARK_SEP
            for i, (prev, w) in enumerate(zip([0, *items], items))]
    left = X - (sum(items) + sum(seps[1:])) / 2
    starts = list(accumulate((w + s for w, s in zip(items[:-1], seps[1:])), initial=left))
    centres_ = [s + w / 2 for s, w in zip(starts, items)]
    ends = list(accumulate(len(code) + 1 for code in codes))
    letters = [centres_[e - 1] for e in ends]
    marks = [x for i, x in enumerate(centres_) if i + 1 not in ends]
    return marks, letters


def mark_shape(symbol: str, x: float, t0: float, t1: float) -> Event:
    w = DOT if symbol == "." else DASH
    tags = f"\\an5\\pos({x:.0f},{TRAIL_Y})\\1c{INK}\\bord0\\shad0{pop(150, (80, 160))}\\fad(0,150)"
    return Event(t0, t1, "Shape", shape(rounded_rect(w, MARK_H, MARK_H / 2), tags), 3)


def letter_text(letter: str, x: float, t0: float, t1: float) -> Event:
    return Event(t0, t1, "Cap", f"{{\\an5\\pos({x:.0f},{TRAIL_Y})\\1c{GOLD}{pop(160, (90, 180))}\\fad(0,150)}}{letter.upper()}", 4)


@events.register
def _(k: Keyed) -> list[Event]:
    mark_xs, letter_xs = trail_layout(k.codes)
    symbols = "".join(k.codes)
    x = X
    base = cap("Meta", META_W, x, k.t0, k.t1, FACE[True], "\\fad(120,150)")
    lit = [e for d, u in k.marks for e in cap("Meta", META_W, x, k.t0 + d, k.t0 + u, LIT, pop(112, (60, 120)), 5)]
    marks = [mark_shape(s, mx, k.t0 + d, k.t1) for s, mx, (d, _) in zip(symbols, mark_xs, k.marks)]
    letters = [letter_text(c, lx, k.t0 + r, k.t1) for c, lx, r in zip(k.letters, letter_xs, k.resolved)]
    return base + lit + marks + letters
