"""La règle des dates, commune à la réservation et à la recherche."""

from datetime import date

from pydantic_core import PydanticCustomError


def verifier_creneau(debut: date | None, fin: date | None) -> None:
    """Lève une erreur dont le type dit pourquoi le créneau est refusé. Sans aucune date, rien à vérifier."""
    if debut is None and fin is None:
        return
    if debut is None or fin is None:
        raise PydanticCustomError("creneau_incomplet", "date_debut et date_fin vont ensemble")
    if fin <= debut:
        raise PydanticCustomError("creneau_inverse", "date_fin doit être postérieure à date_debut")
    if debut < date.today():
        raise PydanticCustomError("creneau_passe", "date_debut ne peut pas être dans le passé")
