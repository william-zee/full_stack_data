from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session, sessionmaker

from app.api.deps import get_db
from app.core.config import settings
from app.core.security import create_access_token, hash_password
from app.models.base import Base  
from app.main import app
from app.models.avis import Avis  # noqa: F401
from app.models.avis_emprunteur import AvisEmprunteur  # noqa: F401
from app.models.item import Item  # noqa: F401 - enregistre la table dans Base.metadata
from app.models.reservation import Reservation  # noqa: F401
from app.models.user import User

_base_url = make_url(settings.DATABASE_URL)
_test_db_name = (
    make_url(settings.TEST_DATABASE_URL).database
    if settings.TEST_DATABASE_URL
    else f"{_base_url.database}_test"
)
TEST_DB_URL = _base_url.set(database=_test_db_name).render_as_string(hide_password=False)
engine = create_engine(TEST_DB_URL)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def _ensure_test_database_exists() -> None:
    """Crée la base de test PostgreSQL si elle n'existe pas encore (ex. volume vierge)."""
    test_url = make_url(TEST_DB_URL)
    admin_url = make_url(settings.DATABASE_URL)
    admin_engine = create_engine(admin_url, isolation_level="AUTOCOMMIT")
    try:
        with admin_engine.connect() as conn:
            exists = conn.execute(
                text("SELECT 1 FROM pg_database WHERE datname = :name"),
                {"name": test_url.database},
            ).scalar()
            if not exists:
                conn.execute(text(f'CREATE DATABASE "{test_url.database}"'))
    finally:
        admin_engine.dispose()


@pytest.fixture(scope="session", autouse=True)
def setup_test_db() -> Iterator[None]:
    """Crée la base et les tables de test au début de la session pytest."""
    _ensure_test_database_exists()
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def db_session() -> Iterator[Session]:
    """Une transaction isolée par test (rollback garanti même si le code appelle commit)."""
    connection = engine.connect()
    transaction = connection.begin()
    session = TestingSessionLocal(
        bind=connection,
        join_transaction_mode="create_savepoint",
    )

    yield session

    session.close()
    transaction.rollback()
    connection.close()


@pytest.fixture
def override_db(db_session: Session) -> Iterator[None]:
    def _get_test_db() -> Iterator[Session]:
        yield db_session

    app.dependency_overrides[get_db] = _get_test_db
    yield
    app.dependency_overrides.clear()


@pytest.fixture
def alice(db_session: Session) -> User:
    user = User(
        email="alice@esiee.fr",
        display_name="Alice",
        password_hash=hash_password("motdepasse-alice"),
    )
    db_session.add(user)
    db_session.flush()
    return user


@pytest.fixture
def bob(db_session: Session) -> User:
    user = User(
        email="bob@esiee.fr",
        display_name="Bob",
        password_hash=hash_password("motdepasse-bob"),
    )
    db_session.add(user)
    db_session.flush()
    return user


@pytest.fixture
def charlie(db_session: Session) -> User:
    """Tiers (ni propriétaire, ni emprunteur) pour tester le 403 sur les réservations."""
    user = User(
        email="charlie@esiee.fr",
        display_name="Charlie",
        password_hash=hash_password("motdepasse-charlie"),
    )
    db_session.add(user)
    db_session.flush()
    return user


@pytest.fixture
def client(override_db: None) -> Iterator[TestClient]:
    """Client anonyme (sans jeton)."""
    with TestClient(app) as c:
        yield c


@pytest.fixture
def client_alice(override_db: None, alice: User) -> Iterator[TestClient]:
    """Instance distincte authentifiée en tant qu'Alice."""
    token = create_access_token(alice.id)
    with TestClient(app, headers={"Authorization": f"Bearer {token}"}) as c:
        yield c


@pytest.fixture
def client_bob(override_db: None, bob: User) -> Iterator[TestClient]:
    """Instance distincte authentifiée en tant que Bob."""
    token = create_access_token(bob.id)
    with TestClient(app, headers={"Authorization": f"Bearer {token}"}) as c:
        yield c


@pytest.fixture
def client_charlie(override_db: None, charlie: User) -> Iterator[TestClient]:
    """Instance distincte authentifiée en tant que Charlie."""
    token = create_access_token(charlie.id)
    with TestClient(app, headers={"Authorization": f"Bearer {token}"}) as c:
        yield c


@pytest.fixture
def item_velo(client_alice: TestClient) -> dict[str, Any]:
    """Un item créé par Alice, renvoyé tel que l'API l'expose."""
    response = client_alice.post(
        "/items",
        json={
            "titre": "Vélo de ville",
            "description": "Trois vitesses",
            "tarif_jour": 8.5,
        },
    )
    assert response.status_code == 201
    return response.json()


@pytest.fixture
def reservation_active(
    client_bob: TestClient, item_velo: dict[str, Any]
) -> dict[str, Any]:
    """Une réservation créée par Bob sur le vélo d'Alice."""
    response = client_bob.post(
        "/reservations",
        json={
            "item_id": item_velo["id"],
            "date_debut": "2026-11-01",
            "date_fin": "2026-11-05",
        },
    )
    assert response.status_code == 201
    return response.json()