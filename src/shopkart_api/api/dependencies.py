from collections.abc import Generator
from uuid import uuid4

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from shopkart_api.db.models import User
from shopkart_api.db.session import get_db
from shopkart_api.security.tokens import decode_access_token
from shopkart_api.services.health_service import HealthService

bearer = HTTPBearer(auto_error=False)
MAX_IDENTIFIER_LENGTH = 40


def get_db_session() -> Generator[Session, None, None]:
    yield from get_db()


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    database: Session = Depends(get_db_session),
) -> User:
    if not credentials:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Sign in required")
    try:
        payload = decode_access_token(credentials.credentials)
    except jwt.PyJWTError as error:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid access token") from error
    user = database.get(User, payload["user_id"])
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User no longer exists")
    return user


def require_admin(user: User = Depends(get_current_user)) -> User:
    if user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin access required")
    return user


def new_id(prefix: str) -> str:
    separator = "_"
    available_uuid_length = MAX_IDENTIFIER_LENGTH - len(prefix) - len(separator)
    if available_uuid_length < 1:
        raise ValueError("Identifier prefix is too long")
    return f"{prefix}{separator}{uuid4().hex[:available_uuid_length]}"


def get_health_service() -> Generator[HealthService, None, None]:
    yield HealthService()
