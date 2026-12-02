import sys
from pathlib import Path
from uuid import uuid4

import pytest
from pwdlib import PasswordHash

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from services.token_service import (
    create_access_token,
    verify_access_token,
    revoke_token,
)


def test_password_hashing():
    password_hash = PasswordHash.recommended()
    password = "TestPassword123"

    hashed = password_hash.hash(password)

    assert hashed != password
    assert password_hash.verify(password, hashed)
    assert not password_hash.verify("wrong-password", hashed)


def test_create_access_token():
    user_id = str(uuid4())

    token = create_access_token(user_id)

    assert isinstance(token, str)
    assert len(token) > 0


def test_verify_access_token():
    user_id = str(uuid4())
    token = create_access_token(user_id)

    payload = verify_access_token(token)

    assert payload["sub"] == user_id
    assert "exp" in payload


def test_invalid_token():
    with pytest.raises(ValueError, match="Invalid or expired token"):
        verify_access_token("invalid-token")


def test_revoked_token():
    token = create_access_token(str(uuid4()))

    revoke_token(token)

    with pytest.raises(ValueError, match="Token has been revoked"):
        verify_access_token(token)