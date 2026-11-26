import uuid
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from docuflow.core.config import get_settings

ALGORITHM = "HS256"


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))

def create_access_token(user_id : uuid.UUID) -> str:
    now = datetime.now(timezone.utc)
    settings = get_settings()
    payload = {
        "sub": str(user_id),
        "iat": now, #iat: issued at time
        "exp": now + timedelta(minutes=settings.access_token_expire_minutes)#exp: expiration time
    }
    return jwt.encode(payload, settings.secret_key, algorithm=ALGORITHM)

def decode_access_token(token: str) -> uuid.UUID:
    """ Raises jwt.InvalidTokenError if the token is bad or expired"""
    payload = jwt.decode(token, get_settings().secret_key, algorithms=[ALGORITHM])
    return uuid.UUID(payload["sub"])#sub: subject, the user id of the token owner
