"""metamorse's own `run` on the stage, with the Meta key scripted.

Injected through metamorse's seams, PROJ untouched: an input registered as "script" (inputs.register) reads
edges from the FIFO $MMD_META ("1" down, "0" up) and stands in xdotool for uinput; the OSD is spawned through
osd_probe.py, which adds a geometry dump for anchors. Demod, Session, the OSD and dispatch are unmodified.
"""
import os
import select
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))

from metamorse import cli, inputs  # noqa: E402
from metamorse.core import Edge  # noqa: E402
from metamorse.ui import popup  # noqa: E402

TICK = 0.005  # as inputs/key/linux.py


def xdo(*args: str) -> None:
    subprocess.run(("xdotool", *args), check=False)


class XSink:
    """uinput's role on the stage display: replay Meta, synthesize chords."""

    def emit(self, code: int, down: bool) -> None:
        xdo("keydown" if down else "keyup", "Super_L")

    def chord(self, mods: list[str], key: str) -> None:
        xdo("key", "+".join((*mods, key)))


def edges(fd: int):
    """Edges stamped on arrival; None on idle so gaps resolve (as the evdev stream)."""
    while True:
        ready, _, _ = select.select([fd], [], [], TICK)
        if not ready:
            yield None
            continue
        now = time.time()
        yield from (Edge(c == "1", now) for c in os.read(fd, 64).decode() if c in "01")


def open_script(settings, **_) -> inputs.Input:
    fd = os.open(os.environ["MMD_META"], os.O_RDWR)  # RDWR: never EOF between writers
    return inputs.Input(edges(fd), XSink(), 0, time.time, settings.timing,
                        f"metamorse: scripted meta, unit={settings.timing.unit * 1000:.0f}ms")


inputs.register("script", open_script)
popup._osd_command = lambda: [sys.executable, str(HERE / "osd_probe.py")]
sys.exit(cli.main(["run"]))
