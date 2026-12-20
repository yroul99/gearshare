"""Données de démonstration : `docker compose exec backend python -m app.demo`.

Les prêts passés sont écrits directement en base : l'API refuse, à raison, de réserver dans le passé."""

import secrets
from datetime import UTC, date, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.db.session import SessionLocal
from app.models import Avis, Item, Reservation, User

COMPTES = {"Camille": "camille@example.com", "Nour": "nour@example.com", "Théo": "theo@example.com"}

# prêteur, titre, tarif, disponible, description
ANNONCES = [
    ("Théo", "Perceuse sans fil 18 V", "6", True,
     "Deux batteries, chargeur et coffret de forets bois, métal et béton."),
    ("Nour", "Machine à coudre", "7.50", False,
     "Idéale pour des ourlets ou un costume. Bientôt de retour."),
    ("Camille", "Guitare folk", "5", True, "Cordes changées en novembre. Housse, capodastre et accordeur."),
    ("Nour", "Vidéoprojecteur Full HD", "12", True,
     "3 000 lumens, entrée HDMI, câble de 5 mètres. Parfait pour une soutenance ou une soirée film."),
    ("Théo", "Raquettes de badminton (lot de 4)", "3", True, "Avec un tube de volants et un filet portable."),
    ("Camille", "Sac à dos de randonnée 60 L", "4.50", True,
     "Dos réglable, housse de pluie intégrée. Déjà fait le GR 20, encore prêt à repartir."),
    ("Théo", "Appareil photo hybride", "15", True,
     "Objectif 16-50 mm, deux batteries, carte de 64 Go. Je montre les réglages à la remise."),
    ("Nour", "Tente 3 places", "8", True, "Montage en cinq minutes, double toit, 2,9 kg. Avec sardines."),
    ("Camille", "Vélo de ville", "8.50", True,
     "Taille M, sept vitesses, antivol en U et éclairage fournis.\nÀ récupérer près du RER A, Noisy-Champs."),
]

# emprunteur, titre, début et fin en jours depuis aujourd'hui, statut, note, commentaire
PRETS = [
    ("Nour", "Vélo de ville", -40, -36, "terminee", 4, "Très bon vélo, la selle est un peu dure."),
    ("Théo", "Vélo de ville", -20, -17, "terminee", 5, "Impeccable, et Camille est très arrangeante."),
    ("Nour", "Vélo de ville", 4, 8, "active", None, None),
    ("Théo", "Vélo de ville", 12, 15, "active", None, None),
    ("Théo", "Tente 3 places", -60, -57, "terminee", 5, "Restée au sec malgré un orage."),
    ("Camille", "Tente 3 places", -5, -1, "active", None, None),
    ("Camille", "Appareil photo hybride", -15, -12, "terminee", None, None),
    ("Camille", "Appareil photo hybride", 6, 9, "active", None, None),
    ("Camille", "Vidéoprojecteur Full HD", -9, -8, "annulee", None, None),
    ("Théo", "Vidéoprojecteur Full HD", -30, -29, "terminee", 3, "Belle image, mais ventilateur bruyant."),
]


class DemoImpossible(Exception):
    pass


def peupler(db: Session) -> str:
    """Crée les données si elles n'existent pas encore. Renvoie un mot de passe neuf, commun aux comptes."""
    mot_de_passe = secrets.token_urlsafe(12)
    existants = list(db.scalars(select(User).where(User.email.in_(COMPTES.values()))))
    if 0 < len(existants) < len(COMPTES):
        pris = ", ".join(compte.email for compte in existants)
        raise DemoImpossible(f"{pris} : déjà utilisé par un autre compte. Rien n'a été modifié.")
    for compte in existants:
        compte.password_hash = hash_password(mot_de_passe)
    if existants:
        db.flush()
        return mot_de_passe

    comptes = {
        nom: User(email=email, display_name=nom, password_hash=hash_password(mot_de_passe))
        for nom, email in COMPTES.items()
    }
    db.add_all(comptes.values())
    db.flush()   # sinon SQLAlchemy regroupe les annonces par prêteur
    annonces = {
        titre: Item(
            owner=comptes[preteur], titre=titre, tarif_jour=tarif, disponible=disponible, description=texte
        )
        for preteur, titre, tarif, disponible, texte in ANNONCES
    }
    db.add_all(annonces.values())
    for emprunteur, titre, debut, fin, statut, note, commentaire in PRETS:
        pret = Reservation(
            item=annonces[titre],
            borrower=comptes[emprunteur],
            date_debut=date.today() + timedelta(debut),
            date_fin=date.today() + timedelta(fin),
            statut=statut,
        )
        db.add(pret)
        if note:
            publie_le = datetime.now(UTC) + timedelta(fin)
            db.add(Avis(reservation=pret, note=note, commentaire=commentaire, created_at=publie_le))
    db.flush()
    return mot_de_passe


if __name__ == "__main__":
    try:
        with SessionLocal.begin() as session:
            nouveau = peupler(session)
    except DemoImpossible as exc:
        raise SystemExit(str(exc)) from None
    print("Comptes :", ", ".join(COMPTES.values()))
    print("Mot de passe, commun aux trois :", nouveau)
