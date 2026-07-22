"""Unit tests for keyset-pagination cursor helpers."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from app.core.exceptions import BadRequestError
from app.utils.pagination import clamp_limit, decode_cursor, encode_cursor


def test_cursor_round_trip_int():
    key, last_id = decode_cursor(encode_cursor(42, "abc"))
    assert key == 42
    assert last_id == "abc"


def test_cursor_round_trip_datetime():
    dt = datetime(2024, 1, 1, 12, 30, tzinfo=UTC)
    key, _ = decode_cursor(encode_cursor(dt, "id-1"))
    assert datetime.fromisoformat(key) == dt


def test_invalid_cursor_raises_bad_request():
    with pytest.raises(BadRequestError):
        decode_cursor("!!!not-base64!!!")


@pytest.mark.parametrize(
    ("value", "expected"),
    [(None, 20), (0, 1), (-5, 1), (50, 50), (1000, 100)],
)
def test_clamp_limit(value, expected):
    assert clamp_limit(value) == expected
