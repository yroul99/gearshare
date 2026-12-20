"""Recherche de matériel (fiche docs/features/recherche/fiche.md)."""

from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import Item, Reservation, User
from tests.dates import creneau, dans


@pytest.fixture
def item_tente(db: Session, alice: User) -> Item:
    item = Item(owner_id=alice.id, titre="Tente", description="Deux places", tarif_jour=12)
    db.add(item)
    db.flush()
    return item


def _titres(client: TestClient, **params: Any) -> set[str]:
    response = client.get("/items", params=params)
    assert response.status_code == 200, response.text
    return {item["titre"] for item in response.json()}


# --- US-01 : libre aux dates voulues ------------------------------------------------


def test_rech_ac_01_1_materiel_reserve_sur_ces_dates_absent(
    client: TestClient, reservation_a_venir: Reservation, item_tente: Item
) -> None:
    assert _titres(client, **creneau(11, 13)) == {"Tente"}


def test_rech_ac_01_2_reservation_jointive_n_empeche_pas(
    client: TestClient, reservation_a_venir: Reservation
) -> None:
    assert _titres(client, **creneau(14, 17)) == {"Vélo de ville"}


@pytest.mark.parametrize("statut", ["annulee", "terminee"])
def test_rech_ac_01_3_reservation_annulee_ou_terminee_ignoree(
    client: TestClient, db: Session, reservation_a_venir: Reservation, statut: str
) -> None:
    reservation_a_venir.statut = statut
    db.flush()

    assert _titres(client, **creneau(11, 13)) == {"Vélo de ville"}


def test_rech_ac_01_4_materiel_indisponible_absent(
    client: TestClient, db: Session, item_velo: Item, item_tente: Item
) -> None:
    item_velo.disponible = False
    db.flush()

    assert _titres(client, **creneau(11, 13)) == {"Tente"}


@pytest.mark.parametrize(
    ("params", "type_erreur"),
    [
        (creneau(14, 10), "creneau_inverse"),
        (creneau(10, 10), "creneau_inverse"),
        ({"date_debut": dans(10).isoformat()}, "creneau_incomplet"),
        ({"date_fin": dans(10).isoformat()}, "creneau_incomplet"),
        (creneau(-1, 3), "creneau_passe"),
    ],
    ids=["inverse", "egales", "sans-fin", "sans-debut", "passe"],
)
def test_rech_ac_01_5_creneau_invalide_refuse_avec_son_type(
    client: TestClient, params: dict[str, str], type_erreur: str
) -> None:
    response = client.get("/items", params=params)

    assert response.status_code == 422
    assert [erreur["type"] for erreur in response.json()["detail"]] == [type_erreur]


# Les cas de docs/cas-tests-chevauchement.md, autour d'une réservation de J+10 à J+14.
@pytest.mark.parametrize(
    ("debut", "fin", "libre"),
    [
        (6, 9, True), (15, 17, True), (8, 12, False), (12, 17, False),
        (8, 19, False), (11, 13, False), (14, 17, True), (6, 10, True), (10, 14, False),
    ],
    ids=["avant", "apres", "debut", "fin", "englobant", "inclus", "jointif-apres", "jointif-avant",
         "identique"],
)
def test_rech_trouve_si_et_seulement_si_reservable(
    client_carol: TestClient, reservation_a_venir: Reservation, debut: int, fin: int, libre: bool
) -> None:
    trouves = _titres(client_carol, **creneau(debut, fin))
    reservation = client_carol.post(
        "/reservations", json={"item_id": reservation_a_venir.item_id, **creneau(debut, fin)}
    )

    assert trouves == ({"Vélo de ville"} if libre else set())
    assert reservation.status_code == (201 if libre else 409)


def test_rech_sans_dates_montre_tout_le_catalogue(
    client: TestClient, db: Session, reservation_a_venir: Reservation, item_tente: Item
) -> None:
    item_tente.disponible = False
    db.flush()

    assert _titres(client) == {"Vélo de ville", "Tente"}


# --- US-02 : par mot et par tarif -----------------------------------------------------


def test_rech_ac_02_1_mot_du_titre_sans_tenir_compte_de_la_casse(
    client: TestClient, item_velo: Item, item_tente: Item
) -> None:
    assert _titres(client, q="VÉLO") == {"Vélo de ville"}


