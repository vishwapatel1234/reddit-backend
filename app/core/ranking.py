"""Ranking algorithms used to order feeds and comment threads.

These are pure functions (no I/O) so they are trivially unit-tested and cheap to
call. `hot_score` is persisted on each post and refreshed whenever its vote
tally changes, which lets the "hot" feed be served by a single indexed ORDER BY
instead of ranking rows in Python on every request.
"""

from __future__ import annotations

import math
from datetime import UTC, datetime

# Reddit's reference epoch (2005-12-08 07:46:43 UTC, rounded to the day here).
_EPOCH = datetime(2005, 12, 8, tzinfo=UTC)

# Time weighting: a ~10x score swing is worth roughly this many seconds of age.
_TIME_DIVISOR = 45000.0


def _as_utc(dt: datetime) -> datetime:
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=UTC)


def _epoch_seconds(dt: datetime) -> float:
    return (_as_utc(dt) - _EPOCH).total_seconds()


def hot_score(ups: int, downs: int, created_at: datetime) -> float:
    """Reddit's "hot" ranking: balances net score against submission age.

    Newer posts and higher net scores rank higher; the logarithm means the
    first votes matter far more than the ten-thousandth.
    """
    net = ups - downs
    order = math.log10(max(abs(net), 1))
    if net > 0:
        sign = 1.0
    elif net < 0:
        sign = -1.0
    else:
        sign = 0.0
    return round(sign * order + _epoch_seconds(created_at) / _TIME_DIVISOR, 7)


def wilson_lower_bound(ups: int, downs: int, *, z: float = 1.281551565545) -> float:
    """Lower bound of the Wilson score confidence interval for a Bernoulli param.

    Used for the "best" comment sort: an item with 90/100 upvotes outranks one
    with 9/10 because we are more confident in its quality. `z` defaults to the
    80% confidence level (matching Reddit's implementation).
    """
    n = ups + downs
    if n == 0:
        return 0.0
    phat = ups / n
    z2 = z * z
    return (phat + z2 / (2 * n) - z * math.sqrt((phat * (1 - phat) + z2 / (4 * n)) / n)) / (
        1 + z2 / n
    )
