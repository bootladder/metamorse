"""Storyboard types. A beat lasts at least as long as its narration; its actions start with it."""
from collections.abc import Iterator
from dataclasses import dataclass


@dataclass(frozen=True)
class Key:
    combo: str  # xdotool key syntax


@dataclass(frozen=True)
class Hold:
    keys: tuple[str, ...]
    secs: float | None = None  # None: until the beat's narration ends


@dataclass(frozen=True)
class Type:
    text: str
    delay: float = 0.13
    cast: bool = True  # keycast the text as it grows


@dataclass(frozen=True)
class Morse:
    """Key `letters` in Morse on the scripted Meta key, each letter left to resolve before the next."""
    letters: str


@dataclass(frozen=True)
class Wait:
    secs: float


@dataclass(frozen=True)
class Until:
    """Wait until `lead` seconds before the beat's narration ends."""
    lead: float = 0.0


@dataclass(frozen=True)
class Settle:
    """Wait until an anchor is on screen and its window stops changing."""
    anchor: str
    timeout: float = 3.0


Action = Key | Hold | Type | Morse | Wait | Until | Settle


@dataclass(frozen=True)
class Rect:
    x: int
    y: int
    w: int
    h: int


@dataclass(frozen=True)
class Pulse:
    """Pulsing outline on a named anchor (see anchors.py); starts once the anchor is painted."""
    anchor: str
    label: str = ""
    delay: float = 0.0


@dataclass(frozen=True)
class Banner:
    text: str


Mark = Pulse | Banner


@dataclass(frozen=True)
class Beat:
    id: str  # stable: names the narration clip and the take log entry
    say: str | None = None
    actions: tuple[Action, ...] = ()
    min_s: float = 0.0
    marks: tuple[Mark, ...] = ()


Line = tuple[str, str]  # (style, text)


@dataclass(frozen=True)
class Scene:
    id: str
    beats: tuple[Beat, ...]
    card: tuple[Line, ...] | None = None  # None: captured live
    clip: bool = False  # footage performed by the author: clips/<board>/<scene>.mp4 (evidence slot)
    features: tuple[str, ...] = ()  # ids from storyboards/features.py this scene demonstrates


@dataclass(frozen=True)
class Board:
    name: str
    scenes: tuple[Scene, ...]
    prelude: tuple[Action, ...] = ()  # off camera, before capture
    gap: float = 0.2  # silence after each narration clip


@dataclass(frozen=True)
class Cast:
    """Keycaps shown over [t0, t1); pop animates their entrance."""
    keys: tuple[str, ...]
    t0: float
    t1: float
    pop: bool = True


@dataclass(frozen=True)
class Keyed:
    """A Morse keycast over [t0, t1): per letter its code; marks (down, up) and letter resolutions relative to t0."""
    codes: tuple[str, ...]
    letters: str
    t0: float
    t1: float
    marks: tuple[tuple[float, float], ...]
    resolved: tuple[float, ...]


Keycast = Cast | Keyed


def captured(board: Board) -> tuple[Scene, ...]:
    return tuple(s for s in board.scenes if s.card is None and not s.clip)


def narrated(board: Board) -> Iterator[tuple[str, str]]:
    return ((b.id, b.say) for s in board.scenes for b in s.beats if b.say)


def beat_len(beat: Beat, narr: float, gap: float) -> float:
    return max(narr + gap if beat.say else 0.0, beat.min_s)
