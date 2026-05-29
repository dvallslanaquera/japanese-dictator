from __future__ import annotations

import difflib
from dataclasses import dataclass
from typing import Literal


OpTag = Literal["equal", "insert", "delete", "replace"]


@dataclass
class DiffSpan:
    tag: OpTag
    ref: str   # characters from reference
    hyp: str   # characters from hypothesis


def character_diff(reference: str, hypothesis: str) -> list[DiffSpan]:
    """
    Compute a character-level diff between reference and hypothesis strings.
    Returns a list of DiffSpan objects suitable for rendering.
    """
    matcher = difflib.SequenceMatcher(None, reference, hypothesis, autojunk=False)
    spans: list[DiffSpan] = []

    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        spans.append(DiffSpan(
            tag=tag,  # type: ignore[arg-type]
            ref=reference[i1:i2],
            hyp=hypothesis[j1:j2],
        ))

    return spans


def is_exact_match(reference: str, hypothesis: str) -> bool:
    return reference == hypothesis
