from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel

from app import db
from app.srs import is_due

router = APIRouter(prefix="/api")


class ReviewItem(BaseModel):
    sentence_id: int
    deck_id: int
    idx: int
    start: float
    end: float
    due: str
    interval_days: float


@router.get("/review", response_model=list[ReviewItem])
async def get_review_queue() -> list[ReviewItem]:
    with db.connect() as conn:
        rows = conn.execute("""
            SELECT rs.sentence_id, s.deck_id, s.idx, s.start, s.end,
                   rs.due, rs.interval_days
            FROM review_schedule rs
            JOIN sentences s ON s.id = rs.sentence_id
            WHERE rs.due <= datetime('now')
            ORDER BY rs.due ASC
        """).fetchall()
    return [ReviewItem(**dict(r)) for r in rows]
