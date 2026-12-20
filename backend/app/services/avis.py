from app.core.exceptions import AccesRefuse, ConflitAvis, RessourceIntrouvable
from app.models.avis import Avis
from app.repositories.avis import AvisRepository
from app.repositories.item import ItemRepository
from app.repositories.reservation import ReservationRepository


class AvisService:
    def __init__(
        self, avis: AvisRepository, reservations: ReservationRepository, items: ItemRepository
    ) -> None:
        self.avis = avis
        self.reservations = reservations
        self.items = items

    def noter(
        self, reservation_id: int, *, note: int, commentaire: str | None, current_user_id: int
    ) -> Avis:
        reservation = self.reservations.get(reservation_id)
        if reservation is None:
            raise RessourceIntrouvable(f"Réservation {reservation_id} introuvable")
        if reservation.borrower_id != current_user_id:
            raise AccesRefuse("Seul l'emprunteur peut donner son avis sur ce prêt")
        if reservation.statut != "terminee":
            raise ConflitAvis("Ce prêt n'est pas terminé : il ne peut pas encore être noté")
        if self.avis.existe_pour(reservation_id):
            raise ConflitAvis("Vous avez déjà donné votre avis sur ce prêt")
        # Par l'identifiant, jamais Avis(reservation=...) : à cause de `delete-orphan`, affecter la
        # relation remplacerait un avis existant au lieu de se heurter à la contrainte d'unicité.
        return self.avis.add(Avis(reservation_id=reservation_id, note=note, commentaire=commentaire))

    def list_avis(self, item_id: int, *, skip: int = 0, limit: int = 20) -> list[Avis]:
        if self.items.get(item_id) is None:
            raise RessourceIntrouvable(f"Item {item_id} introuvable")
        return self.avis.list_par_item(item_id, skip=skip, limit=limit)
