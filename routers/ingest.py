from __future__ import annotations

import uuid

from fastapi import APIRouter, BackgroundTasks, HTTPException, Request
from pydantic import BaseModel

from app import db
from app.config import AppConfig
from app.ingest import extract_audio
from app.segment import Sentence
from app.transcribe.base import TranscribeBackend

router = APIRouter(prefix="/api")


class IngestRequest(BaseModel):
    source: str
    name: str | None = None


class JobResponse(BaseModel):
    job_id: str
    status: str
    deck_id: int | None = None
    error: str | None = None


def _run_ingest(
    job_id: str,
    source: str,
    name: str,
    cfg: AppConfig,
    backend: TranscribeBackend,
) -> None:
    try:
        _set_job_status(job_id, "extracting")
        wav_path = extract_audio(source, cfg.audio_dir)

        _set_job_status(job_id, "transcribing")
        sentences: list[Sentence] = backend.transcribe(wav_path)

        _set_job_status(job_id, "saving")
        deck_id = _save_deck(name, source, str(wav_path), sentences)
        _set_job_done(job_id, deck_id)
    except Exception as exc:
        _set_job_error(job_id, str(exc))
        raise


def _set_job_status(job_id: str, status: str) -> None:
    with db.connect() as conn:
        conn.execute(
            "UPDATE jobs SET status=?, updated_at=datetime('now') WHERE id=?",
            (status, job_id),
        )


def _set_job_done(job_id: str, deck_id: int) -> None:
    with db.connect() as conn:
        conn.execute(
            "UPDATE jobs SET status='done', deck_id=?,"
            " updated_at=datetime('now') WHERE id=?",
            (deck_id, job_id),
        )


def _set_job_error(job_id: str, error: str) -> None:
    with db.connect() as conn:
        conn.execute(
            "UPDATE jobs SET status='error', error=?,"
            " updated_at=datetime('now') WHERE id=?",
            (error, job_id),
        )


def _save_deck(
    name: str,
    source: str,
    audio_path: str,
    sentences: list[Sentence],
) -> int:
    with db.connect() as conn:
        cur = conn.execute(
            "INSERT INTO decks (name, source, audio_path) VALUES (?,?,?)",
            (name, source, audio_path),
        )
        deck_id = cur.lastrowid
        conn.executemany(
            "INSERT INTO sentences"
            " (deck_id, idx, text, start, end) VALUES (?, ?, ?, ?, ?)",
            [
                (deck_id, i, s.text, s.start, s.end)
                for i, s in enumerate(sentences)
            ],
        )
    return deck_id


@router.post("/ingest", response_model=JobResponse)
async def ingest(
    req: IngestRequest,
    request: Request,
    background_tasks: BackgroundTasks,
) -> JobResponse:
    cfg: AppConfig = request.app.state.cfg
    backend: TranscribeBackend = request.app.state.backend

    job_id = str(uuid.uuid4())
    name = req.name or req.source.split("/")[-1].split("?")[0] or job_id

    with db.connect() as conn:
        conn.execute(
            "INSERT INTO jobs (id, status, source) VALUES (?, 'pending', ?)",
            (job_id, req.source),
        )

    background_tasks.add_task(
        _run_ingest, job_id, req.source, name, cfg, backend
    )
    return JobResponse(job_id=job_id, status="pending")


@router.get("/jobs/{job_id}", response_model=JobResponse)
async def get_job(job_id: str) -> JobResponse:
    with db.connect() as conn:
        row = conn.execute(
            "SELECT * FROM jobs WHERE id=?", (job_id,)
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Job not found")
    return JobResponse(
        job_id=row["id"],
        status=row["status"],
        deck_id=row["deck_id"],
        error=row["error"],
    )
