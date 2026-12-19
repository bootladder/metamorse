"""metamorse's own facts, read from PROJ rather than restated: Morse table and staged timing."""
import sys
import tomllib

from .paths import PROJ, STAGE

sys.path.insert(0, str(PROJ))

from metamorse.core.decode import code_for  # noqa: E402
from metamorse.core.symbols import Timing  # noqa: E402

TIMING = Timing(tomllib.loads((STAGE / "metamorse.toml").read_text())["unit"])

__all__ = ["code_for", "TIMING"]
