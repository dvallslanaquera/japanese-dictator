# Japanese Dictation Trainer

Practice Japanese listening via dictation with Whisper transcription and spaced repetition.

## Prerequisites

- Python 3.11+
- [ffmpeg](https://ffmpeg.org/) on PATH
- [yt-dlp](https://github.com/yt-dlp/yt-dlp) on PATH (for YouTube ingestion)

## Setup

```sh
python -m venv .venv
.venv\Scripts\activate          # Windows
pip install -r requirements.txt

# copy and edit config
copy config.example.yaml config.yaml
```

Edit `config.yaml` to choose `local` or `azure` transcription backend.

### Local backend (default)

Requires `faster-whisper`. The model is downloaded automatically on first use.
CUDA is auto-detected via `ctranslate2`; falls back to CPU int8 if unavailable.

### Azure backend

Set `transcription.backend: azure` and fill in `endpoint` and `deployment`.
Authentication uses `DefaultAzureCredential` — run `az login` or set the standard
Azure environment variables. No keys in `config.yaml`.

Install the extra dependencies:

```sh
pip install openai azure-identity
```

## Run

```sh
uvicorn app.main:app --reload
```

Open http://localhost:8000 in your browser.

## Tests

```sh
pytest
```

Tests cover sentence segmentation, character-level diff, and the SRS scheduler.
No GPU, network, or model downloads required.

## Workflow

1. **Ingest** — paste a YouTube URL or local file path. Audio is extracted and
   transcribed in the background; poll the job status until `done`.
2. **Decks** — click a deck to see all sentences.
3. **Practice** — click "Practice" on any deck. Each sentence loops automatically.
   Type what you hear, submit, and see a character-level diff.
4. **Review queue** — missed sentences appear here on an SM-2 spaced-repetition
   schedule. Click any item to jump directly to that sentence.

## Config reference

```yaml
transcription:
  backend: local          # "local" or "azure"
  local:
    model: large-v3       # any faster-whisper model name
    device: auto          # "auto" | "cuda" | "cpu"
    compute_type: auto    # "auto" | "float16" | "int8"
  azure:
    endpoint: https://YOUR_RESOURCE.openai.azure.com/
    deployment: whisper
    api_version: "2024-02-01"

db_path: data/dictator.db
audio_dir: data/audio
```
