"""Avis sur les prêts terminés : base, service, puis API (fiche docs/features/avis/fiche.md)."""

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
