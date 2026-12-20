"""Avis sur les prêts terminés : base, service, puis API (fiche docs/features/avis/fiche.md)."""

from datetime import UTC, date, datetime
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import AccesRefuse, ConflitAvis
from app.models import Avis, Item, Reservation, User
from app.repositories.avis import AvisRepository
from app.repositories.item import ItemRepository
from app.repositories.reservation import ReservationRepository
from app.services.avis import AvisService

# --- Ce que la base garantit -------------------------------------------------


def _assert_refus_de_la_base(db: Session, avis: Avis, contrainte: str) -> None:
    with pytest.raises(IntegrityError, match=contrainte), db.begin_nested():
        db.add(avis)
        db.flush()


def test_la_base_refuse_un_second_avis_sur_la_meme_reservation(
    db: Session, pret_termine: Reservation
) -> None:
    db.add(Avis(reservation_id=pret_termine.id, note=4))
    db.flush()

    second = Avis(reservation_id=pret_termine.id, note=1)

    _assert_refus_de_la_base(db, second, "avis_reservation_unique")


@pytest.mark.parametrize("note", [0, 6])
def test_la_base_refuse_une_note_hors_de_1_a_5(
    db: Session, pret_termine: Reservation, note: int
) -> None:
    avis = Avis(reservation_id=pret_termine.id, note=note)

    _assert_refus_de_la_base(db, avis, "avis_note_valide")


def test_la_base_refuse_un_commentaire_de_plus_de_1000_caracteres(
    db: Session, pret_termine: Reservation
) -> None:
    avis = Avis(reservation_id=pret_termine.id, note=4, commentaire="é" * 1001)

    _assert_refus_de_la_base(db, avis, "avis_commentaire_longueur")


def test_supprimer_un_item_supprime_ses_avis(
    client_alice: TestClient, db: Session, pret_termine: Reservation, item_velo: Item
) -> None:
    db.add(Avis(reservation_id=pret_termine.id, note=4))
    db.flush()
    db.expire_all()

    response = client_alice.delete(f"/items/{item_velo.id}")

    assert response.status_code == 204
    assert db.query(Avis).count() == 0


# --- Les règles métier, testées dans le service, sans HTTP --------------------


@pytest.fixture
def avis_service(db: Session) -> AvisService:
    return AvisService(AvisRepository(db), ReservationRepository(db), ItemRepository(db))


def test_noter_le_pret_d_un_autre_leve_acces_refuse(
    avis_service: AvisService, reservation_active: Reservation, carol: User
) -> None:
    # Le prêt est encore actif : le droit est vérifié avant l'état, un tiers n'apprend rien.
    with pytest.raises(AccesRefuse):
        avis_service.noter(reservation_active.id, note=4, commentaire=None, current_user_id=carol.id)


def test_noter_un_pret_actif_leve_conflit_avis(
    avis_service: AvisService, reservation_active: Reservation, bob: User
) -> None:
    with pytest.raises(ConflitAvis):
        avis_service.noter(reservation_active.id, note=4, commentaire=None, current_user_id=bob.id)


