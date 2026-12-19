"""Lossless x11grab of the stage display. x11grab stamps frames with wall time; its start is read back from the log."""
import re
import subprocess
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from .host import DISPLAY, FPS, SIZE_ARG


def _cmd(out: Path) -> tuple[str, ...]:
    return (
        "nice", "-n", "19", "ffmpeg", "-y", "-f", "x11grab", "-draw_mouse", "0", "-framerate", str(FPS),
        "-video_size", SIZE_ARG, "-i", DISPLAY, "-c:v", "libx264rgb", "-preset", "ultrafast", "-crf", "0", str(out),
    )


def log_path(out: Path) -> Path:
    return out.with_suffix(".log")


@contextmanager
def recording(out: Path) -> Iterator[None]:
    with log_path(out).open("w") as err:
        proc = subprocess.Popen(_cmd(out), stdin=subprocess.PIPE, stderr=err)
        try:
            yield
        finally:
            proc.communicate(b"q", timeout=30)


def start_time(out: Path) -> float:
    """Wall time of the first captured frame."""
    return float(re.search(r"start: ([\d.]+)", log_path(out).read_text()).group(1))
