from typing import Any

import pytest
from fastapi.testclient import TestClient

from tests.conftest import VELO, FausseApi

JETON = {"access_token": "jeton", "token_type": "bearer", "expires_in": 60}
FORMULAIRE = 'action="/items/7/reservations"'
DATES = "date_debut=2099-01-10&date_fin=2099-01-14"


def _reservation(**champs: Any) -> dict[str, Any]:
    return {
        "id": 3, "item_id": 7, "item": VELO, "borrower": {"id": 2, "display_name": "Bob"},
        "date_debut": "2099-01-10", "date_fin": "2099-01-14", "statut": "active",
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


def test_recherche_datee_affiche_le_total_de_chaque_objet(visiteur: TestClient) -> None:
    assert "4 jours, 34\u00a0€" in visiteur.get(f"/items?{DATES}").text
    assert "jours," not in visiteur.get("/items").text


def test_recherche_sans_resultat_conseille_selon_les_filtres(visiteur: TestClient, api: FausseApi) -> None:
    api.prevoir("GET", "/items", [], entetes={"X-Total-Count": "0"})

    assert "Essayez un mot plus général." in visiteur.get("/items?q=avion").text
    assert "Essayez d&#39;autres dates ou un tarif plus élevé." in (
        visiteur.get(f"/items?{DATES}&tarif_max=1").text
    )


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
    assert '<td class="pris aujourdhui">' in page
    assert '<td class="libre' not in page


def test_formulaire_de_reservation_pour_l_emprunteur(bob: TestClient) -> None:
    assert FORMULAIRE in bob.get("/items/7").text


def test_pas_de_formulaire_de_reservation_pour_le_preteur(alice: TestClient) -> None:
    page = alice.get("/items/7").text

    assert FORMULAIRE not in page
    assert 'href="/items/7/modifier"' in page


def test_visiteur_invite_a_se_connecter_sans_perdre_ses_dates(visiteur: TestClient) -> None:
    page = visiteur.get(f"/items/7?{DATES}").text

    assert FORMULAIRE not in page
    assert "suivant=/items/7%3Fdate_debut%3D2099-01-10%26date_fin%3D2099-01-14" in page


def test_front_ac_01_5_total_connu_avant_de_reserver(bob: TestClient) -> None:
    page = bob.get(f"/items/7?{DATES}").text

    assert "4 jours, 34\u00a0€" in page
    # Sans formmethod="get", « Voir le total » réserverait.
    bouton = page[:page.index(">Voir le total</button>")].rpartition("<button")[2]
    assert 'formmethod="get"' in bouton
    assert "jours," not in bob.get("/items/7").text


def test_dates_choisies_visibles_dans_le_calendrier_meme_lointaines(bob: TestClient, api: FausseApi) -> None:
    api.prevoir("GET", "/items/7/creneaux", [{"date_debut": "2099-02-01", "date_fin": "2099-02-03"}])

    page = bob.get(f"/items/7?{DATES}").text

    assert "Janvier 2099" in page
    assert page.count('<td class="choisi">') == 4
    assert "Vos dates" in page
    assert "Vos dates" not in bob.get("/items/7").text


@pytest.mark.parametrize(
    ("dates", "message"),
    [
        (DATES, "Ce créneau est déjà réservé."),
        ("date_debut=2099-02-10&date_fin=2099-02-10", "La date de fin doit être après la date de début."),
        ("date_debut=2020-02-10&date_fin=2020-02-12", "La date de début est déjà passée."),
    ],
)
def test_dates_impossibles_signalees_avant_l_envoi(
    bob: TestClient, api: FausseApi, dates: str, message: str
) -> None:
    api.prevoir("GET", "/items/7/creneaux", [{"date_debut": "2099-01-13", "date_fin": "2099-01-20"}])

    page = bob.get(f"/items/7?{dates}").text

    assert message in page
    assert 'aria-describedby="refus"' in page
    assert "jours," not in page


def test_refus_de_l_api_affiche_pres_du_formulaire_avec_la_saisie(bob: TestClient, api: FausseApi) -> None:
    """Un refus que seule l'API connaît : la page ne peut pas l'avoir deviné."""
    api.prevoir("POST", "/reservations", {"detail": "Refusé par l'API"}, code=409)

    reponse = bob.post(
        "/items/7/reservations", data={"date_debut": "2099-01-10", "date_fin": "2099-01-14"}
    )

    assert reponse.status_code == 409
    carte = reponse.text[reponse.text.index('id="reserver"'):reponse.text.index('class="suite"')]
    assert "Refusé par l&#39;API." in carte
    assert 'value="2099-01-10"' in carte


@pytest.mark.parametrize("connecte", [True, False])
def test_front_ac_01_6_objet_indisponible_ni_formulaire_ni_calendrier(
    visiteur: TestClient, api: FausseApi, connecte: bool
) -> None:
    api.prevoir("GET", "/items/7", {**VELO, "disponible": False})
    api.prevoir("GET", "/auth/me", {"id": 2, "display_name": "Bob"})
    if connecte:
        visiteur.cookies.set("access_token", "jeton-de-bob")

    page = visiteur.get(f"/items/7?{DATES}").text

    assert "ne propose pas ce matériel en ce moment" in page
    assert FORMULAIRE not in page
    assert "Se connecter pour réserver" not in page
    assert "Jours déjà réservés" not in page
    assert "jours," not in page


def test_reservation_confirmee_avec_ses_dates_et_son_total(bob: TestClient, api: FausseApi) -> None:
    api.prevoir("POST", "/reservations", {"id": 3}, code=201)
    api.prevoir("GET", "/reservations", [_reservation()])

    reponse = bob.post(
        "/items/7/reservations", data={"date_debut": "2099-01-10", "date_fin": "2099-01-14"}
    )
    page = bob.get(reponse.headers["location"]).text

    assert "Votre réservation est enregistrée." in page
    assert "4 jours, 34\u00a0€" in page


def test_confirmation_oubliee_une_fois_le_pret_commence(bob: TestClient, api: FausseApi) -> None:
    api.prevoir("GET", "/reservations", [_reservation(date_debut="2020-01-10")])

    assert "est enregistrée" not in bob.get("/items/7?reservation=3").text


def test_un_visiteur_ne_voit_jamais_de_message_de_succes(visiteur: TestClient) -> None:
    assert "alerte-succes" not in visiteur.get("/items/7?annulation=ok&cloture=ok&avis=ok").text


def test_identifiant_refuse_par_l_api_affiche_une_page(visiteur: TestClient, api: FausseApi) -> None:
    erreur = {"loc": ["path", "item_id"], "msg": "x", "type": "x"}
    api.prevoir("GET", "/items/0", {"detail": [erreur]}, code=422)

    reponse = visiteur.get("/items/0")

    assert reponse.status_code == 422
    assert "adresse n&#39;est pas valide" in reponse.text


@pytest.mark.parametrize("valeur", ["ok", "99", ""])
def test_pas_de_fausse_confirmation(bob: TestClient, api: FausseApi, valeur: str) -> None:
    """Une adresse tapée à la main n'invente pas une réservation."""
    api.prevoir("GET", "/reservations", [_reservation()])

    assert "est enregistrée" not in bob.get(f"/items/7?reservation={valeur}").text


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
    api.prevoir("GET", "/reservations", [_reservation(date_debut="2020-01-10", a_cloturer=True)])

    assert "À clôturer" in alice.get("/mon-espace/prets").text
    assert "À clôturer" not in alice.get("/mon-espace").text


@pytest.mark.parametrize("adresse", ["/mon-espace/prets", "/items/7"])
@pytest.mark.parametrize(
    ("pret", "annuler", "cloturer"),
    [
        ({}, True, False),                                                  # à venir
        ({"date_debut": "2020-01-10"}, True, True),                         # en cours
        ({"date_debut": "2020-01-10", "a_cloturer": True}, False, True),    # fini
        ({"statut": "annulee"}, False, False),
    ],
)
def test_front_ac_03_3_actions_du_preteur_selon_l_etat_du_pret(
    alice: TestClient, api: FausseApi, adresse: str, pret: dict[str, Any], annuler: bool, cloturer: bool
) -> None:
    api.prevoir("GET", "/reservations", [_reservation(**pret)])

    page = alice.get(adresse).text

    assert ("Confirmer l&#39;annulation" in page) is annuler
    assert ("Confirmer la clôture" in page) is cloturer
    assert "Bob" in page


def test_front_ac_03_2_les_consequences_sont_dites_avant_de_confirmer(
    alice: TestClient, api: FausseApi
) -> None:
    api.prevoir("GET", "/reservations", [_reservation()])
    page = alice.get("/mon-espace/prets").text
    assert "Ces dates redeviendront libres. C'est définitif." in page
    assert "<details open" not in page

    api.prevoir("GET", "/reservations", [_reservation(date_debut="2020-01-10")])
    page = alice.get("/mon-espace/prets").text
    assert "aucun avis ne pourra être donné" in page
    assert "Les jours restants redeviendront libres. Bob pourra laisser un avis." in page

    api.prevoir("GET", "/reservations", [
        _reservation(date_debut="2020-01-10", date_fin="2020-01-14", a_cloturer=True)
    ])
    assert "Les jours restants" not in alice.get("/mon-espace/prets").text


def test_l_emprunteur_annule_mais_ne_cloture_jamais(bob: TestClient, api: FausseApi) -> None:
    api.prevoir("GET", "/reservations", [_reservation(date_debut="2020-01-10")])

    page = bob.get("/items/7").text

    assert ">Annuler</summary>" in page
    assert ">Clôturer</summary>" not in page


@pytest.mark.parametrize(
    ("statut", "retour", "adresse", "message"),
    [
        ("annulee", {}, "/items/7?annulation=ok", "est annulée"),
        ("annulee", {"retour": "prets"}, "/mon-espace/prets?annulation=ok", "est annulé"),
        ("terminee", {"retour": "prets"}, "/mon-espace/prets?cloture=ok", "est clôturé"),
    ],
)
def test_front_ac_03_2_annuler_et_cloturer_disent_ce_qui_est_fait(
    alice: TestClient, api: FausseApi, statut: str, retour: dict[str, str], adresse: str, message: str
) -> None:
    api.prevoir("PATCH", "/reservations/3", _reservation(statut=statut))

    reponse = alice.post("/reservations/3", data={"statut": statut, "item_id": "7", **retour})

    assert reponse.headers["location"] == adresse
    assert message in alice.get(adresse).text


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
