from datetime import date
from typing import Literal

from app.core.exceptions import AccesRefuse, ConflitReservation, RessourceIntrouvable
from app.models.reservation import Reservation
from app.repositories.item import ItemRepository
from app.repositories.reservation import ReservationRepository, Role


class ReservationService:
    def __init__(
        self,
        reservations: ReservationRepository,
        items: ItemRepository,
    ) -> None:
        self.reservations = reservations
        self.items = items

    def get(self, reservation_id: int) -> Reservation:
        reservation = self.reservations.get(reservation_id)
        if reservation is None:
            raise RessourceIntrouvable(f"Réservation {reservation_id} introuvable")
        return reservation

    def consulter(self, reservation_id: int, *, current_user_id: int) -> Reservation:
        reservation = self.get(reservation_id)
        if current_user_id not in (reservation.borrower_id, reservation.item.owner_id):
            raise AccesRefuse("Seuls l'emprunteur et le propriétaire ont accès à cette réservation")
        return reservation

    def list_reservations(
        self, *, current_user_id: int, role: Role | None = None, item_id: int | None = None,
        skip: int = 0, limit: int = 20,
    ) -> list[Reservation]:
        return self.reservations.list_visibles(
            current_user_id, role=role, item_id=item_id, skip=skip, limit=limit
        )

    def creneaux_occupes(self, item_id: int) -> list[Reservation]:
        if self.items.get(item_id) is None:
            raise RessourceIntrouvable(f"Item {item_id} introuvable")
        return self.reservations.list_actives(item_id, a_partir_de=date.today())

    def creer(self, *, item_id: int, borrower_id: int, debut: date, fin: date) -> Reservation:
        item = self.items.get(item_id)
        if item is None:
            raise RessourceIntrouvable(f"Item {item_id} introuvable")
        if item.owner_id == borrower_id:
            raise ConflitReservation("Vous ne pouvez pas réserver votre propre matériel")
        if not item.disponible:
            raise ConflitReservation("Ce matériel n'est pas disponible")
        if self.reservations.find_chevauchements(item_id, debut, fin):
            raise ConflitReservation("Ce créneau est déjà réservé")

        return self.reservations.add(
            Reservation(item_id=item_id, borrower_id=borrower_id,
                        date_debut=debut, date_fin=fin, statut="active")
        )

    def changer_statut(
        self, reservation_id: int, statut: Literal["annulee", "terminee"], *, current_user_id: int
    ) -> Reservation:
        if statut == "terminee":
            return self.cloturer(reservation_id, current_user_id=current_user_id)
        return self.annuler(reservation_id, current_user_id=current_user_id)

    def cloturer(self, reservation_id: int, *, current_user_id: int) -> Reservation:
        reservation = self.get(reservation_id)
        if reservation.item.owner_id != current_user_id:
            raise AccesRefuse("Seul le propriétaire du matériel peut clôturer ce prêt")
        if reservation.statut != "active":
            raise ConflitReservation("Seule une réservation active peut être clôturée")
        if reservation.date_debut > date.today():
            raise ConflitReservation("Ce prêt n'a pas encore commencé : il peut seulement être annulé")
        reservation.statut = "terminee"
        return self.reservations.add(reservation)

    def annuler(self, reservation_id: int, *, current_user_id: int) -> Reservation:
        reservation = self.consulter(reservation_id, current_user_id=current_user_id)
        if reservation.statut != "active":
            raise ConflitReservation("Seule une réservation active peut être annulée")
        if reservation.a_cloturer:   # sinon, l'annulation priverait l'emprunteur de son avis
            raise ConflitReservation("Ce prêt est fini : il peut seulement être clôturé par le prêteur")
        reservation.statut = "annulee"
        return self.reservations.add(reservation)
