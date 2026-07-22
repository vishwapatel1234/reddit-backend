"""Unit tests for password hashing and JWT issuance/verification."""

from __future__ import annotations

import uuid

import pytest
from jose import JWTError

from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)


def test_hash_is_not_plaintext_and_verifies():
    hashed = hash_password("s3cret-password")
    assert hashed != "s3cret-password"
    assert verify_password("s3cret-password", hashed)
    assert not verify_password("wrong-password", hashed)


def test_password_longer_than_72_bytes_is_handled():
    long_password = "a" * 200
    assert verify_password(long_password, hash_password(long_password))


def test_access_token_round_trip():
    user_id = uuid.uuid4()
    payload = decode_token(create_access_token(user_id), expected_type="access")
    assert payload["sub"] == str(user_id)
    assert payload["type"] == "access"


def test_refresh_token_rejected_where_access_expected():
    token = create_refresh_token(uuid.uuid4())
    with pytest.raises(JWTError):
        decode_token(token, expected_type="access")


def test_tampered_token_rejected():
    with pytest.raises(JWTError):
        decode_token(create_access_token(uuid.uuid4()) + "tamper", expected_type="access")
