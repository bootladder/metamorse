"""Minimal ASS (libass) document plus drawing/animation primitives."""
from collections.abc import Iterable
from dataclasses import dataclass

# style colours &HAABBGGRR; inline colours &HBBGGRR&
FG, DIM, ACCENT, GOLD = "&H00E6E6E6", "&H00988F8A", "&H00559E2F", "&H0079D4FF"
SHADOW = "&H80000000"


@dataclass(frozen=True)
class Style:
    name: str
    font: str
    size: int
    colour: str = FG
    back: str = SHADOW
    bold: bool = False
    outline: float = 0
    align: int = 5

    def line(self) -> str:
        return (f"Style: {self.name},{self.font},{self.size},{self.colour},{self.colour},{self.back},{self.back},"
                f"{-1 if self.bold else 0},0,0,0,100,100,0,0,1,{self.outline},0,{self.align},0,0,0,1")


@dataclass(frozen=True)
class Event:
    t0: float
    t1: float
    style: str
    text: str
    layer: int = 0

    def line(self) -> str:
        return f"Dialogue: {self.layer},{ts(self.t0)},{ts(self.t1)},{self.style},,0,0,0,,{self.text}"


STYLES = (
    Style("Title", "JetBrains Mono", 112, bold=True),
    Style("Sub", "Lato", 44, DIM),
    Style("Gap", "Lato", 28),
    Style("Code", "JetBrains Mono", 38, ACCENT),
    Style("Banner", "JetBrains Mono", 120, bold=True, outline=3),
    Style("Cap", "JetBrains Mono", 50, bold=True),
    Style("Plus", "Lato", 46, FG, bold=True, outline=2),
    Style("Label", "Lato", 32, GOLD, bold=True, outline=2),
    Style("Shape", "Lato", 20, align=7),
)


def ts(t: float) -> str:
    h, cs = divmod(round(t * 100), 360000)
    m, cs = divmod(cs, 6000)
    s, cs = divmod(cs, 100)
    return f"{h}:{m:02}:{s:02}.{cs:02}"


def fad(text: str, in_ms: int, out_ms: int) -> str:
    return f"{{\\fad({in_ms},{out_ms})}}{text}"


def card(lines: Iterable[tuple[str, str]]) -> str:
    return "\\N".join(f"{{\\r{style}}}{text}" for style, text in lines)


def rounded_rect(w: float, h: float, r: float) -> str:
    """Drawing path, origin top-left."""
    return (f"m {r} 0 l {w - r} 0 b {w} 0 {w} 0 {w} {r} l {w} {h - r} b {w} {h} {w} {h} {w - r} {h} "
            f"l {r} {h} b 0 {h} 0 {h} 0 {h - r} l 0 {r} b 0 0 0 0 {r} 0")


def shape(path: str, tags: str) -> str:
    return f"{{{tags}\\p1}}{path}{{\\p0}}"


def pop(scale: int = 140, settle: tuple[int, int] = (90, 170)) -> str:
    """Overshoot entrance: scale → 92% → 100%."""
    a, b = settle
    return f"\\fscx{scale}\\fscy{scale}\\t(0,{a},\\fscx92\\fscy92)\\t({a},{b},\\fscx100\\fscy100)"


def pulse(duration_ms: int, period: int = 700) -> str:
    """Outline breathing between thin/faint and thick/solid for duration_ms."""
    half = period // 2
    hi, lo = "\\bord7\\3a&H00&", "\\bord3\\3a&H60&"
    return "".join(f"\\t({k},{k + half},{hi})\\t({k + half},{k + period},{lo})" for k in range(0, duration_ms, period))


def document(size: tuple[int, int], events: Iterable[Event]) -> str:
    return "\n".join((
        "[Script Info]", "ScriptType: v4.00+", f"PlayResX: {size[0]}", f"PlayResY: {size[1]}",
        "WrapStyle: 2", "ScaledBorderAndShadow: yes", "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, "
        "Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, "
        "MarginL, MarginR, MarginV, Encoding",
        *(s.line() for s in STYLES), "",
        "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
        *(e.line() for e in events), "",
    ))
