from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

from app.segment import Sentence, WordToken, segment_sentences


class TranscribeBackend(ABC):
    @abstractmethod
    def transcribe(self, audio_path: Path) -> list[Sentence]:
        """Transcribe audio and return sentence segments with timestamps."""
        ...

    def _words_to_sentences(self, words: list[WordToken]) -> list[Sentence]:
        return segment_sentences(words)
