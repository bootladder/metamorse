"""What a take was shot from. Render refuses a take whose shot inputs changed."""
import hashlib
import subprocess

from .model import Board, Pulse, captured
from .paths import APP, PROJ, STAGE


def shot_inputs(board: Board, durations: dict[str, float]) -> str:
    """Everything that changes the footage or mark resolution; cards and mark styling excluded."""
    scenes = [(s.id, [(b.id, b.actions, b.min_s, durations.get(b.id) if b.say else None,
                       [(m.anchor, m.delay) for m in b.marks if isinstance(m, Pulse)]) for b in s.beats])
              for s in captured(board)]
    return repr((board.prelude, board.gap, scenes))


def shot_hash(board: Board, durations: dict[str, float]) -> str:
    stage = b"".join(f.read_bytes() for f in sorted(STAGE.iterdir()) if f.is_file())
    return hashlib.sha256(shot_inputs(board, durations).encode() + stage).hexdigest()[:16]


def app_hash() -> str:
    """The metamorse package and its shipped defaults, as run (dirty or not)."""
    files = sorted((*APP.rglob("*.py"), *(PROJ / "share").glob("*.toml")))
    return hashlib.sha256(b"".join(f.read_bytes() for f in files)).hexdigest()[:16]


def _git(*args: str) -> str:
    return subprocess.run(("git", "-C", str(PROJ), *args), capture_output=True, text=True).stdout.strip()


def stamp(board: Board, durations: dict[str, float]) -> dict:
    return {
        "board": board.name,
        "shot": shot_hash(board, durations),
        "app_commit": _git("rev-parse", "HEAD"),
        "app_dirty": _git("status", "--porcelain", "--untracked-files=no").splitlines(),
        "app_sha256": app_hash(),
    }


def check(take: dict, board: Board, durations: dict[str, float]) -> None:
    s = take.get("stamp", {})
    if s.get("board") != board.name or s.get("shot") != shot_hash(board, durations):
        raise SystemExit(f"take was shot from board {s.get('board')!r} / inputs {s.get('shot')}; "
                         f"{board.name!r} is now {shot_hash(board, durations)}. Reshoot: python3 -m demo.shoot {board.name}")
