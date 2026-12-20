from collections.abc import Callable
from datetime import date, timedelta
from decimal import Decimal
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import RessourceIntrouvable
from app.models import Item, Reservation, User
from app.repositories.reservation import ReservationRepository
from tests.dates import creneau, dans

RESERVATION_INEXISTANTE = 999_999


def _payload(item_id: int, **champs: Any) -> dict[str, Any]:
    return {"item_id": item_id, **creneau(10, 14), **champs}


@pytest.fixture
def item_tente(db: Session, alice: User) -> Item:
    """Un second item d'Alice."""
    item = Item(owner_id=alice.id, titre="Tente 2 places", tarif_jour=Decimal("12.00"))
    db.add(item)
    db.flush()
    return item


# --- POST /reservations ------------------------------------------------------


def test_creer_reservation_renvoie_201_au_statut_active(
    client_bob: TestClient, item_velo: Item, alice: User, bob: User
) -> None:
    response = client_bob.post("/reservations", json=_payload(item_velo.id))

    assert response.status_code == 201
    corps = response.json()
    assert isinstance(corps["id"], int)
    assert corps == {
        "id": corps["id"], "item_id": item_velo.id, "borrower_id": bob.id,
        **creneau(10, 14), "statut": "active", "avis_depose": False, "a_cloturer": False,
        "item": {"titre": "Vélo de ville", "owner": {"id": alice.id, "display_name": "Alice"}},
        "borrower": {"display_name": "Bob"},
    }


def test_reservation_creee_est_relisible(client_bob: TestClient, item_velo: Item) -> None:
    creee = client_bob.post("/reservations", json=_payload(item_velo.id)).json()

    response = client_bob.get(f"/reservations/{creee['id']}")

    assert response.status_code == 200
    assert response.json() == creee


@pytest.mark.parametrize(
    "dates", [creneau(14, 10), creneau(10, 10)],
    ids=["inversees", "egales"],
)
def test_creer_reservation_avec_dates_incoherentes_renvoie_422(
    client_bob: TestClient, item_velo: Item, dates: dict[str, str]
) -> None:
    response = client_bob.post("/reservations", json=_payload(item_velo.id, **dates))

    assert response.status_code == 422
    assert [erreur["type"] for erreur in response.json()["detail"]] == ["creneau_inverse"]
    assert client_bob.get("/reservations").json() == []


def test_reserver_a_une_date_passee_est_refuse(client_bob: TestClient, item_velo: Item) -> None:
    response = client_bob.post("/reservations", json=_payload(item_velo.id, **creneau(-1, 3)))

    assert response.status_code == 422
    assert [erreur["type"] for erreur in response.json()["detail"]] == ["creneau_passe"]
    assert client_bob.get("/reservations").json() == []


def test_reserver_a_partir_d_aujourd_hui_est_accepte(client_bob: TestClient, item_velo: Item) -> None:
    response = client_bob.post("/reservations", json=_payload(item_velo.id, **creneau(0, 1)))

    assert response.status_code == 201


@pytest.mark.parametrize(
    ("champs", "champ_en_erreur"),
    [
        ({"item_id": 0}, "item_id"),
        ({"date_debut": "pas-une-date"}, "date_debut"),
        ({"statut": "annulee"}, "statut"),   # le client ne choisit pas le statut
    ],
)
def test_creer_reservation_avec_champ_invalide_renvoie_422(
    client_bob: TestClient, champs: dict[str, Any], champ_en_erreur: str
) -> None:
    response = client_bob.post("/reservations", json={**_payload(1), **champs})

    assert response.status_code == 422
    assert champ_en_erreur in [erreur["loc"][-1] for erreur in response.json()["detail"]]


def test_creer_reservation_sans_date_fin_renvoie_422(client_bob: TestClient) -> None:
    payload = _payload(1)
    del payload["date_fin"]

    response = client_bob.post("/reservations", json=payload)

    assert response.status_code == 422
    assert "date_fin" in [erreur["loc"][-1] for erreur in response.json()["detail"]]


def test_creer_reservation_sur_item_inexistant_renvoie_404(client_bob: TestClient) -> None:
    response = client_bob.post("/reservations", json=_payload(999_999))

    assert response.status_code == 404


def test_creer_reservation_sur_item_indisponible_renvoie_409(
    client_bob: TestClient, db: Session, item_velo: Item
) -> None:
    item_velo.disponible = False
    db.flush()

    response = client_bob.post("/reservations", json=_payload(item_velo.id))

    assert response.status_code == 409


