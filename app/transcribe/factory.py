from __future__ import annotations

from app.config import AppConfig
from app.transcribe.base import TranscribeBackend


def make_backend(cfg: AppConfig) -> TranscribeBackend:
    backend = cfg.transcription.backend
    if backend == "local":
        from app.transcribe.local_whisper import LocalWhisperBackend
        lc = cfg.transcription.local
        return LocalWhisperBackend(
            model=lc.model,
            device=lc.device,
            compute_type=lc.compute_type,
        )
    elif backend == "azure":
        from app.transcribe.azure_whisper import AzureWhisperBackend
        ac = cfg.transcription.azure
        return AzureWhisperBackend(
            endpoint=ac.endpoint,
            deployment=ac.deployment,
            api_version=ac.api_version,
        )
    else:
        raise ValueError(f"Unknown transcription backend: {backend!r}")
