from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from app import db

router = APIRouter(prefix="/audio")


@router.get("/{deck_id}")
async def serve_audio(deck_id: int) -> FileResponse:
    with db.connect() as conn:
        row = conn.execute(
            "SELECT audio_path FROM decks WHERE id=?", (deck_id,)
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Deck not found")
    audio_path = row["audio_path"]
    if not audio_path or not Path(audio_path).exists():
        raise HTTPException(
            status_code=404,
            detail="Audio file not found",
        )
    return FileResponse(
        audio_path,
        media_type="audio/wav",
        filename=Path(audio_path).name,
    )