def test_creer_reservation_sur_creneau_deja_pris_renvoie_409(
    client_bob: TestClient, reservation_a_venir: Reservation, item_velo: Item
) -> None:
    response = client_bob.post("/reservations", json=_payload(
        item_velo.id, **creneau(12, 17),
    ))

    assert response.status_code == 409
    assert response.json()["detail"] == "Ce créneau est déjà réservé"


# --- Le créneau est aussi protégé par la base ---------------------------------


def _reservation(item: Item, emprunteur: User, debut: date, fin: date, statut: str) -> Reservation:
    return Reservation(item_id=item.id, borrower_id=emprunteur.id,
                       date_debut=debut, date_fin=fin, statut=statut)


def test_la_base_refuse_deux_reservations_actives_qui_se_chevauchent(
    db: Session, reservation_active: Reservation, item_velo: Item, carol: User
) -> None:
    conflit = _reservation(item_velo, carol, date(2026, 9, 4), date(2026, 9, 8), "active")

    with pytest.raises(IntegrityError, match="reservations_sans_chevauchement"), db.begin_nested():
        db.add(conflit)
        db.flush()


@pytest.mark.parametrize(
    ("debut", "fin", "statut"),
    [(date(2026, 9, 5), date(2026, 9, 8), "active"), (date(2026, 9, 2), date(2026, 9, 4), "annulee")],
    ids=["jointive", "annulee"],
)
def test_la_base_accepte_une_reservation_jointive_ou_annulee(
    db: Session, reservation_active: Reservation, item_velo: Item, carol: User,
    debut: date, fin: date, statut: str,
) -> None:
    db.add(_reservation(item_velo, carol, debut, fin, statut))

    db.flush()   # ne lève pas


