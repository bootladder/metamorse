"""Author-performed clip: python3 -m demo.clip BOARD SCENE [SECS]
Prints the scene's script, counts down, records the live screen for SECS → clips/<board>/<scene>.mp4.
Narration is recorded separately (demo.record); the render scales the clip to the frame and lays the lines over it."""
import re
import subprocess
import time

from .board import from_argv
from .host import FPS
from .record import cue

LIVE = ":0"
DEFAULT_SECS = 15.0
BOLD, OFF = "\033[1;33m", "\033[0m"


def live_size() -> str:
    out = subprocess.run(("xdpyinfo", "-display", LIVE), capture_output=True, text=True, check=True).stdout
    return re.search(r"dimensions:\s+(\d+x\d+)", out).group(1)


def main() -> None:
    board, p, args = from_argv()
    scene = next((s for s in board.scenes if s.clip and s.id == args[0]), None) if args else None
    if scene is None:
        raise SystemExit(f"clip scenes: {[s.id for s in board.scenes if s.clip]}")
    secs = float(args[1]) if len(args) > 1 else DEFAULT_SECS
    print(f"{BOLD}{scene.id}{OFF}: {secs:.0f}s of your screen ({LIVE}). Perform, in order:")
    for b in scene.beats:
        print(f"  - {b.say or '(silent)'}   {cue(b)}")
    for n in (3, 2, 1):
        print(f"  {n}…", flush=True)
        time.sleep(1)
    print(f"{BOLD}  recording{OFF}", flush=True)
    p.clips.mkdir(parents=True, exist_ok=True)
    subprocess.run(("ffmpeg", "-v", "error", "-y", "-f", "x11grab", "-draw_mouse", "0", "-framerate", str(FPS),
                    "-video_size", live_size(), "-i", LIVE, "-t", f"{secs}", "-c:v", "libx264", "-preset", "veryfast",
                    "-crf", "18", "-pix_fmt", "yuv420p", str(p.clip(scene.id))), check=True)
    print(f"saved {p.clip(scene.id)}")


if __name__ == "__main__":
    main()
