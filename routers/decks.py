from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app import db

router = APIRouter(prefix="/api")


class DeckSummary(BaseModel):
    id: int
    name: str
    source: str
    created_at: str
    sentence_count: int


class SentenceModel(BaseModel):
    id: int
    idx: int
    text: str
    start: float
    end: float


class DeckDetail(BaseModel):
    id: int
    name: str
    source: str
    created_at: str
    sentences: list[SentenceModel]


@router.get("/decks", response_model=list[DeckSummary])
async def list_decks() -> list[DeckSummary]:
    with db.connect() as conn:
        rows = conn.execute("""
            SELECT d.id, d.name, d.source, d.created_at,
                   COUNT(s.id) AS sentence_count
            FROM decks d
            LEFT JOIN sentences s ON s.deck_id = d.id
            GROUP BY d.id
            ORDER BY d.created_at DESC
        """).fetchall()
    return [DeckSummary(**dict(r)) for r in rows]


@router.get("/decks/{deck_id}", response_model=DeckDetail)
async def get_deck(deck_id: int) -> DeckDetail:
    with db.connect() as conn:
        deck = conn.execute("SELECT * FROM decks WHERE id=?", (deck_id,)).fetchone()
        if deck is None:
            raise HTTPException(status_code=404, detail="Deck not found")
        sentences = conn.execute(
            "SELECT id, idx, text, start, end FROM sentences WHERE deck_id=? ORDER BY idx",
            (deck_id,),
        ).fetchall()
    return DeckDetail(
        id=deck["id"],
        name=deck["name"],
        source=deck["source"],
        created_at=deck["created_at"],
        sentences=[SentenceModel(**dict(s)) for s in sentences],
    )
