"""Boards: storyboards/<name>.py defines BOARD. Every CLI takes the board name first."""
import importlib
import sys
from collections import Counter

from .model import Board
from .paths import BOARDS, BoardPaths


def available() -> list[str]:
    return sorted(p.stem for p in BOARDS.glob("*.py") if not p.stem.startswith("_") and p.stem != "features")


def load(name: str) -> Board:
    board = importlib.import_module(f"storyboards.{name}").BOARD
    dup = [i for i, n in Counter(b.id for s in board.scenes for b in s.beats).items() if n > 1]
    if board.name != name or dup:
        raise SystemExit(f"{name}: BOARD.name must be {name!r}; duplicate beat ids {dup}")
    return board


def from_argv() -> tuple[Board, BoardPaths, list[str]]:
    if len(sys.argv) < 2 or sys.argv[1] not in available():
        raise SystemExit(f"usage: python3 -m demo.<cmd> BOARD [...]   boards: {', '.join(available())}")
    board = load(sys.argv[1])
    return board, BoardPaths(board.name), sys.argv[2:]
