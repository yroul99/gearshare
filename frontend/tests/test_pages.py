from typing import Any

import pytest
from fastapi.testclient import TestClient

from tests.conftest import VELO, FausseApi

JETON = {"access_token": "jeton", "token_type": "bearer", "expires_in": 60}
FORMULAIRE = 'action="/items/7/reservations"'


def _reservation(**champs: Any) -> dict[str, Any]:
    return {
        "id": 3, "item_id": 7, "item": VELO, "borrower": {"id": 2, "display_name": "Bob"},
        "date_debut": "2027-01-10", "date_fin": "2027-01-15", "statut": "active",
        "a_cloturer": False, "avis_depose": False, **champs,
    }


# --- Catalogue ----------------------------------------------------------------


def test_catalogue_affiche_prix_et_note_a_la_francaise(visiteur: TestClient) -> None:
    page = visiteur.get("/items").text

    assert "8,50\u00a0€" in page
    assert "4,5 / 5 (2 avis)" in page


def test_recherche_transmet_les_dates_a_l_annonce(visiteur: TestClient, api: FausseApi) -> None:
    page = visiteur.get("/items?date_debut=2027-01-10&date_fin=2027-01-15&tarif_max=8,50").text

    assert api.recues[0].url.params["tarif_max"] == "8.50"
    assert 'href="/items/7?date_debut=2027-01-10&amp;date_fin=2027-01-15"' in page


def test_recherche_refusee_garde_la_saisie_et_explique(visiteur: TestClient, api: FausseApi) -> None:
    erreur = {"type": "creneau_passe", "loc": ["query"], "msg": "technique"}
    api.prevoir("GET", "/items", {"detail": [erreur]}, code=422)

    reponse = visiteur.get("/items", params={"q": 'vélo "bleu"', "date_debut": "2020-01-01"})

    assert reponse.status_code == 422
    assert "La date de début est déjà passée." in reponse.text
    assert 'value="vélo &#34;bleu&#34;"' in reponse.text
    assert "technique" not in reponse.text


@pytest.mark.parametrize("page", ["0", "2", "abc", "-1", "9999999"])
def test_page_inexistante_propose_la_premiere(visiteur: TestClient, page: str) -> None:
    reponse = visiteur.get("/items", params={"page": page})

    assert reponse.status_code == 404
    assert "Revenir à la première page" in reponse.text


@pytest.mark.parametrize("fin", ["1893542400", "9999-12-31T00:00:00-23:59"])
def test_date_inhabituelle_acceptee_par_l_api_ne_casse_pas_la_page(visiteur: TestClient, fin: str) -> None:
    reponse = visiteur.get("/items", params={"date_debut": "1893456000", "date_fin": fin})

    assert reponse.status_code == 200


# --- Annonce --------------------------------------------------------------------


def test_annonce_montre_le_calendrier(visiteur: TestClient, api: FausseApi) -> None:
    api.prevoir("GET", "/items/7/creneaux", [{"date_debut": "2020-01-01", "date_fin": "2099-01-01"}])

    page = visiteur.get("/items/7").text

    assert "Du 1\u00a0janv.\u00a02020 au 1\u00a0janv.\u00a02099" in page
    assert '<td class="pris">' in page
    assert '<td class="libre">' not in page


def test_formulaire_de_reservation_pour_l_emprunteur(bob: TestClient) -> None:
    assert FORMULAIRE in bob.get("/items/7").text


def test_pas_de_formulaire_de_reservation_pour_le_preteur(alice: TestClient) -> None:
    page = alice.get("/items/7").text

    assert FORMULAIRE not in page
    assert 'href="/items/7/modifier"' in page


def test_visiteur_invite_a_se_connecter_sans_perdre_ses_dates(visiteur: TestClient) -> None:
    page = visiteur.get("/items/7?date_debut=2027-01-10&date_fin=2027-01-15").text

    assert FORMULAIRE not in page
    assert "suivant=/items/7%3Fdate_debut%3D2027-01-10%26date_fin%3D2027-01-15" in page


