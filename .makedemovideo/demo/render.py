"""Compose cards, capture, author clips, narration, keycasts and marks: python3 -m demo.render BOARD [NN]
Writes out/<board>.mp4 and review/<board>/NN/sheet.jpg. Refuses a take shot from other inputs."""
import json
import subprocess
from dataclasses import dataclass
from itertools import chain
from pathlib import Path

from . import ass, clips, keycaps, marks
from . import timeline as tl
from .board import from_argv
from .host import FPS, SIZE
from .model import Board
from .paths import BoardPaths
from .provenance import check
from .review import sheet

FADE = 0.35
BG = "0x1b1d23"
FIT = (f"scale={SIZE[0]}:{SIZE[1]}:force_original_aspect_ratio=decrease,"
       f"pad={SIZE[0]}:{SIZE[1]}:(ow-iw)/2:(oh-ih)/2:color={BG}")


@dataclass(frozen=True)
class Inputs:
    """ffmpeg inputs in order: the take's capture, narration clips, then provided author clips."""
    capture: Path
    narration: list[tuple[str, float]]  # (clip, output time)
    footage: dict[str, Path]  # scene id → author clip

    def args(self, p: BoardPaths) -> list[str]:
        files = [self.capture, *(p.wav(c) for c, _ in self.narration), *self.footage.values()]
        return list(chain.from_iterable(("-i", str(f)) for f in files))

    def footage_index(self, scene: str) -> int:
        return 1 + len(self.narration) + list(self.footage).index(scene)


def placeholder(sg: tl.Segment, board: str) -> ass.Event:
    text = ass.card((("Sub", "author clip"), ("Code", sg.scene.id), ("Sub", f"python3 -m demo.clip {board} {sg.scene.id}")))
    return ass.Event(sg.t, sg.t + sg.span.length, "Sub", ass.fad(text, 300, 300))


def events(segs: tuple[tl.Segment, ...], take: dict, placed: list[tl.Placed], ins: Inputs,
           board: str) -> list[ass.Event]:
    cards = [ass.Event(sg.t, sg.t + sg.span.length, sg.scene.card[0][0], ass.fad(ass.card(sg.scene.card), 400, 400))
             for sg in segs if sg.scene.card]
    missing = [placeholder(sg, board) for sg in segs if sg.scene.clip and sg.scene.id not in ins.footage]
    keys = [e for c in tl.casts(take, segs) for e in keycaps.events(c)]
    attention = [e for pl in placed for e in marks.events(pl)]
    return cards + missing + keys + attention


def edge(segs: tuple[tl.Segment, ...], k: int, j: int) -> bool:
    """The boundary between segment k and neighbour j fades through black."""
    return not 0 <= j < len(segs) or any(segs[i].scene.card or segs[i].scene.clip for i in (k, j))


def fades(segs: tuple[tl.Segment, ...], k: int) -> str:
    n = segs[k].span.length
    ins = [f"fade=t=in:d={FADE}"] if edge(segs, k, k - 1) else []
    outs = [f"fade=t=out:st={n - FADE:.3f}:d={FADE}"] if edge(segs, k, k + 1) else []
    return ",".join(ins + outs)


def source(seg: tl.Segment, k: int, ins: Inputs) -> str:
    n = seg.span.length
    if seg.span.src is not None:
        return f"[c{k}]trim=start={seg.span.src:.3f}:duration={n:.3f},setpts=PTS-STARTPTS"
    if seg.scene.clip and seg.scene.id in ins.footage:
        return (f"[{ins.footage_index(seg.scene.id)}:v]{FIT},setpts=PTS-STARTPTS,"
                f"tpad=stop_mode=clone:stop_duration={n:.3f},trim=duration={n:.3f}")
    return f"color=c={BG}:s={SIZE[0]}x{SIZE[1]}:r={FPS}:d={n:.3f}"


