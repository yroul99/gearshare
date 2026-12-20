"""Textes libres saisis par un utilisateur."""

from typing import Annotated

from pydantic import AfterValidator


def _enregistrable(valeur: str) -> str:
    """PostgreSQL refuse le caractère NUL, et un surrogate isolé n'existe pas en UTF-8 : sans ce contrôle,
    les deux provoquent une erreur 500 au moment d'écrire en base."""
    if "\x00" in valeur or any("\ud800" <= c <= "\udfff" for c in valeur):
        raise ValueError("le texte contient un caractère non autorisé")
    return valeur


Texte = Annotated[str, AfterValidator(_enregistrable)]