def test_avis_depose_entre_la_verification_et_l_insertion_leve_conflit_avis(
    avis_service: AvisService, db: Session, pret_termine: Reservation, bob: User,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    avis_service.noter(pret_termine.id, note=5, commentaire="Parfait", current_user_id=bob.id)
    # Deux envois simultanés : le second a vérifié avant l'insertion du premier.
    monkeypatch.setattr(AvisRepository, "existe_pour", lambda *args: False)

    with pytest.raises(ConflitAvis):
        avis_service.noter(pret_termine.id, note=1, commentaire=None, current_user_id=bob.id)

    assert [(a.note, a.commentaire) for a in db.query(Avis).all()] == [(5, "Parfait")]


# --- POST /reservations/{id}/avis ----------------------------------------------


def _url(reservation: Reservation) -> str:
    return f"/reservations/{reservation.id}/avis"


def test_ac_02_1_avis_enregistre_et_visible_sur_l_annonce(
    client: TestClient, client_bob: TestClient, pret_termine: Reservation
) -> None:
    response = client_bob.post(_url(pret_termine), json={"note": 4, "commentaire": "Très bon vélo"})

    assert response.status_code == 201
    avis = client.get(f"/items/{pret_termine.item_id}/avis").json()
    assert avis == [response.json()]
    assert (avis[0]["note"], avis[0]["commentaire"]) == (4, "Très bon vélo")


def test_ac_02_2_avis_sans_commentaire_est_enregistre(
    client_bob: TestClient, pret_termine: Reservation
) -> None:
    response = client_bob.post(_url(pret_termine), json={"note": 3})

    assert response.status_code == 201
    assert response.json()["commentaire"] is None


@pytest.mark.parametrize("statut", ["active", "annulee"])
def test_ac_02_5_noter_un_pret_non_termine_est_refuse(
    client_bob: TestClient, db: Session, reservation_active: Reservation, statut: str
) -> None:
    reservation_active.statut = statut
    db.flush()

    response = client_bob.post(_url(reservation_active), json={"note": 4})

    assert response.status_code == 409
    assert "pas terminé" in response.json()["detail"]
    assert db.query(Avis).count() == 0


def test_ac_02_6_second_avis_refuse_et_premier_inchange(
    client_bob: TestClient, pret_termine: Reservation
) -> None:
    premier = client_bob.post(_url(pret_termine), json={"note": 5, "commentaire": "Parfait"}).json()

    response = client_bob.post(_url(pret_termine), json={"note": 1})

    assert response.status_code == 409
    assert client_bob.get(f"/items/{pret_termine.item_id}/avis").json() == [premier]


@pytest.mark.parametrize(
    ("payload", "champ"),
    [
        ({"note": 0}, "note"),
        ({"note": 6}, "note"),
        ({"note": 4.5}, "note"),
        ({"note": "4"}, "note"),
        ({}, "note"),
        ({"note": 4, "commentaire": "é" * 1001}, "commentaire"),
    ],
    ids=["trop-basse", "trop-haute", "non-entiere", "texte", "absente", "commentaire-trop-long"],
)
def test_ac_02_7_avis_invalide_refuse_et_rien_enregistre(
    client_bob: TestClient, db: Session, pret_termine: Reservation, payload: dict[str, Any], champ: str
) -> None:
    response = client_bob.post(_url(pret_termine), json=payload)

    assert response.status_code == 422
    assert [erreur["loc"][-1] for erreur in response.json()["detail"]] == [champ]
    assert db.query(Avis).count() == 0


def test_ac_02_8_noter_une_reservation_inexistante_renvoie_404(client_bob: TestClient) -> None:
    assert client_bob.post("/reservations/999999/avis", json={"note": 4}).status_code == 404


@pytest.mark.parametrize("payload", [{"note": 1}, {"note": 5, "commentaire": "é" * 1000}])
def test_avis_aux_limites_est_accepte(
    client_bob: TestClient, pret_termine: Reservation, payload: dict[str, Any]
) -> None:
    assert client_bob.post(_url(pret_termine), json=payload).status_code == 201


def test_avis_depose_passe_a_vrai_apres_l_avis(
    client_bob: TestClient, db: Session, pret_termine: Reservation
) -> None:
    assert client_bob.get("/reservations").json()[0]["avis_depose"] is False

    client_bob.post(_url(pret_termine), json={"note": 4})
    db.expire_all()   # en production, chaque requête a sa propre session

    response = client_bob.get("/reservations")
    assert response.status_code == 200, response.text
    assert response.json()[0]["avis_depose"] is True


# --- GET /items/{id}/avis --------------------------------------------------------


def _pret_note(
    db: Session, item: Item, emprunteur: User, mois: int, note: int, commentaire: str | None = None
) -> None:
    """Un prêt terminé et son avis, daté du mois donné."""
    pret = Reservation(item_id=item.id, borrower_id=emprunteur.id, date_debut=date(2026, mois, 1),
                       date_fin=date(2026, mois, 3), statut="terminee")
    db.add(pret)
    db.flush()
    db.add(Avis(reservation_id=pret.id, note=note, commentaire=commentaire,
                created_at=datetime(2026, mois, 4, tzinfo=UTC)))
    db.flush()
    db.expire_all()


def test_ac_03_3_avis_du_plus_recent_au_plus_ancien_sans_email(
    client: TestClient, db: Session, item_velo: Item, bob: User, carol: User
) -> None:
    _pret_note(db, item_velo, carol, mois=5, note=5, commentaire="Le plus récent")
    _pret_note(db, item_velo, bob, mois=3, note=4)

    response = client.get(f"/items/{item_velo.id}/avis")

    avis = response.json()
    assert [(a["auteur"], a["note"], a["commentaire"]) for a in avis] == [
        ({"display_name": "Carol"}, 5, "Le plus récent"),
        ({"display_name": "Bob"}, 4, None),
    ]
    assert avis[0]["created_at"].startswith("2026-05-04")
    assert set(avis[0]) == {"id", "note", "commentaire", "created_at", "auteur"}
    assert "@" not in response.text


def test_ac_03_4_avis_d_un_item_inexistant_renvoie_404(client: TestClient) -> None:
    assert client.get("/items/999999/avis").status_code == 404
