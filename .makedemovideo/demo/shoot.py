"""Shoot one unattended take of BOARD's captured scenes into takes/<board>/NN: python3 -m demo.shoot BOARD"""
import json
import os
import time
from concurrent.futures import Future, ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import asdict, astuple, dataclass
from functools import partial
from pathlib import Path
from typing import Callable

from . import anchors, clips
from .board import from_argv
from .capture import recording, start_time
from .host import stage, xdo
from .model import Beat, Board, Keycast, Pulse, beat_len, captured, narrated
from .paths import BoardPaths
from .perform import Ctx, run
from .provenance import stamp

LEAD, TAIL = 1.0, 0.8  # capture margins
MARK_TIMEOUT = 3.0


@dataclass(frozen=True)
class Session:
    board: Board
    durations: dict[str, float]
    settle: Callable[[str, float], tuple | None]  # before acting: painted and stable
    spot: Callable[[str, float], tuple | None]  # for marks: first painted frame
    gone: Callable[[str, float], float]  # for marks: when the anchor leaves
    meta: Callable[[bool], None]
    pool: ThreadPoolExecutor


def next_take(p: BoardPaths) -> Path:
    n = 1 + max((int(d.name) for d in p.takes.glob("[0-9]*")), default=0)
    return p.takes / f"{n:02d}"


def resolve(mark, t0: float, horizon: float, s: Session) -> dict | None:
    """A pulse's anchor rect, the wall time it was painted and the time it left (or the beat's planned end)."""
    if not isinstance(mark, Pulse):
        return None
    time.sleep(max(0.0, t0 + mark.delay - time.time()))
    hit = s.spot(mark.anchor, MARK_TIMEOUT)
    return None if hit is None else {"rect": astuple(hit[0]), "t": hit[1], "t_end": s.gone(mark.anchor, horizon)}


def run_beat(beat: Beat, s: Session) -> tuple[tuple[float, float], list[Keycast], list[Future]]:
    t0 = time.time()
    narr = s.durations.get(beat.id, 0.0)
    planned = t0 + beat_len(beat, narr, s.board.gap)
    marks = [s.pool.submit(resolve, m, t0, planned + MARK_TIMEOUT, s) for m in beat.marks]
    casts = run(beat.actions, Ctx(xdo, t0 + narr, s.settle, s.meta))
    time.sleep(max(0.0, planned - time.time()))
    return (t0, time.time()), casts, marks


def cast_record(c: Keycast) -> dict:
    return {"kind": type(c).__name__, **asdict(c)}


def shoot(s: Session) -> dict:
    beats = [b for sc in captured(s.board) for b in sc.beats]
    shots = [run_beat(b, s) for b in beats]
    return {
        "beats": {b.id: span for b, (span, _, _) in zip(beats, shots)},
        "casts": [cast_record(c) for _, casts, _ in shots for c in casts],
        "marks": {b.id: [f.result() for f in fs] for b, (_, _, fs) in zip(beats, shots)},
    }


@contextmanager
def meta_key(fifo: Path):
    """Edges for the scripted Meta input (stage/metamorse_stage.py): b"1" down, b"0" up."""
    fd = os.open(fifo, os.O_WRONLY)
    try:
        yield lambda down: os.write(fd, b"1" if down else b"0")
    finally:
        os.close(fd)


def main() -> None:
    board, p, _ = from_argv()
    durations = clips.durations(p)
    missing = [c for c, _ in narrated(board) if c not in durations]
    if missing:
        raise SystemExit(f"no narration for {missing}: python3 -m demo.narrate {board.name}")
    take = next_take(p)
    take.mkdir(parents=True)
    video = take / "capture.mkv"
    st = anchors.Stage(take)
    stage("up", take)
    try:
        settle = partial(anchors.settle, stage=st)
        spot, gone = partial(anchors.settle, stage=st, samples=1), partial(anchors.gone, stage=st)
        with meta_key(take / "meta.fifo") as meta, ThreadPoolExecutor(8) as pool:
            run(board.prelude, Ctx(xdo, time.time(), settle, meta))
            with recording(video):
                time.sleep(LEAD)
                log = shoot(Session(board, durations, settle, spot, gone, meta, pool))
                time.sleep(TAIL)
    finally:
        stage("down", take)
    record = {"stamp": stamp(board, durations), "video_start": start_time(video), **log}
    (take / "take.json").write_text(json.dumps(record, indent=1))
    unresolved = [(b.id, m.anchor) for sc in captured(board) for b in sc.beats
                  for m, hit in zip(b.marks, log["marks"][b.id]) if isinstance(m, Pulse) and hit is None]
    print(take, f"unresolved marks: {unresolved}" if unresolved else "")


if __name__ == "__main__":
    main()
