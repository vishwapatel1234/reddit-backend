"""Unit tests for the ranking algorithms (pure functions, no I/O)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from app.core.ranking import hot_score, wilson_lower_bound

_T = datetime(2024, 1, 1, tzinfo=UTC)


def test_hot_increases_with_net_score():
    assert hot_score(100, 0, _T) > hot_score(2, 0, _T)


def test_hot_rewards_recency():
    newer = _T + timedelta(days=1)
    assert hot_score(5, 0, newer) > hot_score(5, 0, _T)


def test_hot_handles_naive_datetime_as_utc():
    assert hot_score(3, 1, datetime(2024, 1, 1)) == hot_score(3, 1, _T)


def test_hot_negative_for_downvoted():
    # Old, heavily downvoted content ranks below neutral.
    assert hot_score(0, 50, _T) < hot_score(0, 0, _T)


def test_wilson_empty_is_zero():
    assert wilson_lower_bound(0, 0) == 0.0


def test_wilson_more_data_more_confidence():
    # Same 90% ratio, but a larger sample yields a higher lower bound.
    assert wilson_lower_bound(90, 10) > wilson_lower_bound(9, 1)


def test_wilson_within_unit_interval():
    assert 0.0 <= wilson_lower_bound(37, 5) <= 1.0