def video_graph(segs: tuple[tl.Segment, ...], ass_path: Path, ins: Inputs) -> list[str]:
    caps = [k for k, sg in enumerate(segs) if sg.span.src is not None]
    split = f"[0:v]split={len(caps)}" + "".join(f"[c{k}]" for k in caps)
    chains = [",".join(filter(None, (source(sg, k, ins), f"fps={FPS},format=yuv420p", fades(segs, k)))) + f"[s{k}]"
              for k, sg in enumerate(segs)]
    concat = "".join(f"[s{k}]" for k in range(len(segs))) + f"concat=n={len(segs)}:v=1:a=0,ass=filename={ass_path}[v]"
    return [split, *chains, concat]


def audio_graph(placed: list[tuple[str, float]]) -> list[str]:
    delays = [f"[{i + 1}:a]aresample=48000,aformat=channel_layouts=mono,adelay={round(t * 1000)}:all=1[a{i}]"
              for i, (_, t) in enumerate(placed)]
    mix = ("".join(f"[a{i}]" for i in range(len(placed)))
           + f"amix=inputs={len(placed)}:normalize=0,loudnorm=I=-16:TP=-1.5,aresample=48000,"
             "aformat=channel_layouts=stereo,apad[a]")
    return [*delays, mix]


def command(p: BoardPaths, segs: tuple[tl.Segment, ...], ass_path: Path, ins: Inputs) -> list[str]:
    graph = ";".join(video_graph(segs, ass_path, ins) + audio_graph(ins.narration))
    return [
        "ffmpeg", "-y", "-loglevel", "error", *ins.args(p),
        "-filter_complex", graph, "-map", "[v]", "-map", "[a]", "-t", f"{tl.total(segs):.3f}",
        "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(FPS),
        "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(p.out),
    ]


def report(p: BoardPaths, segs: tuple[tl.Segment, ...], take: dict, dropped: list, contact: Path,
           ins: Inputs) -> str:
    rows = (f"{sg.scene.id:10} {sg.t:6.2f} +{sg.span.length:5.2f}" for sg in segs)
    stamp = take["stamp"]
    open_clips = [sg.scene.id for sg in segs if sg.scene.clip and sg.scene.id not in ins.footage]
    lines = (
        *rows,
        f"total {tl.total(segs):.2f}s → {p.out}",
        f"app {stamp['app_commit'][:9]}{' dirty' if stamp['app_dirty'] else ''} · source {stamp['app_sha256']}",
        f"dropped marks (anchor never painted): {dropped}" if dropped else "all marks placed",
        f"author clips still open (placeholder): {open_clips}" if open_clips else "all author clips provided",
        f"contact sheet: {contact}",
    )
    return "\n".join(lines)


def footage(board: Board, p: BoardPaths) -> dict[str, Path]:
    return {s.id: p.clip(s.id) for s in board.scenes if s.clip and p.clip(s.id).exists()}


def video_length(f: Path) -> float:
    out = subprocess.run(("ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(f)),
                         capture_output=True, text=True, check=True).stdout
    return float(out)


def main() -> None:
    board, p, args = from_argv()
    take_dir = p.takes / args[0] if args else max(p.takes.glob("[0-9]*"))
    take = json.loads((take_dir / "take.json").read_text())
    durations = clips.durations(p)
    check(take, board, durations)
    shots = footage(board, p)
    segs = tl.segments(board, take, durations, {s: video_length(f) for s, f in shots.items()})
    ins = Inputs(take_dir / "capture.mkv", tl.narration(segs), shots)
    placed, dropped = tl.marks(segs, take)
    ass_path = take_dir / "overlay.ass"
    ass_path.write_text(ass.document(SIZE, events(segs, take, placed, ins, board.name)))
    p.out.parent.mkdir(exist_ok=True)
    subprocess.run(command(p, segs, ass_path, ins), check=True)
    contact = sheet(p.out, segs, p.review / take_dir.name)
    print(report(p, segs, take, [(b, m.anchor) for b, m in dropped], contact, ins))


if __name__ == "__main__":
    main()
