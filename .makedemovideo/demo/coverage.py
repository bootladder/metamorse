"""Which features each board demonstrates: python3 -m demo.coverage"""
from .board import available, load
from .model import Board

from storyboards.features import FEATURES


def covered(board: Board) -> set[str]:
    return {f for s in board.scenes for f in s.features}


def main() -> None:
    boards = [load(n) for n in available()]
    unknown = {f for b in boards for f in covered(b)} - FEATURES.keys()
    if unknown:
        raise SystemExit(f"unknown feature ids: {sorted(unknown)}")
    names = [b.name for b in boards]
    print(f"{'feature':20}" + "".join(f"{n:>13}" for n in names))
    for f, desc in FEATURES.items():
        print(f"{f:20}" + "".join(f"{'✓' if f in covered(b) else '·':>13}" for b in boards) + f"   {desc}")
    gaps = [f for f in FEATURES if not any(f in covered(b) for b in boards)]
    print(f"\nuncovered by any board ({len(gaps)}/{len(FEATURES)}): {', '.join(gaps)}")


if __name__ == "__main__":
    main()
