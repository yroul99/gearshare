from datetime import date

import pytest

from app.affichage import euros, jour
from app.calendrier import prochains_mois


def _etats(creneaux: list[dict[str, str]], aujourd_hui: date) -> dict[tuple[str, int], str]:
    return {
        (mois.titre, case.numero): case.etat
        for mois in prochains_mois(creneaux, aujourd_hui)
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
