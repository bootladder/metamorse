"""Narration clip state per board: audio/<board>/<id>.wav plus <id>.json {text, source}."""
import json
import wave
from dataclasses import asdict, dataclass
from pathlib import Path

from .model import Board, narrated
from .paths import BoardPaths

TTS, VOICE = "tts", "voice"


@dataclass(frozen=True)
class Meta:
    text: str  # the line the clip was made from
    source: str  # TTS | VOICE


def read_meta(p: BoardPaths, clip: str) -> Meta | None:
    f = p.meta(clip)
    return Meta(**json.loads(f.read_text())) if f.exists() else None


def write_meta(p: BoardPaths, clip: str, meta: Meta) -> None:
    p.meta(clip).write_text(json.dumps(asdict(meta)))


def status(p: BoardPaths, clip: str, text: str) -> str:
    """missing | tts | voice | stale tts | stale voice"""
    m = read_meta(p, clip)
    if m is None or not p.wav(clip).exists():
        return "missing"
    return m.source if m.text == text else f"stale {m.source}"


def duration(path: Path) -> float:
    with wave.open(str(path)) as w:
        return w.getnframes() / w.getframerate()


def measure(board: Board, p: BoardPaths) -> dict[str, float]:
    d = {c: round(duration(p.wav(c)), 3) for c, _ in narrated(board) if p.wav(c).exists()}
    p.durations.write_text(json.dumps(d, indent=1))
    return d


def durations(p: BoardPaths) -> dict[str, float]:
    return json.loads(p.durations.read_text()) if p.durations.exists() else {}


def report(board: Board, p: BoardPaths) -> str:
    d = measure(board, p)
    rows = (f"{c:16} {d.get(c, 0.0):5.2f}s  {status(p, c, t)}" for c, t in narrated(board))
    return "\n".join((*rows, f"total narration {sum(d.values()):.1f}s"))
