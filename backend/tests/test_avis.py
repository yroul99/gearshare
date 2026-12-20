"""Avis sur les prêts terminés : base, service, puis API (fiche docs/features/avis/fiche.md)."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Avis, Item, Reservation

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
