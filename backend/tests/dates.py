"""Dates relatives à aujourd'hui : une date écrite en dur finit toujours par être passée."""

from datetime import date, timedelta


def dans(jours: int) -> date:
    return date.today() + timedelta(days=jours)


def creneau(debut: int, fin: int) -> dict[str, str]:
    """Le créneau de J+debut à J+fin, tel qu'on l'envoie à l'API."""
    return {"date_debut": dans(debut).isoformat(), "date_fin": dans(fin).isoformat()}
