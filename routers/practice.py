from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app import db
from app.diff import DiffSpan, character_diff, is_exact_match
from app.srs import CardState, next_state

router = APIRouter(prefix="/api")


class SentenceForPractice(BaseModel):
    id: int
    idx: int
    deck_id: int
    start: float
    end: float
    # text deliberately omitted — revealed only after attempt


class AttemptRequest(BaseModel):
    sentence_id: int
    user_text: str


class DiffSpanModel(BaseModel):
    tag: str
    ref: str
    hyp: str


class AttemptResponse(BaseModel):
    correct: bool
    reference: str
    diff: list[DiffSpanModel]


@router.get("/practice/{deck_id}", response_model=list[SentenceForPractice])
async def practice_deck(deck_id: int) -> list[SentenceForPractice]:
    with db.connect() as conn:
        deck = conn.execute("SELECT id FROM decks WHERE id=?", (deck_id,)).fetchone()
        if deck is None:
            raise HTTPException(status_code=404, detail="Deck not found")
        rows = conn.execute(
            "SELECT id, idx, deck_id, start, end FROM sentences WHERE deck_id=? ORDER BY idx",
            (deck_id,),
        ).fetchall()
    return [SentenceForPractice(**dict(r)) for r in rows]


@router.post("/attempt", response_model=AttemptResponse)
async def submit_attempt(req: AttemptRequest) -> AttemptResponse:
    with db.connect() as conn:
        sentence = conn.execute(
            "SELECT id, text FROM sentences WHERE id=?",
            (req.sentence_id,),
        ).fetchone()
        if sentence is None:
            raise HTTPException(status_code=404, detail="Sentence not found")

        reference = sentence["text"]
        correct = is_exact_match(reference, req.user_text)

        conn.execute(
            "INSERT INTO attempts (sentence_id, user_text, correct) VALUES (?, ?, ?)",
            (req.sentence_id, req.user_text, int(correct)),
        )

        # update or insert review schedule
        sched = conn.execute(
            "SELECT interval_days, ease, repetitions FROM review_schedule WHERE sentence_id=?",
            (req.sentence_id,),
        ).fetchone()

        if sched:
            state = CardState(
                interval_days=sched["interval_days"],
                ease=sched["ease"],
                repetitions=sched["repetitions"],
            )
        else:
            state = CardState()

        new_state, due = next_state(state, correct)
        conn.execute(
            """
            INSERT INTO review_schedule (sentence_id, interval_days, ease, due, repetitions)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(sentence_id) DO UPDATE SET
                interval_days=excluded.interval_days,
                ease=excluded.ease,
                due=excluded.due,
                repetitions=excluded.repetitions
            """,
            (req.sentence_id, new_state.interval_days, new_state.ease,
             due.isoformat(), new_state.repetitions),
        )

    spans = character_diff(reference, req.user_text)
    return AttemptResponse(
        correct=correct,
        reference=reference,
        diff=[DiffSpanModel(tag=s.tag, ref=s.ref, hyp=s.hyp) for s in spans],
    )
