from __future__ import annotations

import os
import subprocess
import uuid
from pathlib import Path


def is_url(source: str) -> bool:
    return source.startswith("http://") or source.startswith("https://")


def extract_audio(source: str, audio_dir: str) -> Path:
    """
    Extract audio from a URL (via yt-dlp) or local file (via ffmpeg).
    Returns path to the output .wav file (16 kHz mono, suitable for Whisper).
    """
    out_dir = Path(audio_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = str(uuid.uuid4())
    wav_path = out_dir / f"{stem}.wav"

    if is_url(source):
        # download to intermediate file, then convert
        raw_path = out_dir / f"{stem}_raw"
        _run([
            "yt-dlp",
            "--no-playlist",
            "-x",
            "-o", str(raw_path) + ".%(ext)s",
            source,
        ])
        # find what yt-dlp downloaded
        candidates = list(out_dir.glob(f"{stem}_raw.*"))
        if not candidates:
            raise RuntimeError(f"yt-dlp produced no output for {source}")
        raw_file = candidates[0]
        _convert_to_wav(str(raw_file), str(wav_path))
        raw_file.unlink(missing_ok=True)
    else:
        if not Path(source).exists():
            raise FileNotFoundError(f"Source file not found: {source}")
        _convert_to_wav(source, str(wav_path))

    return wav_path


def _convert_to_wav(src: str, dst: str) -> None:
    _run([
        "ffmpeg", "-y",
        "-i", src,
        "-ar", "16000",
        "-ac", "1",
        "-c:a", "pcm_s16le",
        dst,
    ])


def _run(cmd: list[str]) -> None:
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(
            f"Command failed: {' '.join(cmd)}\n"
            f"stderr: {result.stderr}"
        )
