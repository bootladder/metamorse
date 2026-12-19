"""Pure: board + take log + narration durations → output timeline (seconds)."""
from dataclasses import dataclass, replace
from itertools import accumulate, pairwise

from .model import Banner, Board, Cast, Keycast, Keyed, Mark, Rect, Scene, beat_len

CARD_LEAD, CARD_TAIL = 0.6, 1.0


@dataclass(frozen=True)
class Span:
    length: float
    starts: tuple[float, ...]  # beat starts, segment-relative
    ends: tuple[float, ...]
    src: float | None = None  # offset into the take's capture; None: card or clip


@dataclass(frozen=True)
class Segment:
    scene: Scene
    t: float  # output start
    span: Span


@dataclass(frozen=True)
class Placed:
    mark: Mark
    t0: float
    t1: float
    rect: Rect | None = None


def sequenced_span(scene: Scene, durations: dict[str, float], gap: float, floor: float = 0.0) -> Span:
    """Beats back to back from narration lengths (cards, author clips); at least `floor` long."""
    lens = [beat_len(b, durations.get(b.id, 0.0), gap) for b in scene.beats]
    starts = tuple(accumulate(lens[:-1], initial=CARD_LEAD))
    ends = tuple(s + n for s, n in zip(starts, lens))
    return Span(max(ends[-1] + CARD_TAIL, floor), starts, ends)


def captured_span(scene: Scene, take: dict) -> Span:
    spans = [take["beats"][b.id] for b in scene.beats]
    first = spans[0][0]
    return Span(
        spans[-1][1] - first,
        tuple(t0 - first for t0, _ in spans),
        tuple(t1 - first for _, t1 in spans),
        first - take["video_start"],
    )


def span(scene: Scene, board: Board, take: dict, durations: dict[str, float], clip_lens: dict[str, float]) -> Span:
    if scene.card or scene.clip:
        return sequenced_span(scene, durations, board.gap, clip_lens.get(scene.id, 0.0))
    return captured_span(scene, take)


def segments(board: Board, take: dict, durations: dict[str, float],
             clip_lens: dict[str, float]) -> tuple[Segment, ...]:
    spans = [span(s, board, take, durations, clip_lens) for s in board.scenes]
    starts = accumulate((sp.length for sp in spans[:-1]), initial=0.0)
    return tuple(Segment(s, t, sp) for s, t, sp in zip(board.scenes, starts, spans))


def total(segs: tuple[Segment, ...]) -> float:
    return segs[-1].t + segs[-1].span.length


def narration(segs: tuple[Segment, ...]) -> list[tuple[str, float]]:
    """(clip, output time) for each narrated beat."""
    return [(b.id, sg.t + sg.span.starts[i]) for sg in segs for i, b in enumerate(sg.scene.beats) if b.say]


def place(mark: Mark, start: float, end: float, hit: dict | None, wall_t0: float | None) -> Placed | None:
    """A pulse shows from when its anchor was painted (not before its delay) until it left, within its beat."""
    if isinstance(mark, Banner):
        return Placed(mark, start, end)
    if hit is None:
        return None
    t0 = start + max(mark.delay, hit["t"] - wall_t0)
    t1 = min(end, start + hit["t_end"] - wall_t0)
    return Placed(mark, t0, t1, Rect(*hit["rect"])) if t0 < t1 else None


def _hit(take: dict, sg: Segment, beat, k: int) -> tuple[dict | None, float | None]:
    """A captured mark's resolution and its beat's wall start; cards have none."""
    if sg.span.src is None:
        return None, None
    return take["marks"].get(beat.id, [None] * len(beat.marks))[k], take["beats"][beat.id][0]


def marks(segs: tuple[Segment, ...], take: dict) -> tuple[list[Placed], list[tuple[str, Mark]]]:
    """(placed marks, dropped (beat, mark)) — a pulse is dropped when its anchor never resolved."""
    placed = [(b.id, m, place(m, sg.t + sg.span.starts[i], sg.t + sg.span.ends[i], *_hit(take, sg, b, k)))
              for sg in segs for i, b in enumerate(sg.scene.beats) for k, m in enumerate(b.marks)]
    return [pl for *_, pl in placed if pl], [(bid, m) for bid, m, pl in placed if pl is None]


def output_time(src_t: float, segs: tuple[Segment, ...]) -> float | None:
    seg = next((sg for sg in segs
                if sg.span.src is not None and sg.span.src <= src_t < sg.span.src + sg.span.length), None)
    return None if seg is None else seg.t + src_t - seg.span.src


KINDS = {
    "Cast": lambda c: Cast(tuple(c["keys"]), c["t0"], c["t1"], c["pop"]),
    "Keyed": lambda c: Keyed(tuple(c["codes"]), c["letters"], c["t0"], c["t1"],
                             tuple(map(tuple, c["marks"])), tuple(c["resolved"])),
}


def keycast(record: dict) -> Keycast:
    return KINDS[record["kind"]](record)


def casts(take: dict, segs: tuple[Segment, ...]) -> list[Keycast]:
    """Keycasts in output time; each ends no later than the next begins."""
    v = take["video_start"]
    mapped = sorted(
        (replace(c, t0=t, t1=t + c.t1 - c.t0)
         for c in map(keycast, take["casts"]) if (t := output_time(c.t0 - v, segs)) is not None),
        key=lambda c: c.t0,
    )
    return [replace(c, t1=min(c.t1, nxt.t0)) for c, nxt in pairwise(mapped)] + mapped[-1:]
