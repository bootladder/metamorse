"""Runs storyboard actions on the stage display; returns their keycasts."""
import time
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from functools import partial, singledispatch
from itertools import chain

from .app import TIMING, code_for
from .model import Action, Cast, Hold, Key, Keycast, Keyed, Morse, Settle, Type, Until, Wait

LINGER = 1.1  # keycast visible after a press
MIN_HOLD = 1.4
MORSE_LINGER = 1.0  # Morse keycast visible after its last letter resolves
NAMES = {
    "super": "Super", "Super_L": "Super", "ctrl": "Ctrl", "Control_L": "Ctrl", "alt": "Alt", "Alt_L": "Alt",
    "grave": "`", "Return": "Enter", "Escape": "Esc",
}
MARK_UNITS = {".": 1, "-": 3}
GAP_UNITS = 1  # between marks of a letter
SETTLE_UNITS = 4  # after a letter's last mark: past the 2u char gap, so it resolves before the next


@dataclass(frozen=True)
class Ctx:
    xdo: Callable[..., None]
    until: float  # wall time the beat's narration ends
    settle: Callable[[str, float], object]  # anchors.settle bound to the stage
    meta: Callable[[bool], None]  # scripted Meta key edge


def names(keys: Iterable[str]) -> tuple[str, ...]:
    return tuple(NAMES.get(k, k.upper() if len(k) == 1 else k) for k in keys)


def keys_of(action: Action) -> tuple[str, ...]:
    """Display names of what an action presses (teleprompter cues)."""
    match action:
        case Key(combo):
            return names(combo.split("+"))
        case Hold(keys):
            return names(keys)
        case Type(text):
            return (text,)
        case Morse(letters):
            return tuple(f"Meta {code_for(c)} ({c})" for c in letters)
    return ()


@singledispatch
def perform(action, ctx: Ctx) -> list[Keycast]:
    raise TypeError(action)


@perform.register
def _(a: Wait, ctx: Ctx) -> list[Keycast]:
    time.sleep(a.secs)
    return []


@perform.register
def _(a: Until, ctx: Ctx) -> list[Keycast]:
    time.sleep(max(0.0, ctx.until - a.lead - time.time()))
    return []


@perform.register
def _(a: Settle, ctx: Ctx) -> list[Keycast]:
    if ctx.settle(a.anchor, a.timeout) is None:
        print(f"warning: {a.anchor} did not settle within {a.timeout}s")
    return []


@perform.register
def _(a: Key, ctx: Ctx) -> list[Keycast]:
    t = time.time()
    ctx.xdo("key", a.combo)
    return [Cast(keys_of(a), t, t + LINGER)]


@perform.register
def _(a: Hold, ctx: Ctx) -> list[Keycast]:
    t = time.time()
    ctx.xdo("keydown", *a.keys)
    time.sleep(a.secs if a.secs is not None else max(MIN_HOLD, ctx.until - time.time()))
    ctx.xdo("keyup", *reversed(a.keys))
    return [Cast(keys_of(a), t, time.time())]


def run(actions: Sequence[Action], ctx: Ctx) -> list[Keycast]:
    """Perform actions in order; their keycasts."""
    return list(chain.from_iterable(map(partial(perform, ctx=ctx), actions)))


def _type_char(a: Type, ctx: Ctx, n: int) -> Cast:
    t = time.time()
    ctx.xdo("type", a.text[n - 1])
    time.sleep(a.delay)
    return Cast((a.text[:n],), t, t + LINGER, pop=n == 1)


@perform.register
def _(a: Type, ctx: Ctx) -> list[Keycast]:
    casts = [_type_char(a, ctx, n) for n in range(1, len(a.text) + 1)]
    return casts if a.cast else []


def _mark(symbol: str, ctx: Ctx) -> tuple[float, float]:
    """One mark on the Meta key; its (down, up) wall times."""
    down = time.time()
    ctx.meta(True)
    time.sleep(MARK_UNITS[symbol] * TIMING.unit)
    up = time.time()
    ctx.meta(False)
    time.sleep(GAP_UNITS * TIMING.unit)
    return down, up


def _letter(code: str, ctx: Ctx) -> tuple[list[tuple[float, float]], float]:
    """Key one letter; its marks and the wall time the app resolves it (last up + char gap)."""
    marks = [_mark(s, ctx) for s in code]
    time.sleep((SETTLE_UNITS - GAP_UNITS) * TIMING.unit)
    return marks, marks[-1][1] + TIMING.char_gap_min


@perform.register
def _(a: Morse, ctx: Ctx) -> list[Keycast]:
    t0 = time.time()
    codes = tuple(map(code_for, a.letters))
    keyed = [_letter(c, ctx) for c in codes]
    marks = tuple((d - t0, u - t0) for ms, _ in keyed for d, u in ms)
    resolved = tuple(r - t0 for _, r in keyed)
    return [Keyed(codes, a.letters, t0, t0 + resolved[-1] + MORSE_LINGER, marks, resolved)]
