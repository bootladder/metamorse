"""Contact sheet of a render: one labelled frame per beat, at its midpoint."""
import subprocess
from pathlib import Path

from .timeline import Segment

TILE, COLS = (480, 270), 4


def points(segs: tuple[Segment, ...]) -> list[tuple[str, float]]:
    return [(b.id, sg.t + (sg.span.starts[i] + sg.span.ends[i]) / 2)
            for sg in segs for i, b in enumerate(sg.scene.beats)]


def frame(video: Path, label: str, t: float, out: Path) -> None:
    vf = (f"scale={TILE[0]}:{TILE[1]},drawtext=text='{label} {t:.1f}s':x=6:y=6:fontsize=18:"
          f"fontcolor=yellow:box=1:boxcolor=black@0.7")
    subprocess.run(("ffmpeg", "-v", "error", "-y", "-ss", f"{t:.3f}", "-i", str(video), "-frames:v", "1",
                    "-vf", vf, str(out)), check=True)


def sheet(video: Path, segs: tuple[Segment, ...], out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    pts = points(segs)
    tiles = [out_dir / f"{i:02d}-{label}.jpg" for i, (label, _) in enumerate(pts)]
    for tile, (label, t) in zip(tiles, pts):
        frame(video, label, t, tile)
    layout = "|".join(f"{(i % COLS) * TILE[0]}_{(i // COLS) * TILE[1]}" for i in range(len(tiles)))
    inputs = [a for t in tiles for a in ("-i", str(t))]
    out = out_dir / "sheet.jpg"
    subprocess.run(("ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex",
                    f"xstack=inputs={len(tiles)}:layout={layout}:fill=black", str(out)), check=True)
    return out
