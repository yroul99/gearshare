from sqlalchemy import exists, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import ConflitItem
from app.models.item import Item
from app.models.reservation import ITEM_RESERVE, Reservation

MESSAGE_DEJA_RESERVE = (
    "Ce matériel a déjà été réservé : il ne peut pas être supprimé. Rendez-le plutôt indisponible."
)


class ItemRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, item_id: int) -> Item | None:
        return self.db.get(Item, item_id)

    def list_items(
        self,
        *,
        skip: int = 0,
        limit: int = 20,
        q: str | None = None,
        disponible: bool | None = None,
        owner_id: int | None = None,
    ) -> list[Item]:
        stmt = select(Item).options(selectinload(Item.owner))
        if q:
            stmt = stmt.where(Item.titre.ilike(f"%{q}%"))
        if disponible is not None:
            stmt = stmt.where(Item.disponible == disponible)
        if owner_id is not None:
            stmt = stmt.where(Item.owner_id == owner_id)
        stmt = stmt.order_by(Item.created_at.desc(), Item.id.desc()).offset(skip).limit(limit)
        return list(self.db.scalars(stmt))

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
