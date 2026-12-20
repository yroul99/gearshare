from datetime import date

import pytest

from app.affichage import duree_et_total, euros, jour
from app.calendrier import Creneau, est_libre, marques, occupes, prochains_mois


def _etats(
    creneaux: list[dict[str, str]], aujourd_hui: date, choisi: Creneau | None = None
) -> dict[tuple[str, int], str]:
    return {
        (mois.titre, case.numero): case.etat
        for mois in prochains_mois(occupes(creneaux), aujourd_hui, choisi)
        for semaine in mois.semaines
        for case in semaine
        if case
    }


def test_front_ac_01_1_calendrier_jours_pris_et_jour_de_fin_libre() -> None:
    creneaux = [{"date_debut": "2027-01-10", "date_fin": "2027-01-15"}]

    etats = _etats(creneaux, date(2027, 1, 5))

    pris = [numero for (mois, numero), etat in etats.items() if etat == "pris"]
    assert pris == [10, 11, 12, 13, 14]
    assert etats["janvier 2027", 15] == "libre"


def test_calendrier_distingue_hier_et_aujourd_hui() -> None:
    etats = _etats([], date(2027, 1, 5))

    assert etats["janvier 2027", 4] == "passe"
    assert etats["janvier 2027", 5] == "libre"


def test_front_ac_01_4_calendrier_montre_aujourd_hui_et_les_dates_choisies() -> None:
    choisi = (date(2027, 1, 12), date(2027, 1, 16))
    pris = [{"date_debut": "2027-01-10", "date_fin": "2027-01-13"}]

    etats = _etats(pris, date(2027, 1, 5), choisi)
    cases = [case for semaine in prochains_mois([], date(2027, 1, 5))[0].semaines for case in semaine if case]

    assert [etats["janvier 2027", numero] for numero in range(11, 17)] == [
        "pris", "pris", "choisi", "choisi", "choisi", "libre",
    ]
    assert [case.numero for case in cases if case.aujourd_hui] == [5]


def test_calendrier_commence_aux_dates_choisies_si_elles_sont_loin() -> None:
    aujourd_hui = date(2027, 1, 5)

    proche = prochains_mois([], aujourd_hui, (date(2027, 3, 1), date(2027, 3, 2)))
    loin = prochains_mois([], aujourd_hui, (date(2027, 4, 1), date(2027, 4, 2)))

    assert proche[0].titre == "janvier 2027"
    assert loin[0].titre == "avril 2027"
    assert marques(loin) == {"libre", "choisi"}


def test_calendrier_supporte_la_derniere_annee_possible() -> None:
    choisi = (date(9999, 12, 1), date(9999, 12, 31))

    assert len(prochains_mois([], date(2027, 1, 5), choisi)) == 3


@pytest.mark.parametrize(
    ("debut", "fin", "libre"),
    [(8, 10, True), (15, 17, True), (8, 11, False), (14, 16, False), (11, 12, False), (8, 20, False)],
)
def test_creneau_libre_selon_la_meme_regle_que_l_api(debut: int, fin: int, libre: bool) -> None:
    pris = occupes([{"date_debut": "2027-01-10", "date_fin": "2027-01-15"}])

    assert est_libre(pris, (date(2027, 1, debut), date(2027, 1, fin))) is libre


def test_calendrier_passe_a_l_annee_suivante() -> None:
    mois = prochains_mois([], date(2026, 11, 30))

    assert [m.titre for m in mois] == ["novembre 2026", "décembre 2026", "janvier 2027"]


def test_calendrier_semaines_du_lundi_au_dimanche() -> None:
    premiere = prochains_mois([], date(2027, 1, 5))[0].semaines[0]

    # Le 1er janvier 2027 est un vendredi.
    assert [case.numero if case else None for case in premiere] == [None, None, None, None, 1, 2, 3]


@pytest.mark.parametrize(
    ("valeur", "attendu"),
    [
        ("2027-01-12", "12 janv. 2027"),
        ("2027-08-01", "1 août 2027"),
    ],
)
def test_front_ac_01_2_dates_a_la_francaise(valeur: str, attendu: str) -> None:
    assert jour(valeur).replace("\u00a0", " ") == attendu


@pytest.mark.parametrize(
    ("instant", "attendu"),
    [("2026-12-20T23:30:00Z", "21 déc. 2026"), ("2026-07-14T22:30:00+00:00", "15 juil. 2026")],
)
def test_front_ac_01_3_instant_affiche_a_l_heure_de_paris(instant: str, attendu: str) -> None:
    """En hiver puis en été. L'heure de Paris vient de la variable TZ, dans docker-compose.yml."""
    assert jour(instant).replace("\u00a0", " ") == attendu


@pytest.mark.parametrize(
    ("valeur", "attendu"),
    [("8.00", "8 €"), ("8.50", "8,50 €"), ("0.01", "0,01 €"), ("1234.50", "1 234,50 €"), ("100.00", "100 €")],
)
def test_front_ac_01_2_prix_a_la_francaise(valeur: str, attendu: str) -> None:
    assert euros(valeur).replace("\u00a0", " ") == attendu


@pytest.mark.parametrize(
    ("debut", "fin", "attendu"),
    [
        ("2026-12-24", "2026-12-28", "4 jours, 34 €"),
        ("2026-12-31", "2027-01-01", "1 jour, 8,50 €"),
    ],
)
def test_front_ac_01_5_total_sans_le_jour_de_retour(debut: str, fin: str, attendu: str) -> None:
    assert duree_et_total("8.50", debut, fin).replace("\u00a0", " ") == attendu
