"""Action execution. The only module that runs foreign code."""
from __future__ import annotations

import os
import shlex
import subprocess
import sys
from dataclasses import dataclass
from typing import Callable

from .keymap import Action

DETACHED_PROCESS = 0x00000008
CREATE_NEW_PROCESS_GROUP = 0x00000200


@dataclass(frozen=True, slots=True)
class Dispatcher:
    """Runs resolved actions. `spawn` and `synth` are injected so tests and
    `tap` mode can observe without side effects."""
    spawn: Callable[[str], None]
    synth: Callable[[str], None]

    def __call__(self, action: Action) -> None:
        if action.kind == "sh":
            self.spawn(action.arg)
        elif action.kind == "key":
            self.synth(action.arg)


def _detach() -> dict:
    """How to outlive the daemon, in this platform's terms.

    POSIX detaches by leaving the session; Windows has no sessions and takes
    creation flags instead. `start_new_session` is accepted and silently
    ignored there -- the spawned program would stay tied to our console and
    die with it -- so the flags are not cosmetic.
    """
    if sys.platform == "win32":
        return {"creationflags": DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP}
    return {"start_new_session": True}


def spawn_argv(command: str, prefix: str = "") -> list[str] | str:
    """What to run for `command`. Bare, it is the command line itself.

    With METAMORSE_SPAWN set, it is that prefix around `sh -c command`. In a
    container the daemon's own filesystem has no alacritty and no display of
    its own, so the prefix hands the command to the desktop instead:
    "systemd-run --user --collect --quiet --" asks the session's systemd to
    start it, with the session's environment, as if launched from the panel.
    """
    words = shlex.split(prefix)
    return [*words, "sh", "-c", command] if words else command


def shell(command: str) -> None:
    """Detached so a slow command never stalls the event loop.

    Bare, the program's own chatter is discarded. Through METAMORSE_SPAWN the
    program's output goes wherever the prefix sends it (systemd-run: the
    journal), so what reaches stderr here is the prefix's own complaint --
    the one thing that says why nothing opened. Keep it.
    """
    argv = spawn_argv(command, os.environ.get("METAMORSE_SPAWN", ""))
    bare = isinstance(argv, str)
    try:
        subprocess.Popen(argv, shell=bare,
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL if bare else None,
                         **_detach())
    except OSError as err:
        print(f"could not run {argv[0]!r}: {err}", file=sys.stderr, flush=True)


def parse_chord(chord: str) -> tuple[list[str], str]:
    """'ctrl+shift+t' -> (['ctrl','shift'], 't')."""
    *mods, key = [part.strip().lower() for part in chord.split("+") if part.strip()]
    if not key:
        raise ValueError(f"empty chord: {chord!r}")
    return mods, key
