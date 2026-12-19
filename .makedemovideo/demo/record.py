"""Prompter: record narration → audio/<board>/raw/<id>.wav, cleaned into audio/<board>/<id>.wav.
python3 -m demo.record BOARD               lines without a current voice take (missing, tts, stale)
python3 -m demo.record BOARD ID ...        just these
python3 -m demo.record BOARD --all | --status | --reprocess
"""
import subprocess
from dataclasses import dataclass

from .board import from_argv
from .clips import VOICE, Meta, report, status, write_meta
from .host import MIC, PLAY
from .model import Beat, Board, Until
from .paths import BoardPaths
from .perform import keys_of
from .voice import clean, verdict

BOLD, DIM_, OFF = "\033[1;33m", "\033[2m", "\033[0m"
INTRO = f"""
{BOLD}narration{OFF}
Each line plays over its moment in the video. Keys fire as your line starts, or as it finishes
where noted, so react to them. Ad-lib freely; the video re-times to you. Energy up!
"""


@dataclass(frozen=True)
class Line:
    clip: str
    text: str
    cue: str


def presses(actions: tuple) -> str:
    return ", then ".join(" + ".join(k) for k in map(keys_of, actions) if k)


def cue(beat: Beat) -> str:
    """Which keys fire as the line starts, and which near its end (after an Until)."""
    split = next((i for i, a in enumerate(beat.actions) if isinstance(a, Until)), len(beat.actions))
    phases = (("as you start", beat.actions[:split]), ("as you finish", beat.actions[split:]))
    return "   ".join(f"{when}: {keys}" for when, acts in phases if (keys := presses(acts)))


def lines(board: Board) -> list[Line]:
    return [Line(b.id, b.say, cue(b)) for s in board.scenes for b in s.beats if b.say]


def selected(board: Board, p: BoardPaths, args: list[str]) -> list[Line]:
    ids = {a for a in args if not a.startswith("--")}
    keep = (lambda ln: ln.clip in ids) if ids else \
        (lambda ln: "--all" in args or status(p, ln.clip, ln.text) != VOICE)
    return [ln for ln in lines(board) if keep(ln)]


def record(p: BoardPaths, clip: str) -> None:
    proc = subprocess.Popen(("ffmpeg", "-y", "-loglevel", "error", *MIC, "-ac", "1", "-ar", "48000",
                             str(p.raw_wav(clip))), stdin=subprocess.PIPE)
    input("  \033[1;31m● REC\033[0m  speak, then Enter to stop ")
    proc.communicate(b"q")


def show(line: Line, i: int, n: int) -> None:
    print(f"\n{DIM_}[{i}/{n}] {line.clip}   {line.cue}{OFF}\n\n    {BOLD}{line.text}{OFF}\n")


def take(p: BoardPaths, line: Line) -> None:
    while input("  Enter: record · s: skip ").strip() != "s":
        record(p, line.clip)
        clean(p.raw_wav(line.clip), p.wav(line.clip))
        print(verdict(p.raw_wav(line.clip), p.wav(line.clip)))
        while (answer := input("  Enter: keep · p: play · r: redo ").strip()) == "p":
            subprocess.run((*PLAY, str(p.wav(line.clip))))
        if answer != "r":
            write_meta(p, line.clip, Meta(line.text, VOICE))
            return


def reprocess(p: BoardPaths) -> None:
    """Re-clean every raw take (no recording)."""
    for raw in sorted(p.raw.glob("*.wav")):
        clean(raw, p.wav(raw.stem))
        print(raw.stem, verdict(raw, p.wav(raw.stem)).strip())


def main() -> None:
    board, p, args = from_argv()
    p.raw.mkdir(parents=True, exist_ok=True)
    if "--reprocess" in args:
        reprocess(p)
    if "--status" in args or "--reprocess" in args:
        print(report(board, p))
        return
    todo = selected(board, p, args)
    print(INTRO)
    for i, ln in enumerate(todo, 1):
        show(ln, i, len(todo))
        take(p, ln)
    print("\n" + report(board, p) + "\n\nDone. Tell Claude to reshoot and render.")


if __name__ == "__main__":
    main()
