"""Les dates et les prix tels qu'on les écrit en français."""

from datetime import date, datetime
from decimal import Decimal

MOIS = [
    "janvier", "février", "mars", "avril", "mai", "juin",
    "juillet", "août", "septembre", "octobre", "novembre", "décembre",
]
MOIS_COURTS = [
    "janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc.",
]
INSECABLE = "\u00a0"


def jour(valeur: str) -> str:
    """« 2027-01-12 » → « 12 janv. 2027 ». Un instant est d'abord mis à l'heure locale (celle de Paris)."""
    try:
        quand = datetime.fromisoformat(valeur)
        if quand.tzinfo:
            quand = quand.astimezone()
    except (ValueError, OverflowError):
        return valeur   # l'API accepte aussi « 1893456000 » : on réaffiche ce qui a été saisi
    return INSECABLE.join([str(quand.day), MOIS_COURTS[quand.month - 1], str(quand.year)])


def euros(valeur: str) -> str:
    """« 8.00 » → « 8 € » ; « 1234.50 » → « 1 234,50 € »."""
    montant = Decimal(valeur)
    texte = f"{montant:,.0f}" if montant == montant.to_integral_value() else f"{montant:,.2f}"
    return texte.replace(",", INSECABLE).replace(".", ",") + INSECABLE + "€"


def duree_et_total(tarif_jour: str, debut: date | str, fin: date | str) -> str:
    """« 4 jours, 34 € ». Le jour de retour n'est pas compté : quelqu'un d'autre peut emprunter ce jour-là."""
    jours = (date.fromisoformat(str(fin)) - date.fromisoformat(str(debut))).days
    return f"{jours} jour{'s' if jours > 1 else ''}, {euros(str(Decimal(tarif_jour) * jours))}"


def aujourdhui() -> str:
    return date.today().isoformat()