def test_rech_ac_02_2_mot_present_seulement_dans_la_description(
    client: TestClient, item_velo: Item, item_tente: Item
) -> None:
    assert _titres(client, q="deux places") == {"Tente"}


def test_rech_tous_les_mots_sont_exiges_dans_n_importe_quel_ordre(
    client: TestClient, item_velo: Item, item_tente: Item
) -> None:
    assert _titres(client, q="ville vélo") == {"Vélo de ville"}
    assert _titres(client, q="vélo tente") == set()


@pytest.mark.parametrize(
    ("tarif_max", "titres"), [("10", {"Vélo de ville"}), ("12", {"Vélo de ville", "Tente"})]
)
def test_rech_ac_02_3_tarif_maximum_inclus(
    client: TestClient, item_velo: Item, item_tente: Item, tarif_max: str, titres: set[str]
) -> None:
    assert _titres(client, tarif_max=tarif_max) == titres


@pytest.mark.parametrize("caractere", ["%", "_", "/", "\\"])
def test_rech_ac_02_4_caracteres_speciaux_cherches_tels_quels(
    client: TestClient, db: Session, item_velo: Item, alice: User, caractere: str
) -> None:
    titre = f"Lot 50{caractere}a"
    db.add(Item(owner_id=alice.id, titre=titre, tarif_jour=5))
    db.flush()

    assert _titres(client, q=caractere) == {titre}


@pytest.mark.parametrize("tarif_max", ["0", "-3"])
def test_rech_ac_02_5_tarif_maximum_nul_ou_negatif_refuse(client: TestClient, tarif_max: str) -> None:
    response = client.get("/items", params={"tarif_max": tarif_max})

    assert response.status_code == 422
    assert [erreur["loc"][-1] for erreur in response.json()["detail"]] == ["tarif_max"]


@pytest.mark.parametrize("adresse", ["/items", "/items/search"])
def test_rech_caractere_nul_renvoie_422(client: TestClient, adresse: str) -> None:
    assert client.get(adresse, params={"q": "a\x00b"}).status_code == 422


def test_rech_proprietaire_trop_grand_pour_la_base_renvoie_422(client: TestClient) -> None:
    assert client.get("/items", params={"owner_id": 2**63}).status_code == 422


def test_rech_filtres_combines(
    client: TestClient, db: Session, reservation_a_venir: Reservation, item_tente: Item, alice: User
) -> None:
    db.add(Item(owner_id=alice.id, titre="Tente de luxe", tarif_jour=40))
    db.flush()

    assert _titres(client, q="tente", tarif_max=20, **creneau(11, 13)) == {"Tente"}


# --- US-03 : parcourir tous les résultats ------------------------------------------------


def test_rech_ac_03_1_pages_sans_doublon_avec_filtres_et_total(
    client: TestClient, db: Session, item_velo: Item, alice: User
) -> None:
    db.add_all([Item(owner_id=alice.id, titre=f"Tente {n}", tarif_jour=5) for n in range(5)])
    db.flush()

    pages = [
        client.get("/items", params={"q": "tente", "limit": 2, "skip": skip}) for skip in (0, 2, 4)
    ]

    titres = [item["titre"] for page in pages for item in page.json()]
    assert titres == [f"Tente {n}" for n in (4, 3, 2, 1, 0)]
    assert [page.headers["X-Total-Count"] for page in pages] == ["5", "5", "5"]


def test_rech_total_tient_compte_des_dates(
    client: TestClient, reservation_a_venir: Reservation, item_tente: Item
) -> None:
    assert client.get("/items").headers["X-Total-Count"] == "2"
    assert client.get("/items", params=creneau(11, 13)).headers["X-Total-Count"] == "1"


def test_rech_ac_03_2_aucun_resultat_total_zero(client: TestClient, item_velo: Item) -> None:
    response = client.get("/items", params={"q": "introuvable"})

    assert (response.json(), response.headers["X-Total-Count"]) == ([], "0")


def test_rech_ac_03_3_page_au_dela_de_la_fin_vide_sans_erreur(
    client: TestClient, item_velo: Item
) -> None:
    response = client.get("/items", params={"skip": 1000})

    assert response.status_code == 200
    assert (response.json(), response.headers["X-Total-Count"]) == ([], "1")
