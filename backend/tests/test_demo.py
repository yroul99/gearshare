import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.demo import COMPTES, DemoImpossible, peupler
from app.models import Avis, Item, Reservation, User


def _connexion(client: TestClient, mot_de_passe: str) -> int:
    return client.post(
        "/auth/login", data={"username": COMPTES["Camille"], "password": mot_de_passe}
    ).status_code


def _nombres(db: Session) -> list[int | None]:
    return [db.scalar(select(func.count(modele.id))) for modele in (User, Item, Reservation, Avis)]


def test_front_ac_04_1_demo_remplit_une_base_vide(client: TestClient, db: Session) -> None:
    mot_de_passe = peupler(db)

    assert _connexion(client, mot_de_passe) == 200
    assert set(db.scalars(select(Reservation.statut))) == {"active", "annulee", "terminee"}
    assert any(pret.a_cloturer for pret in db.scalars(select(Reservation)))
    assert client.get("/items", params={"q": "vélo"}).json()[0]["note_moyenne"] == 4.5


def test_front_ac_04_2_demo_relancee_ne_double_rien(client: TestClient, db: Session) -> None:
    ancien = peupler(db)
    avant = _nombres(db)

    nouveau = peupler(db)

    assert _nombres(db) == avant
    assert _connexion(client, nouveau) == 200
    assert _connexion(client, ancien) == 401


def test_demo_refuse_de_prendre_le_compte_de_quelqu_un(db: Session) -> None:
    inscrit = User(email=COMPTES["Camille"], display_name="Une vraie Camille", password_hash="x")
    db.add(inscrit)
    db.flush()

    with pytest.raises(DemoImpossible):
        peupler(db)

    assert inscrit.password_hash == "x"
    assert _nombres(db) == [1, 0, 0, 0]
