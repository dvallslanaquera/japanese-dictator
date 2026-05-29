from __future__ import annotations

import json
from pathlib import Path

from app.segment import Sentence, WordToken
from app.transcribe.base import TranscribeBackend


class AzureWhisperBackend(TranscribeBackend):
    def __init__(self, endpoint: str, deployment: str, api_version: str) -> None:
        from azure.identity import DefaultAzureCredential
        from openai import AzureOpenAI

        credential = DefaultAzureCredential()
        token = credential.get_token("https://cognitiveservices.azure.com/.default")

        self._client = AzureOpenAI(
            azure_endpoint=endpoint,
            azure_ad_token=token.token,
            api_version=api_version,
        )
        self._deployment = deployment

    def transcribe(self, audio_path: Path) -> list[Sentence]:
        with open(audio_path, "rb") as f:
            response = self._client.audio.transcriptions.create(
                model=self._deployment,
                file=f,
                response_format="verbose_json",
                timestamp_granularities=["word"],
                language="ja",
            )

        words: list[WordToken] = []
        for w in (response.words or []):
            words.append(WordToken(word=w.word, start=w.start, end=w.end))

        if not words and response.segments:
            for seg in response.segments:
                words.append(WordToken(word=seg.text, start=seg.start, end=seg.end))

        return self._words_to_sentences(words)
