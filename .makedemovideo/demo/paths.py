from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROJ = ROOT.parent
STAGE = ROOT / "stage"
BOARDS = ROOT / "storyboards"
APP = PROJ / "metamorse"  # the package under demo


@dataclass(frozen=True)
class BoardPaths:
    name: str

    @property
    def audio(self) -> Path:
        return ROOT / "audio" / self.name

    @property
    def raw(self) -> Path:
        return self.audio / "raw"

    @property
    def durations(self) -> Path:
        return self.audio / "durations.json"

    @property
    def takes(self) -> Path:
        return ROOT / "takes" / self.name

    @property
    def out(self) -> Path:
        return ROOT / "out" / f"{self.name}.mp4"

    @property
    def review(self) -> Path:
        return ROOT / "review" / self.name

    @property
    def clips(self) -> Path:
        return ROOT / "clips" / self.name

    def clip(self, scene: str) -> Path:
        return self.clips / f"{scene}.mp4"

    def wav(self, clip: str) -> Path:
        return self.audio / f"{clip}.wav"

    def meta(self, clip: str) -> Path:
        return self.audio / f"{clip}.json"

    def raw_wav(self, clip: str) -> Path:
        return self.raw / f"{clip}.wav"
