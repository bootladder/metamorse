"""TTS stubs for clips without a voice take: python3 -m demo.narrate BOARD
Synthesizes missing clips and TTS clips whose line changed; never touches voice takes."""
import subprocess

from .board import from_argv
from .clips import TTS, Meta, read_meta, report, write_meta
from .model import narrated
from .paths import BoardPaths

ENGINE = ("espeak-ng", "-v", "mb-us1", "-s", "158")


def needs_tts(p: BoardPaths, clip: str, text: str) -> bool:
    m = read_meta(p, clip)
    return m is None or not p.wav(clip).exists() or (m.source == TTS and m.text != text)


def synth(p: BoardPaths, clip: str, text: str) -> None:
    subprocess.run((*ENGINE, "-w", str(p.wav(clip)), text), check=True)
    write_meta(p, clip, Meta(text, TTS))


def main() -> None:
    board, p, _ = from_argv()
    p.audio.mkdir(parents=True, exist_ok=True)
    for clip, text in narrated(board):
        if needs_tts(p, clip, text):
            synth(p, clip, text)
    print(report(board, p))


if __name__ == "__main__":
    main()
