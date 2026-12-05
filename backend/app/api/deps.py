from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
import jwt
from sqlalchemy.orm import Session

from app.core.security import decode_access_token
from app.db.session import SessionLocal
from app.models.user import User
from app.repositories import user as user_repo


def get_db():
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


DbSession = Annotated[Session, Depends(get_db)]

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")
optional_oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="/auth/login",
    auto_error=False,
)

CREDENTIALS_EXCEPTION = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Identifiants invalides ou expirés",
    headers={"WWW-Authenticate": "Bearer"},
)


def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    db: DbSession,
) -> User:
    try:
        payload = decode_access_token(token)
        sub = payload.get("sub")
        if sub is None:
            raise CREDENTIALS_EXCEPTION
        user_id = int(sub)
    except Exception:
        raise CREDENTIALS_EXCEPTION

    user = user_repo.get_by_id(db, user_id)
    if user is None:
        raise CREDENTIALS_EXCEPTION

    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def get_optional_current_user(
    token: Annotated[str | None, Depends(optional_oauth2_scheme)],
    db: DbSession,
) -> User | None:
    if token is None:
        return None

    try:
        payload = decode_access_token(token)
        sub = payload.get("sub")
        if sub is None:
            raise CREDENTIALS_EXCEPTION
        user_id = int(sub)
    except (jwt.InvalidTokenError, AttributeError, TypeError, ValueError):
        raise CREDENTIALS_EXCEPTION

    user = user_repo.get_by_id(db, user_id)
    if user is None:
        raise CREDENTIALS_EXCEPTION

    return user


OptionalCurrentUser = Annotated[
    User | None,
    Depends(get_optional_current_user),
]