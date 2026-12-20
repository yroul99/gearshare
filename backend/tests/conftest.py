from collections.abc import Callable, Iterator
from datetime import date
from decimal import Decimal
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import Session, sessionmaker

from app.api.deps import get_db
from app.core.config import settings
from app.core.security import create_access_token
from app.main import app
from app.models import Base, Item, Reservation, User
from tests.dates import dans


@pytest.fixture(scope="session")
def engine() -> Iterator[Engine]:
    engine = create_engine(settings.test_database_url)
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield engine
    Base.metadata.drop_all(engine)


@pytest.fixture
def db(engine: Engine) -> Iterator[Session]:
    """Une session par test, dans une transaction annulée à la fin."""
    connection = engine.connect()
    transaction = connection.begin()
    session = sessionmaker(bind=connection, autoflush=False, autocommit=False)()

    yield session

    session.close()
    transaction.rollback()      # tout ce que le test a écrit disparaît
    connection.close()


@pytest.fixture
def client(db: Session) -> Iterator[TestClient]:
    app.dependency_overrides[get_db] = lambda: db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


# --- Utilisateurs et clients authentifiés -------------------------------------


def _user(db: Session, email: str, display_name: str) -> User:
    user = User(email=email, display_name=display_name, password_hash="x")
    db.add(user)
    db.flush()
    return user


@pytest.fixture
def alice(db: Session) -> User:
    return _user(db, "alice@esiee.fr", "Alice")


@pytest.fixture
def bob(db: Session) -> User:
    return _user(db, "bob@esiee.fr", "Bob")


@pytest.fixture
def carol(db: Session) -> User:
    return _user(db, "carol@esiee.fr", "Carol")


def _bearer(user: User) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(user.id)}"}


@pytest.fixture
def client_alice(client: TestClient, alice: User) -> TestClient:
    return TestClient(app, headers=_bearer(alice))


@pytest.fixture
def client_bob(client: TestClient, bob: User) -> TestClient:
    return TestClient(app, headers=_bearer(bob))


@pytest.fixture
def client_carol(client: TestClient, carol: User) -> TestClient:
    return TestClient(app, headers=_bearer(carol))


# --- Données ------------------------------------------------------------------


@pytest.fixture
def item_velo(db: Session, alice: User) -> Item:
    """Un item d'Alice."""
    item = Item(owner_id=alice.id, titre="Vélo de ville", description="Trois vitesses",
                tarif_jour=Decimal("8.50"))
    db.add(item)
    db.flush()
    return item


@pytest.fixture
def reservation_active(db: Session, item_velo: Item, bob: User) -> Reservation:
    """Une réservation au statut `active` du vélo d'Alice, empruntée par Bob, dont la fin est passée."""
    reservation = Reservation(item_id=item_velo.id, borrower_id=bob.id,
                              date_debut=date(2026, 9, 1), date_fin=date(2026, 9, 5),
                              statut="active")
    db.add(reservation)
    db.flush()
    return reservation


@pytest.fixture
def pret_termine(db: Session, reservation_active: Reservation) -> Reservation:
    """Le prêt du vélo d'Alice à Bob, clôturé."""
    reservation_active.statut = "terminee"
    db.flush()
    return reservation_active


@pytest.fixture
def compter_requetes(db: Session) -> Callable[[Callable[[], Any]], int]:
    """Le nombre de requêtes SQL émises par un appel, sans rien devoir à ce que la session a en mémoire."""

    def compter(action: Callable[[], Any]) -> int:
        requetes: list[str] = []

        def noter(conn: Any, cursor: Any, statement: str, *args: Any) -> None:
            requetes.append(statement)

        db.expire_all()
        connexion = db.connection()
        event.listen(connexion, "before_cursor_execute", noter)
        try:
            action()
        finally:
            event.remove(connexion, "before_cursor_execute", noter)
        return len(requetes)

    return compter


@pytest.fixture
def reservation_a_venir(db: Session, item_velo: Item, bob: User) -> Reservation:
    """Le vélo d'Alice réservé par Bob, de J+10 à J+14."""
    reservation = Reservation(item_id=item_velo.id, borrower_id=bob.id,
                              date_debut=dans(10), date_fin=dans(14), statut="active")
    db.add(reservation)
    db.flush()
    return reservation
