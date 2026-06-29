# Japanese Dictation Trainer

![Python](https://img.shields.io/badge/Python-3.11+-blue?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.111+-009688?logo=fastapi&logoColor=white)
![uvicorn](https://img.shields.io/badge/uvicorn-standard-2997CC?logo=uvicorn&logoColor=white)
![faster-whisper](https://img.shields.io/badge/faster--whisper-Whisper-7C3AED?logo=openai&logoColor=white)
![SQLite](https://img.shields.io/badge/DB-SQLite-003B57?logo=sqlite&logoColor=white)
![yt-dlp](https://img.shields.io/badge/ingest-yt--dlp-Ff0000)
![pytest](https://img.shields.io/badge/tests-pytest-0A9EDC?logo=pytest&logoColor=white)
![License](https://img.shields.io/badge/license-MIT-green)

Practice Japanese listening via dictation with Whisper transcription and spaced repetition.

The app ingests audio (a YouTube URL or local file), transcribes it to Japanese
text with Whisper, splits the transcript into short loopable sentences, and turns
each one into a dictation exercise. You listen to a sentence on loop, type what
you hear, and get a character-level diff against the reference. Sentences you miss
are queued for review on an SM-2 spaced-repetition schedule.

## Example walk-through

A concrete example of how a user works through a session:

1. **Ingest.** On the **+ Ingest** tab, paste a YouTube URL, e.g.
   `https://youtu.be/dQw4w9WgXcQ`, and submit. The app downloads the audio with
   `yt-dlp`, extracts a WAV, and transcribes it in the background. Poll the job
   until `status: done` — a new deck (e.g. "NHK News — 2026-06-29") appears under
   **Decks**.
2. **Browse.** Click the deck to see every auto-segmented sentence with its
   timestamps. Nothing is revealed yet — the text is hidden until you attempt it.
3. **Practice.** Click **Practice**. The first sentence starts looping
   automatically:
   - You hear: *"今日はとても良い天気でした。"* (audio looping)
   - You type what you caught: `今日はとても良い天気ました`
   - On submit you get a character-level diff:

     ```
     今日はとても良い天気でした
     今日はとても良い天気  ました
                        ^^^ missing 「で」
     ```

   - A correct attempt advances you to the next sentence; a miss adds the sentence
     to your review queue.
4. **Review queue.** The next day (per the SM-2 schedule), missed sentences appear
   under **Review Queue**. Click any item to jump straight to that sentence and
   re-attempt it. Get it right and the interval grows; miss it again and it
   resurfaces sooner.

> On first use the local Whisper model (`large-v3` by default) downloads
> automatically, so the first ingest takes longer. Subsequent runs are fast.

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

## Usage

There are two ways to use the project: the **web app** (recommended — interactive
practice, diffing, and SRS review) and a **standalone CLI** that just preps an
audio source into a worksheet + answer key for offline dictation.

### Run the web app

```sh
uvicorn app.main:app --reload
```

Open http://localhost:8000 in your browser. The full Ingest → Decks → Practice →
Review workflow runs in the browser backed by the SQLite DB and the configured
transcription backend.

Other useful invocations:

```sh
# bind to a different host/port
uvicorn app.main:app --host 0.0.0.0 --port 8080

# production-style (no reload, multiple workers)
uvicorn app.main:app --workers 4
```

### Run the CLI

`main_dictator.py` is a self-contained script: it downloads/loads an audio source,
transcribes it with Whisper, segments it into sentences, and writes a worksheet
(blank lines for you to type) plus an answer key.

```sh
python main_dictator.py <source> [--model large-v3] [--out dictation]
```

Arguments:

| Flag | Default | Description |
| --- | --- | --- |
| `source` | — | YouTube URL or path to a local audio/video file |
| `--model` | `large-v3` | faster-whisper model name |
| `--out` | `dictation` | output filename stem |

Examples:

```sh
# from a YouTube URL (audio downloaded via yt-dlp)
python main_dictator.py "https://youtu.be/dQw4w9WgXcQ" --out lesson01

# from a local file
python main_dictator.py ./audio/nhk.mp3 --model medium --out nhk
```

Output (next to your audio):

```
wrote 42 sentences
audio:      lesson01.wav
worksheet:  lesson01.dictation.txt   # blank lines — fill these in
answer key: lesson01.transcript.txt  # the reference sentences
```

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
