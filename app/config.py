from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

import yaml


@dataclass
class LocalWhisperConfig:
    model: str = "large-v3"
    device: Literal["auto", "cuda", "cpu"] = "auto"
    compute_type: Literal["auto", "float16", "int8"] = "auto"


@dataclass
class AzureWhisperConfig:
    endpoint: str = ""
    deployment: str = "whisper"
    api_version: str = "2024-02-01"


@dataclass
class TranscriptionConfig:
    backend: Literal["local", "azure"] = "local"
    local: LocalWhisperConfig = field(default_factory=LocalWhisperConfig)
    azure: AzureWhisperConfig = field(default_factory=AzureWhisperConfig)


@dataclass
class AppConfig:
    transcription: TranscriptionConfig = field(default_factory=TranscriptionConfig)
    db_path: str = "data/dictator.db"
    audio_dir: str = "data/audio"


def _merge(base: dict, override: dict) -> dict:
    out = dict(base)
    for k, v in override.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _merge(out[k], v)
        else:
            out[k] = v
    return out


def load_config(path: str = "config.yaml") -> AppConfig:
    raw: dict = {}
    if Path(path).exists():
        with open(path, encoding="utf-8") as f:
            raw = yaml.safe_load(f) or {}

    t_raw = raw.get("transcription", {})
    local_raw = t_raw.get("local", {})
    azure_raw = t_raw.get("azure", {})

    local_cfg = LocalWhisperConfig(**{k: v for k, v in local_raw.items() if k in LocalWhisperConfig.__dataclass_fields__})
    azure_cfg = AzureWhisperConfig(**{k: v for k, v in azure_raw.items() if k in AzureWhisperConfig.__dataclass_fields__})
    t_cfg = TranscriptionConfig(
        backend=t_raw.get("backend", "local"),
        local=local_cfg,
        azure=azure_cfg,
    )

    return AppConfig(
        transcription=t_cfg,
        db_path=raw.get("db_path", "data/dictator.db"),
        audio_dir=raw.get("audio_dir", "data/audio"),
    )
