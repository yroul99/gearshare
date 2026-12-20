from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from sqlalchemy import ColumnElement, exists, func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import ConflitItem
from app.models.item import Item
from app.models.reservation import ITEM_RESERVE, Reservation

MESSAGE_DEJA_RESERVE = (
    "Ce matériel a déjà été réservé : il ne peut pas être supprimé. Rendez-le plutôt indisponible."
)


@dataclass(frozen=True, kw_only=True)
class FiltresItems:
    """Ce qu'on cherche. Un filtre absent (`None`) ne restreint rien ; les dates vont par deux."""

    q: str | None = None
    disponible: bool | None = None
    owner_id: int | None = None
    tarif_max: Decimal | None = None
    date_debut: date | None = None
    date_fin: date | None = None


def _conditions(filtres: FiltresItems) -> list[ColumnElement[bool]]:
    conditions: list[ColumnElement[bool]] = []
    # Chaque mot doit être présent. autoescape : « % » et « _ » sont cherchés tels quels.
    for mot in (filtres.q or "").split():
        conditions.append(or_(
            Item.titre.icontains(mot, autoescape=True), Item.description.icontains(mot, autoescape=True)
        ))
    if filtres.disponible is not None:
        conditions.append(Item.disponible == filtres.disponible)
    if filtres.owner_id is not None:
        conditions.append(Item.owner_id == filtres.owner_id)
    if filtres.tarif_max is not None:
        conditions.append(Item.tarif_jour <= filtres.tarif_max)
    if filtres.date_debut and filtres.date_fin:
        # « Libre » veut dire : la réservation serait acceptée (voir ReservationService.creer).
        conditions += [
            Item.disponible,
            ~Item.reservations.any(Reservation.occupe(filtres.date_debut, filtres.date_fin)),
        ]
    return conditions


class ItemRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, item_id: int) -> Item | None:
        return self.db.get(Item, item_id)

    def list_items(self, filtres: FiltresItems, *, skip: int = 0, limit: int = 20) -> list[Item]:
        stmt = (
            select(Item)
            .options(selectinload(Item.owner))
            .where(*_conditions(filtres))
            .order_by(Item.created_at.desc(), Item.id.desc())
            .offset(skip)
            .limit(limit)
        )
        return list(self.db.scalars(stmt))

    def compter(self, filtres: FiltresItems) -> int:
        return self.db.scalar(select(func.count(Item.id)).where(*_conditions(filtres))) or 0

    def add(self, item: Item) -> Item:
        self.db.add(item)
        self.db.flush()
        self.db.refresh(item)
        return item

    def a_ete_reserve(self, item_id: int) -> bool:
        return bool(self.db.scalar(select(exists().where(Reservation.item_id == item_id))))

    def delete(self, item: Item) -> None:
        try:
            with self.db.begin_nested():   # en cas d'échec, la session reste utilisable
                self.db.delete(item)
                self.db.flush()
        except IntegrityError as exc:
            if getattr(exc.orig, "diag", None) and exc.orig.diag.constraint_name == ITEM_RESERVE:
                raise ConflitItem(MESSAGE_DEJA_RESERVE) from exc
            raise
