from __future__ import annotations

from pathlib import Path

from app.segment import Sentence, WordToken
from app.transcribe.base import TranscribeBackend


def _pick_device_and_compute(
    device: str, compute_type: str
) -> tuple[str, str]:
    if device == "auto":
        try:
            import ctranslate2
            device = (
                "cuda"
                if ctranslate2.get_cuda_device_count() > 0
                else "cpu"
            )
        except ImportError:
            device = "cpu"

    if compute_type == "auto":
        compute_type = "float16" if device == "cuda" else "int8"

    return device, compute_type


class LocalWhisperBackend(TranscribeBackend):
    def __init__(
        self, model: str, device: str, compute_type: str
    ) -> None:
        resolved_device, resolved_compute = _pick_device_and_compute(
            device, compute_type
        )
        from faster_whisper import WhisperModel
        self._model = WhisperModel(
            model,
            device=resolved_device,
            compute_type=resolved_compute,
        )

    def transcribe(self, audio_path: Path) -> list[Sentence]:
        segments, _ = self._model.transcribe(
            str(audio_path),
            language="ja",
            word_timestamps=True,
            vad_filter=True,  # suppress silence hallucinations
        )
        words: list[WordToken] = []
        for seg in segments:
            if seg.words:
                for w in seg.words:
                    words.append(
                        WordToken(word=w.word, start=w.start, end=w.end)
                    )
            else:
                words.append(
                    WordToken(
                        word=seg.text, start=seg.start, end=seg.end
                    )
                )

        return self._words_to_sentences(words)
