from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Sequence

_SENTENCE_END = re.compile(r"[。！？!?]")


@dataclass
class WordToken:
    word: str
    start: float
    end: float


@dataclass
class Sentence:
    text: str
    start: float
    end: float


def segment_sentences(words: Sequence[WordToken]) -> list[Sentence]:
    """
    Rebuild sentences from a flat word stream.
    Splits on 。！？!? boundaries; a word containing a boundary ends the current
    sentence at that word's end time. The next sentence starts at the following
    word's start time.
    """
    sentences: list[Sentence] = []
    buf: list[WordToken] = []

    for token in words:
        buf.append(token)
        if _SENTENCE_END.search(token.word):
            sentences.append(_flush(buf))
            buf = []

    if buf:
        sentences.append(_flush(buf))

    return sentences


def _flush(buf: list[WordToken]) -> Sentence:
    text = "".join(t.word for t in buf).strip()
    return Sentence(text=text, start=buf[0].start, end=buf[-1].end)
