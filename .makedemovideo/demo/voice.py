"""Author voice takes: trim to speech by the take's own noise floor, clean, level-match."""
import array
import math
import re
import statistics
import subprocess
from pathlib import Path

from .clips import duration

RATE = 48000
HOP = 0.02  # analysis window, s
TAIL_CUT = 0.2  # the Enter keystroke that ends every take
MARGIN_DB = 8.0  # speech = floor + margin
PAD = (0.06, 0.15)  # kept before/after speech
TARGET_DB = -20.0  # mean level after gain
CLEAN = "highpass=f=80,afftdn=nr=10:nf={floor:.0f},afade=t=in:d=0.02,afade=t=out:st={fade:.3f}:d=0.04"


def _ffmpeg(*args: str) -> str:
    return subprocess.run(("ffmpeg", "-y", "-hide_banner", *args), capture_output=True, text=True, check=True).stderr


def levels(path: Path) -> list[float]:
    """RMS dBFS per HOP window."""
    pcm = subprocess.run(("ffmpeg", "-v", "error", "-i", str(path), "-f", "s16le", "-ac", "1", "-ar", str(RATE), "-"),
                         capture_output=True, check=True).stdout
    a, w = array.array("h", pcm), round(RATE * HOP)
    return [20 * math.log10(max(1e-9, math.sqrt(sum(x * x for x in a[i:i + w]) / w) / 32768))
            for i in range(0, len(a) - w + 1, w)]


def noise_floor(db: list[float]) -> float:
    return statistics.median(sorted(db)[:max(1, len(db) // 5)])


def speech_span(db: list[float]) -> tuple[float, float, float]:
    """(start, end, floor) of speech, excluding the keystroke tail."""
    usable = db[:max(1, len(db) - round(TAIL_CUT / HOP))]
    floor = noise_floor(usable)
    loud = [i for i, d in enumerate(usable) if d > floor + MARGIN_DB] or [0, len(usable) - 1]
    end = len(usable) * HOP
    return max(0.0, loud[0] * HOP - PAD[0]), min(end, (loud[-1] + 1) * HOP + PAD[1]), floor


def mean_db(path: Path) -> float:
    return float(re.search(r"mean_volume: (-?[\d.]+) dB", _ffmpeg("-i", str(path), "-af", "volumedetect", "-f", "null", "-")).group(1))


def peak_db(path: Path) -> float:
    return float(re.search(r"max_volume: (-?[\d.]+) dB", _ffmpeg("-i", str(path), "-af", "volumedetect", "-f", "null", "-")).group(1))


def clean(raw: Path, out: Path) -> None:
    start, end, floor = speech_span(levels(raw))
    tmp = out.with_suffix(".tmp.wav")
    af = CLEAN.format(floor=max(-80.0, min(-20.0, floor)), fade=max(0.0, end - start - 0.04))
    _ffmpeg("-ss", f"{start:.3f}", "-to", f"{end:.3f}", "-i", str(raw), "-af", af, "-ac", "1", "-ar", str(RATE), str(tmp))
    gain = TARGET_DB - mean_db(tmp)
    _ffmpeg("-i", str(tmp), "-af", f"volume={gain:.2f}dB,alimiter=limit=0.89", str(out))
    tmp.unlink()


def verdict(raw: Path, out: Path) -> str:
    p = peak_db(raw)
    warn = "  (quiet: move closer)" if p < -15 else "  (clipping: back off)" if p > -0.3 else ""
    return f"  {duration(out):.1f}s of speech, raw peak {p:.1f} dB{warn}"
