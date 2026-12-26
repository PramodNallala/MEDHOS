from uuid import uuid4

import jwt
import pytest

from app.core.security import create_access_token, decode_access_token, hash_password, verify_password
from app.core.config import settings


def test_password_hash_is_not_plaintext_and_verifies():
    password = "MEDHOS-Secure-Passphrase-2026!"
    encoded = hash_password(password)
    assert encoded != password
    assert verify_password(password, encoded)
    assert not verify_password("wrong-password", encoded)


def test_access_token_round_trip():
    user_id = uuid4()
    token = create_access_token(user_id=user_id)
    assert decode_access_token(token) == user_id


def test_rejects_wrong_token_type():
    token = jwt.encode(
        {"sub": str(uuid4()), "iat": 1, "exp": 4_000_000_000, "type": "refresh"},
        settings.secret_key,
        algorithm="HS256",
    )
    with pytest.raises(jwt.InvalidTokenError):
        decode_access_token(token)


def test_rejects_tampered_token():
    token = create_access_token(user_id=uuid4())
    with pytest.raises(jwt.InvalidTokenError):
        decode_access_token(token + "tampered")
