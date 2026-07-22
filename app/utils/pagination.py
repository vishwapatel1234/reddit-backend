"""Keyset (a.k.a. cursor) pagination helpers.

Keyset pagination seeks straight to the next page using an indexed
``(sort_key, id) < (last_sort_key, last_id)`` predicate, so page N costs the same
as page 1 — unlike OFFSET, which scans and discards N rows and degrades linearly.

The cursor is an opaque, URL-safe base64 blob wrapping ``{"k": <sort_key>, "id":
<last_id>}``. It is intentionally not human-editable; clients treat it as a token.
"""

from __future__ import annotations

import base64
import binascii
import json
from datetime import datetime
from typing import Any

from app.core.exceptions import BadRequestError

DEFAULT_LIMIT = 20
MAX_LIMIT = 100


def clamp_limit(limit: int | None) -> int:
    """Bound a client-supplied page size to a safe range."""
    if limit is None:
        return DEFAULT_LIMIT
    return max(1, min(limit, MAX_LIMIT))


def encode_cursor(sort_value: Any, last_id: Any) -> str:
    if isinstance(sort_value, datetime):
        sort_value = sort_value.isoformat()
    raw = json.dumps({"k": sort_value, "id": str(last_id)}, separators=(",", ":"))
    return base64.urlsafe_b64encode(raw.encode("utf-8")).decode("ascii")


def decode_cursor(cursor: str) -> tuple[Any, str]:
    """Return ``(sort_key, last_id)`` from an opaque cursor.

    Raises ``BadRequestError`` on any malformed input so a bad cursor is a clean
    400 rather than a 500.
    """
    try:
        raw = base64.urlsafe_b64decode(cursor.encode("ascii"))
        data = json.loads(raw)
        return data["k"], data["id"]
    except (binascii.Error, json.JSONDecodeError, KeyError, ValueError, UnicodeDecodeError) as exc:
        raise BadRequestError("Invalid pagination cursor.", code="invalid_cursor") from exc