def test_contenu_des_annonces_echappe(visiteur: TestClient, api: FausseApi) -> None:
    api.prevoir("GET", "/items/7", {**VELO, "titre": "<script>x</script>", "description": "<b>y</b>"})

    page = visiteur.get("/items/7").text

    assert "<script>" not in page
    assert "<b>y" not in page


# --- Connexion requise ------------------------------------------------------------


def test_front_ac_03_1_proposer_un_objet_demande_d_abord_la_connexion(
    visiteur: TestClient, api: FausseApi
) -> None:
    api.prevoir("GET", "/auth/me", {"detail": "Non authentifié"}, code=401)

    reponse = visiteur.get("/items/new")

    assert reponse.status_code == 303
    assert reponse.headers["location"] == "/connexion?suivant=%2Fitems%2Fnew"

    api.prevoir("POST", "/auth/login", JETON)
    reponse = visiteur.post(
        "/connexion", data={"email": "bob@example.com", "password": "x", "suivant": "/items/new"}
    )
    assert reponse.headers["location"] == "/items/new"


def test_creer_un_compte_ne_fait_pas_oublier_la_page_voulue(visiteur: TestClient, api: FausseApi) -> None:
    api.prevoir("POST", "/auth/register", {"id": 2}, code=201)

    assert 'href="/inscription?suivant=%2Fitems%2Fnew"' in visiteur.get("/connexion?suivant=/items/new").text
    assert 'name="suivant" value="/items/new"' in visiteur.get("/inscription?suivant=/items/new").text
    reponse = visiteur.post("/inscription", data={
        "email": "bob@example.com", "password": "x", "display_name": "Bob", "suivant": "/items/new",
    })
    assert reponse.headers["location"] == "/connexion?inscription=ok&suivant=%2Fitems%2Fnew"


def test_session_expiree_garde_les_dates_mais_pas_le_message_de_succes(
    bob: TestClient, api: FausseApi
) -> None:
    api.prevoir("GET", "/auth/me", {"detail": "Jeton expiré"}, code=401)

    reponse = bob.get("/items/7?reservation=ok&date_debut=2027-01-10")

    assert reponse.headers["location"] == "/connexion?suivant=%2Fitems%2F7%3Fdate_debut%3D2027-01-10"


@pytest.mark.parametrize("suivant", ["https://pirate.example", "//pirate.example", "/\\pirate.example"])
def test_connexion_ne_redirige_jamais_hors_du_site(
    visiteur: TestClient, api: FausseApi, suivant: str
) -> None:
    api.prevoir("POST", "/auth/login", JETON)

    reponse = visiteur.post(
        "/connexion", data={"email": "bob@example.com", "password": "x", "suivant": suivant}
    )

    assert reponse.status_code == 303
    assert "pirate" not in reponse.headers["location"]


# --- Mon espace --------------------------------------------------------------------


def test_a_cloturer_signale_au_preteur_seulement(alice: TestClient, api: FausseApi) -> None:
    api.prevoir("GET", "/reservations", [_reservation(a_cloturer=True)])

    assert "À clôturer" in alice.get("/mon-espace/prets").text
    assert "À clôturer" not in alice.get("/mon-espace").text


def test_laisser_un_avis_propose_seulement_s_il_manque(bob: TestClient, api: FausseApi) -> None:
    api.prevoir("GET", "/reservations", [_reservation(statut="terminee")])
    assert 'href="/items/7#avis-3"' in bob.get("/mon-espace").text

    api.prevoir("GET", "/reservations", [_reservation(statut="terminee", avis_depose=True)])
    assert "#avis-3" not in bob.get("/mon-espace").text


def test_api_injoignable_affiche_une_page_et_pas_une_erreur_technique(
    visiteur: TestClient, api: FausseApi
) -> None:
    api.prevoir("GET", "/items/7", {"detail": "x"}, code=503)

    reponse = visiteur.get("/items/7")

    assert reponse.status_code == 503
    assert "momentanément indisponible" in reponse.text
