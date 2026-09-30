"""Keymap -> displayable rows. Pure: no toolkit, no I/O."""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import NamedTuple

from ..core.decode import code_for
from ..core.keymap import Action, Branch, Node


class Span(NamedTuple):
    text: str
    hit: bool


def spans(text: str, letter: str) -> tuple[Span, ...]:
    """`text` split around every occurrence of `letter`, case-insensitive."""
    parts = re.split(f"({re.escape(letter)})", text, flags=re.IGNORECASE)
    return tuple(Span(part, i % 2 == 1) for i, part in enumerate(parts) if part)


@dataclass(frozen=True, slots=True)
class Row:
    letter: str
    code: str
    label: str
    is_branch: bool

    @property
    def arrow(self) -> str:
        return "…" if self.is_branch else "→"    # ellipsis / arrow

    @property
    def spans(self) -> tuple[Span, ...]:
        return spans(self.label, self.letter)


def describe(node: Node) -> str:
    if isinstance(node, Branch):
        return node.hint or f"{len(node.children)} bindings"
    return node.hint or f"{node.kind}: {node.arg}"


def rows(branch: Branch) -> list[Row]:
    """One row per child, alphabetical."""
    made = [Row(letter, code_for(letter), describe(child), isinstance(child, Branch))
            for letter, child in branch.children.items()]
    return sorted(made, key=lambda r: r.letter)
