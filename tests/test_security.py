import uuid

import jwt
import pytest

from docuflow.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)

def test_password_roadtrip():
    password = "mysecretpassword"
    hashed = hash_password(password)
    assert hashed != password
    assert verify_password(password, hashed)
    assert not verify_password("wrong_" + password , hashed)


def test_access_token_roadtrip():
    user_id = uuid.uuid4()
    assert create_access_token(user_id)
    assert decode_access_token(create_access_token(user_id)) == user_id


def test_bad_token_rejected():
     with pytest.raises(jwt.InvalidTokenError):
        decode_access_token("this.is.not.a.valid.token")