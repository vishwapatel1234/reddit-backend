"""Unit tests for the vote-transition delta math."""

from __future__ import annotations

import pytest

from app.services.vote import _vote_delta


@pytest.mark.parametrize(
    ("old", "new", "expected"),
    [
        (0, 1, (1, 0, 1, 1)),  # new upvote
        (0, -1, (0, 1, -1, -1)),  # new downvote
        (1, 0, (-1, 0, -1, -1)),  # clear an upvote
        (-1, 0, (0, -1, 1, 1)),  # clear a downvote
        (1, -1, (-1, 1, -2, -2)),  # flip up -> down
        (-1, 1, (1, -1, 2, 2)),  # flip down -> up
    ],
)
def test_vote_delta(old, new, expected):
    assert _vote_delta(old, new) == expected
