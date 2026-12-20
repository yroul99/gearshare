"""Le calendrier d'une annonce, calculé côté serveur : aucun JavaScript."""

from calendar import Calendar
from dataclasses import dataclass
from datetime import date

from app.affichage import MOIS

NOMBRE_DE_MOIS = 3


@dataclass(frozen=True)
class Jour:
    numero: int
    etat: str   # « passe », « pris » ou « libre »


@dataclass(frozen=True)
class Mois:
    titre: str
    semaines: list[list[Jour | None]]   # None : case vide, le jour appartient à un autre mois


def prochains_mois(creneaux: list[dict[str, str]], aujourd_hui: date) -> list[Mois]:
    occupes = [
        (date.fromisoformat(c["date_debut"]), date.fromisoformat(c["date_fin"])) for c in creneaux
    ]

    def etat(jour: date) -> str:
        if jour < aujourd_hui:
            return "passe"
        # Comme à la réservation : le jour de fin est libre, quelqu'un d'autre peut commencer ce jour-là.
        return "pris" if any(debut <= jour < fin for debut, fin in occupes) else "libre"

    mois = []
    for decalage in range(NOMBRE_DE_MOIS):
        annees, index = divmod(aujourd_hui.month - 1 + decalage, 12)
        annee = aujourd_hui.year + annees
        semaines = [
            [Jour(jour.day, etat(jour)) if jour.month == index + 1 else None for jour in semaine]
            for semaine in Calendar().monthdatescalendar(annee, index + 1)
        ]
        mois.append(Mois(f"{MOIS[index]} {annee}", semaines))
    return mois
