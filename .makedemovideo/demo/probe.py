"""Review grid of a render at given times: python3 -m demo.probe BOARD T [T ...] → review/<board>/probe.jpg"""
import subprocess
import sys
from pathlib import Path

from . import review
from .paths import BoardPaths

TILE, COLS = (640, 360), 3


def grid(video: Path, ts: list[float], out: Path) -> Path:
    out.mkdir(parents=True, exist_ok=True)
    review.TILE = TILE
    tiles = [out / f"p{i:02d}.jpg" for i in range(len(ts))]
    for t, f in zip(ts, tiles):
        review.frame(video, "t", t, f)
    layout = "|".join(f"{(i % COLS) * TILE[0]}_{(i // COLS) * TILE[1]}" for i in range(len(tiles)))
    sheet = out / "probe.jpg"
    subprocess.run(("ffmpeg", "-v", "error", "-y", *(a for f in tiles for a in ("-i", str(f))), "-filter_complex",
                    f"xstack=inputs={len(tiles)}:layout={layout}:fill=black", str(sheet)), check=True)
    return sheet


if __name__ == "__main__":
    p = BoardPaths(sys.argv[1])
    print(grid(p.out, [float(t) for t in sys.argv[2:]], p.review))
