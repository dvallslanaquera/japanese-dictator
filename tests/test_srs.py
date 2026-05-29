from datetime import datetime, timezone

from app.srs import CardState, is_due, next_state


def test_first_correct_answer():
    state, due = next_state(CardState(), correct=True)
    assert state.repetitions == 1
    assert state.interval_days == 1.0
    assert due > datetime.now(timezone.utc)


def test_second_correct_answer():
    s0 = CardState(repetitions=1, interval_days=1.0, ease=2.5)
    state, due = next_state(s0, correct=True)
    assert state.interval_days == 4.0
    assert state.repetitions == 2


def test_third_correct_uses_ease():
    s0 = CardState(repetitions=2, interval_days=4.0, ease=2.5)
    state, _ = next_state(s0, correct=True)
    assert state.interval_days == round(4.0 * 2.5, 2)


def test_incorrect_resets():
    s0 = CardState(repetitions=5, interval_days=30.0, ease=2.5)
    state, _ = next_state(s0, correct=False)
    assert state.repetitions == 0
    assert state.interval_days == 1.0
    assert state.ease < 2.5


def test_ease_minimum():
    s0 = CardState(ease=1.3)
    state, _ = next_state(s0, correct=False)
    assert state.ease >= 1.3


def test_is_due_past():
    past = "2000-01-01T00:00:00"
    assert is_due(past)


def test_is_due_future():
    future = "2099-01-01T00:00:00+00:00"
    assert not is_due(future)
