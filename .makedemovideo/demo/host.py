"""Hooks resolved for this host (see ../hooks.md)."""
import os
import subprocess
from pathlib import Path

from .paths import STAGE

DISPLAY = ":99"
SIZE = (1920, 1080)
DPI = 144  # HiDPI stage: tk, alacritty and firefox scale 1.5x, so the OSD reads at 1080p
FPS = 30
SIZE_ARG = "x".join(map(str, SIZE))
XENV = {**os.environ, "DISPLAY": DISPLAY, "SIZE": SIZE_ARG, "DPI": str(DPI)}


def xdo(*args: str) -> None:
    subprocess.run(("xdotool", *args), env=XENV, check=True)


def stage(cmd: str, run: Path) -> None:
    subprocess.run((str(STAGE / "stage.sh"), cmd, str(run)), env=XENV, check=True)


MIC = ("-f", "pulse", "-i", "default")  # ffmpeg input: PulseAudio default source
PLAY = ("ffplay", "-nodisp", "-autoexit", "-loglevel", "error")
