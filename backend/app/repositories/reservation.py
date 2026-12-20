from datetime import date

from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import ConflitReservation
from app.models.item import Item
from app.models.reservation import SANS_CHEVAUCHEMENT, Reservation


class ReservationRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, reservation_id: int) -> Reservation | None:
        return self.db.get(Reservation, reservation_id)

    def list_visibles(
        self, user_id: int, *, item_id: int | None = None, skip: int = 0, limit: int = 20
    ) -> list[Reservation]:
        """Les réservations dont l'utilisateur est l'emprunteur ou le prêteur."""
        stmt = (
            select(Reservation)
            .join(Reservation.item)
            .options(selectinload(Reservation.avis))   # pour `avis_depose`
            .where(or_(Reservation.borrower_id == user_id, Item.owner_id == user_id))
        )
        if item_id is not None:
            stmt = stmt.where(Reservation.item_id == item_id)
        stmt = stmt.order_by(Reservation.date_debut, Reservation.id).offset(skip).limit(limit)
        return list(self.db.scalars(stmt))

    def list_actives(self, item_id: int, *, a_partir_de: date) -> list[Reservation]:
        stmt = (
            select(Reservation)
            .where(
                Reservation.item_id == item_id,
                Reservation.statut == "active",
                Reservation.date_fin > a_partir_de,
            )
            .order_by(Reservation.date_debut)
        )
        return list(self.db.scalars(stmt))

    def find_chevauchements(self, item_id: int, debut: date, fin: date) -> list[Reservation]:
        # Pas de conflit seulement si l'existante finit avant le début demandé, ou commence après
        # la fin demandée. Inégalités strictes : deux réservations jointives ne sont pas en conflit.
        stmt = select(Reservation).where(
            Reservation.item_id == item_id,
            Reservation.statut == "active",
            Reservation.date_debut < fin,
            Reservation.date_fin > debut,
        )
        return list(self.db.scalars(stmt))

    def add(self, reservation: Reservation) -> Reservation:
        try:
            with self.db.begin_nested():   # en cas d'échec, la session reste utilisable
                self.db.add(reservation)
                self.db.flush()
        except IntegrityError as exc:
            if getattr(exc.orig, "diag", None) and exc.orig.diag.constraint_name == SANS_CHEVAUCHEMENT:
                raise ConflitReservation("Ce créneau est déjà réservé") from exc
            raise
        self.db.refresh(reservation)
        return reservation
