"""Le calendrier d'une annonce, calculé côté serveur : aucun JavaScript."""

from calendar import Calendar
from dataclasses import dataclass
from datetime import date

from app.affichage import MOIS

NOMBRE_DE_MOIS = 3
Creneau = tuple[date, date]   # le jour de fin n'est pas compris : il est libre


@dataclass(frozen=True)
class Jour:
    numero: int
    etat: str   # « passe », « pris », « choisi » ou « libre »
    aujourd_hui: bool = False


@dataclass(frozen=True)
class Mois:
    titre: str
    semaines: list[list[Jour | None]]   # None : case vide, le jour appartient à un autre mois


def occupes(creneaux: list[dict[str, str]]) -> list[Creneau]:
    return [(date.fromisoformat(c["date_debut"]), date.fromisoformat(c["date_fin"])) for c in creneaux]


def est_libre(pris: list[Creneau], voulu: Creneau) -> bool:
    """La même règle que l'API, pour prévenir avant l'envoi. C'est l'API qui décide."""
    return not any(debut < voulu[1] and fin > voulu[0] for debut, fin in pris)


def prochains_mois(pris: list[Creneau], aujourd_hui: date, choisi: Creneau | None = None) -> list[Mois]:
    def etat(jour: date) -> str:
        if jour < aujourd_hui:
            return "passe"
        if any(debut <= jour < fin for debut, fin in pris):
            return "pris"
        return "choisi" if choisi and choisi[0] <= jour < choisi[1] else "libre"

    mois = []
    for decalage in range(NOMBRE_DE_MOIS):
        annees, index = divmod(aujourd_hui.month - 1 + decalage, 12)
        annee = aujourd_hui.year + annees
        semaines = [
            [
                Jour(jour.day, etat(jour), jour == aujourd_hui) if jour.month == index + 1 else None
                for jour in semaine
            ]
            for semaine in Calendar().monthdatescalendar(annee, index + 1)
        ]
        mois.append(Mois(f"{MOIS[index]} {annee}", semaines))
    return mois
