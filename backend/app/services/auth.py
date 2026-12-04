from sqlalchemy.orm import Session
from app.core.security import hash_password, verify_password
from app.core.exception import EmailAlreadyUsedError
from app.core.security import hash_password, verify_password
from app.models.user import User
from app.repositories import user as user_repo
from app.schemas.user import UserCreate


def register(db: Session, payload: UserCreate) -> User:
    existing = user_repo.get_by_email(db, payload.email)
    if existing is not None:
        raise EmailAlreadyUsedError(f"L'adresse {payload.email} est déjà utilisée.")

    user = User(
        email=payload.email,
        display_name=payload.display_name,
        password_hash=hash_password(payload.password),
    )
    return user_repo.add(db, user)
def authenticate(db: Session, email: str, password: str) -> User | None:
    user = user_repo.get_by_email(db, email)
    if user is None or not verify_password(password, user.password_hash):
        return None
    return user