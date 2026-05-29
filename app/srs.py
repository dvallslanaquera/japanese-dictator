from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone


@dataclass
class CardState:
    interval_days: float = 1.0
    ease: float = 2.5
    repetitions: int = 0


def next_state(state: CardState, correct: bool) -> tuple[CardState, datetime]:
    """
    SM-2-lite update. Returns the new state and the absolute due datetime (UTC).

    Correct answer: apply the SM-2 interval progression.
    Incorrect answer: reset repetitions to 0, set interval to 1 day, keep ease
    but reduce it slightly (min 1.3).
    """
    ease = state.ease
    reps = state.repetitions
    interval = state.interval_days

    if correct:
        if reps == 0:
            interval = 1.0
        elif reps == 1:
            interval = 4.0
        else:
            interval = round(interval * ease, 2)
        reps += 1
        # correct answer gives a small ease boost (SM-2 uses quality 4 by default)
        ease = max(1.3, ease + 0.1)
    else:
        reps = 0
        interval = 1.0
        ease = max(1.3, ease - 0.2)

    due = datetime.now(timezone.utc) + timedelta(days=interval)
    return CardState(interval_days=interval, ease=ease, repetitions=reps), due


def is_due(due_str: str) -> bool:
    due = datetime.fromisoformat(due_str.replace("Z", "+00:00"))
    if due.tzinfo is None:
        due = due.replace(tzinfo=timezone.utc)
    return datetime.now(timezone.utc) >= due