def test_creneau_pris_entre_la_verification_et_l_insertion_renvoie_409(
    client_carol: TestClient, client_bob: TestClient, reservation_a_venir: Reservation,
    item_velo: Item, monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Deux requêtes simultanées : celle de Carol a vérifié le créneau avant l'insertion de Bob.
    monkeypatch.setattr(ReservationRepository, "find_chevauchements", lambda *args: [])

    response = client_carol.post("/reservations", json=_payload(item_velo.id))

    assert response.status_code == 409
    assert response.json()["detail"] == "Ce créneau est déjà réservé"
    assert len(client_bob.get("/reservations").json()) == 1


def test_annonce_supprimee_entre_la_verification_et_l_insertion_leve_introuvable(
    db: Session, bob: User
) -> None:
    demande = Reservation(item_id=RESERVATION_INEXISTANTE, borrower_id=bob.id, statut="active",
                          date_debut=date.today(), date_fin=date.today() + timedelta(days=2))

    with pytest.raises(RessourceIntrouvable):
        ReservationRepository(db).add(demande)


# --- GET /items/{item_id}/creneaux ---------------------------------------------


def test_creneaux_publics_ne_donnent_que_les_dates_actives_a_venir(
    client: TestClient, db: Session, item_velo: Item, bob: User
) -> None:
    jour = date.today()
    a_venir = (jour + timedelta(days=10), jour + timedelta(days=12))
    db.add_all([
        _reservation(item_velo, bob, *a_venir, "active"),
        _reservation(item_velo, bob, jour + timedelta(days=20), jour + timedelta(days=22), "annulee"),
        _reservation(item_velo, bob, jour - timedelta(days=9), jour - timedelta(days=7), "active"),
    ])
    db.flush()

    response = client.get(f"/items/{item_velo.id}/creneaux")

    assert response.status_code == 200
    assert response.json() == [
        {"date_debut": a_venir[0].isoformat(), "date_fin": a_venir[1].isoformat()}
    ]


def test_creneaux_d_un_item_inexistant_renvoie_404(client: TestClient) -> None:
    assert client.get("/items/999999/creneaux").status_code == 404


# --- GET /reservations -------------------------------------------------------


def test_lister_sans_reservation_renvoie_liste_vide(client_bob: TestClient) -> None:
    response = client_bob.get("/reservations")

    assert response.status_code == 200
    assert response.json() == []


def test_lister_filtre_par_item_id(
    client_bob: TestClient, item_velo: Item, item_tente: Item
) -> None:
    premiere = client_bob.post("/reservations", json=_payload(item_velo.id)).json()
    client_bob.post("/reservations", json=_payload(item_tente.id))
    troisieme = client_bob.post("/reservations", json=_payload(
        item_velo.id, **creneau(40, 42),
    )).json()

    response = client_bob.get("/reservations", params={"item_id": item_velo.id})

    assert [r["id"] for r in response.json()] == [premiere["id"], troisieme["id"]]


def test_lister_avec_limit_tronque_la_liste(client_bob: TestClient, item_velo: Item) -> None:
    ids = [
        client_bob.post("/reservations", json=_payload(
            item_velo.id, **creneau(10 * n, 10 * n + 4),
        )).json()["id"]
        for n in (1, 2, 3)
    ]

    response = client_bob.get("/reservations", params={"limit": 2})

    assert [r["id"] for r in response.json()] == ids[:2]


@pytest.mark.parametrize("params", [{"limit": 0}, {"limit": 500}, {"item_id": 0}])
def test_lister_avec_parametre_invalide_renvoie_422(
    client_bob: TestClient, params: dict[str, int]
) -> None:
    response = client_bob.get("/reservations", params=params)

    assert response.status_code == 422


# --- GET /reservations/{reservation_id} --------------------------------------


def test_consulter_reservation_inexistante_renvoie_404(client_bob: TestClient) -> None:
    response = client_bob.get(f"/reservations/{RESERVATION_INEXISTANTE}")

    assert response.status_code == 404
    assert response.json()["detail"] == f"Réservation {RESERVATION_INEXISTANTE} introuvable"


@pytest.mark.parametrize("reservation_id", ["abc", "0"])
def test_consulter_reservation_avec_id_invalide_renvoie_422(
    client_bob: TestClient, reservation_id: str
) -> None:
    response = client_bob.get(f"/reservations/{reservation_id}")

    assert response.status_code == 422


# --- PATCH /reservations/{reservation_id} ------------------------------------

ANNULER = {"statut": "annulee"}


def test_annuler_reservation_passe_le_statut_a_annulee(
    client_bob: TestClient, reservation_a_venir: Reservation
) -> None:
    response = client_bob.patch(f"/reservations/{reservation_a_venir.id}", json=ANNULER)

    assert response.status_code == 200
    assert response.json()["statut"] == "annulee"
    assert client_bob.get(f"/reservations/{reservation_a_venir.id}").json()["statut"] == "annulee"


def test_annuler_une_reservation_deja_annulee_renvoie_409(
    client_bob: TestClient, reservation_a_venir: Reservation
) -> None:
    # Given : la réservation a déjà été annulée.
    client_bob.patch(f"/reservations/{reservation_a_venir.id}", json=ANNULER)

    # When : on demande une seconde annulation.
    response = client_bob.patch(f"/reservations/{reservation_a_venir.id}", json=ANNULER)

    # Then : l'API refuse avec un conflit, et la réservation reste annulée.
    assert response.status_code == 409
    assert client_bob.get(f"/reservations/{reservation_a_venir.id}").json()["statut"] == "annulee"


@pytest.mark.parametrize("qui", ["client_alice", "client_bob"])
def test_ac_01_7_annuler_un_pret_fini_est_refuse(
    qui: str, request: pytest.FixtureRequest, reservation_active: Reservation
) -> None:
    client = request.getfixturevalue(qui)
    url = f"/reservations/{reservation_active.id}"

    response = client.patch(url, json=ANNULER)

    assert response.status_code == 409
    assert "Ce prêt est fini" in response.json()["detail"]
    assert client.get(url).json()["statut"] == "active"


def test_ac_01_7_annuler_le_jour_du_retour_est_accepte(
    client_bob: TestClient, db: Session, reservation_a_venir: Reservation
) -> None:
    reservation_a_venir.date_debut, reservation_a_venir.date_fin = dans(-2), dans(0)
    db.flush()

    assert client_bob.patch(f"/reservations/{reservation_a_venir.id}", json=ANNULER).status_code == 200


def test_identifiant_trop_grand_pour_la_base_renvoie_422(client_bob: TestClient) -> None:
    geant = 2**63
    demande = {"item_id": geant, "date_debut": str(dans(1)), "date_fin": str(dans(2))}

    assert client_bob.get(f"/items/{geant}").status_code == 422
    assert client_bob.get(f"/reservations/{geant}").status_code == 422
    assert client_bob.get("/reservations", params={"item_id": geant}).status_code == 422
    assert client_bob.post("/reservations", json=demande).status_code == 422
    assert client_bob.get(f"/items/{geant - 1}").status_code == 404


def test_annuler_reservation_inexistante_renvoie_404(client_bob: TestClient) -> None:
    response = client_bob.patch(f"/reservations/{RESERVATION_INEXISTANTE}", json=ANNULER)

    assert response.status_code == 404


@pytest.mark.parametrize("payload", [{"statut": "active"}, {}])
def test_patch_reservation_refuse_un_statut_non_modifiable(
    client_bob: TestClient, reservation_active: Reservation, payload: dict[str, str]
) -> None:
    response = client_bob.patch(f"/reservations/{reservation_active.id}", json=payload)

    assert response.status_code == 422


# --- Clôturer un prêt (fiche « avis », US-01) ---------------------------------

CLOTURER = {"statut": "terminee"}


def test_ac_01_1_le_preteur_cloture_et_la_reservation_est_terminee(
    client_alice: TestClient, client_bob: TestClient, reservation_active: Reservation
) -> None:
    url = f"/reservations/{reservation_active.id}"

    response = client_alice.patch(url, json=CLOTURER)

    assert response.status_code == 200
    assert response.json()["statut"] == "terminee"
    assert client_alice.get(url).json()["statut"] == "terminee"
    assert client_bob.get(url).json()["statut"] == "terminee"


@pytest.mark.parametrize("statut", ["annulee", "terminee"])
def test_ac_01_4_cloturer_une_reservation_non_active_est_refuse(
    client_alice: TestClient, db: Session, reservation_active: Reservation, statut: str
) -> None:
    reservation_active.statut = statut
    db.flush()

    response = client_alice.patch(f"/reservations/{reservation_active.id}", json=CLOTURER)

    assert response.status_code == 409
    assert client_alice.get(f"/reservations/{reservation_active.id}").json()["statut"] == statut


def test_ac_01_6_cloturer_un_pret_pas_encore_commence_est_refuse(
    client_alice: TestClient, client_bob: TestClient, reservation_a_venir: Reservation
) -> None:
    url = f"/reservations/{reservation_a_venir.id}"

    response = client_alice.patch(url, json=CLOTURER)

    assert response.status_code == 409
    assert "pas encore commencé" in response.json()["detail"]
    assert client_alice.get(url).json()["statut"] == "active"
    assert client_bob.post(f"{url}/avis", json={"note": 1}).status_code == 409


def test_ac_01_6_cloturer_des_le_premier_jour_est_accepte(
    client_alice: TestClient, db: Session, reservation_a_venir: Reservation
) -> None:
    reservation_a_venir.date_debut = dans(0)
    db.flush()

    response = client_alice.patch(f"/reservations/{reservation_a_venir.id}", json=CLOTURER)

    assert response.status_code == 200


def test_ac_01_5_cloturer_une_reservation_inexistante_renvoie_404(client_alice: TestClient) -> None:
    response = client_alice.patch(f"/reservations/{RESERVATION_INEXISTANTE}", json=CLOTURER)

    assert response.status_code == 404


def test_annuler_une_reservation_terminee_renvoie_409(
    client_alice: TestClient, client_bob: TestClient, reservation_active: Reservation
) -> None:
    client_alice.patch(f"/reservations/{reservation_active.id}", json=CLOTURER)

    response = client_bob.patch(f"/reservations/{reservation_active.id}", json=ANNULER)

    assert response.status_code == 409
    assert client_bob.get(f"/reservations/{reservation_active.id}").json()["statut"] == "terminee"


# --- Mes emprunts et mes prêts (fiche « mon espace », US-01 et US-02) --------------


@pytest.fixture
def item_de_carol(db: Session, carol: User) -> Item:
    item = Item(owner_id=carol.id, titre="Guitare", tarif_jour=Decimal("6.00"))
    db.add(item)
    db.flush()
    return item


def _ajouter(db: Session, *reservations: Reservation) -> None:
    db.add_all(reservations)
    db.flush()
    db.expire_all()


def _lister(client: TestClient, role: str) -> list[dict[str, Any]]:
    response = client.get("/reservations", params={"role": role})
    assert response.status_code == 200
    return response.json()


def test_me_ac_01_1_mes_emprunts_avec_materiel_preteur_dates_et_etat(
    client_bob: TestClient, db: Session, item_velo: Item, alice: User, bob: User
) -> None:
    _ajouter(
        db,
        _reservation(item_velo, bob, dans(-9), dans(-7), "terminee"),
        _reservation(item_velo, bob, dans(1), dans(3), "active"),
        _reservation(item_velo, bob, dans(5), dans(6), "annulee"),
    )

    emprunts = _lister(client_bob, "emprunteur")

    assert [(e["date_debut"], e["date_fin"], e["statut"]) for e in emprunts] == [
        (dans(-9).isoformat(), dans(-7).isoformat(), "terminee"),
        (dans(1).isoformat(), dans(3).isoformat(), "active"),
        (dans(5).isoformat(), dans(6).isoformat(), "annulee"),
    ]
    assert all(
        e["item"] == {"titre": "Vélo de ville", "owner": {"id": alice.id, "display_name": "Alice"}}
        for e in emprunts
    )


def test_me_ac_01_2_avis_depose_indique_dans_mes_emprunts(
    client_bob: TestClient, db: Session, pret_termine: Reservation
) -> None:
    assert [e["avis_depose"] for e in _lister(client_bob, "emprunteur")] == [False]

    client_bob.post(f"/reservations/{pret_termine.id}/avis", json={"note": 4})
    db.expire_all()

    assert [e["avis_depose"] for e in _lister(client_bob, "emprunteur")] == [True]


def test_me_ac_01_3_les_emprunts_des_autres_sont_absents(
    client_alice: TestClient, client_bob: TestClient, db: Session,
    item_velo: Item, item_de_carol: Item, bob: User, carol: User,
) -> None:
    _ajouter(
        db,
        _reservation(item_velo, carol, dans(1), dans(3), "active"),
        _reservation(item_de_carol, bob, dans(1), dans(3), "active"),
    )

    assert [e["item"]["titre"] for e in _lister(client_bob, "emprunteur")] == ["Guitare"]
    assert _lister(client_alice, "emprunteur") == []   # Alice prête, elle n'emprunte pas


def test_me_ac_02_1_mes_prets_de_toutes_mes_annonces_sans_email(
    client_alice: TestClient, db: Session, item_velo: Item, item_tente: Item, bob: User, carol: User
) -> None:
    _ajouter(
        db,
        _reservation(item_velo, bob, dans(1), dans(3), "active"),
        _reservation(item_tente, carol, dans(2), dans(4), "active"),
    )

    response = client_alice.get("/reservations", params={"role": "preteur"})

    assert [(p["item"]["titre"], p["borrower"]) for p in response.json()] == [
        ("Vélo de ville", {"display_name": "Bob"}),
        ("Tente 2 places", {"display_name": "Carol"}),
    ]
    assert "@" not in response.text


def test_me_ac_02_2_seul_un_pret_actif_en_retard_est_a_cloturer(
    client_alice: TestClient, db: Session, item_velo: Item, item_tente: Item, bob: User
) -> None:
    _ajouter(
        db,
        _reservation(item_tente, bob, dans(-5), dans(-1), "terminee"),
        _reservation(item_velo, bob, dans(-4), dans(-1), "active"),
        _reservation(item_velo, bob, dans(-1), dans(0), "active"),
        _reservation(item_velo, bob, dans(0), dans(1), "active"),
    )

    prets = _lister(client_alice, "preteur")

    assert [p["a_cloturer"] for p in prets] == [False, True, False, False]


@pytest.mark.parametrize("statut", ["terminee", "annulee"])
def test_me_ac_02_3_nouvel_etat_relu_dans_mes_prets(
    client_alice: TestClient, db: Session, reservation_active: Reservation, statut: str
) -> None:
    reservation_active.date_fin = dans(2)   # en cours : on peut encore l'annuler, et déjà le clôturer
    db.flush()

    client_alice.patch(f"/reservations/{reservation_active.id}", json={"statut": statut})

    assert [(p["statut"], p["a_cloturer"]) for p in _lister(client_alice, "preteur")] == [(statut, False)]


def test_me_ac_02_4_les_prets_des_autres_sont_absents(
    client_bob: TestClient, client_carol: TestClient, reservation_active: Reservation,
    item_de_carol: Item,
) -> None:
    assert _lister(client_bob, "preteur") == []   # emprunteur de cette réservation, pas prêteur
    assert _lister(client_carol, "preteur") == []


def test_role_inconnu_renvoie_422(client_bob: TestClient) -> None:
    assert client_bob.get("/reservations", params={"role": "admin"}).status_code == 422


def test_mes_reservations_ne_font_pas_une_requete_par_ligne(
    client_bob: TestClient, client_alice: TestClient, db: Session, item_velo: Item,
    item_de_carol: Item, bob: User, carol: User,
    compter_requetes: Callable[[Callable[[], Any]], int],
) -> None:
    dave = User(email="dave@esiee.fr", display_name="Dave", password_hash="x")
    db.add(dave)
    db.flush()
    _ajouter(db, _reservation(item_velo, bob, dans(1), dans(2), "active"))
    appels = (lambda: _lister(client_bob, "emprunteur"), lambda: _lister(client_alice, "preteur"))
    pour_une = [compter_requetes(appel) for appel in appels]
    _ajouter(
        db,
        _reservation(item_de_carol, bob, dans(1), dans(2), "active"),
        _reservation(item_velo, carol, dans(3), dans(4), "active"),
        _reservation(item_velo, dave, dans(5), dans(6), "active"),
    )

    assert [len(appel()) for appel in appels] == [2, 3]
    assert [compter_requetes(appel) for appel in appels] == pour_une
