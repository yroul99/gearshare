from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    SmallInteger,
    Text,
    UniqueConstraint,
    func,
    select,
)
from sqlalchemy.orm import Mapped, column_property, mapped_column, relationship

from app.models.base import Base
from app.models.item import Item
from app.models.reservation import Reservation

if TYPE_CHECKING:
    from app.models.user import User

UN_SEUL_AVIS = "avis_reservation_unique"


class Avis(Base):
    """L'avis de l'emprunteur sur un prêt terminé. L'auteur et l'item se déduisent de la réservation."""

    __tablename__ = "avis"
    __table_args__ = (
        UniqueConstraint("reservation_id", name=UN_SEUL_AVIS),
        CheckConstraint("note BETWEEN 1 AND 5", name="avis_note_valide"),
        CheckConstraint("char_length(commentaire) <= 1000", name="avis_commentaire_longueur"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    reservation_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("reservations.id", ondelete="CASCADE", name="avis_reservation_fk"),
        nullable=False,
    )
    note: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    commentaire: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    reservation: Mapped[Reservation] = relationship(back_populates="avis")

    @property
    def auteur(self) -> "User":
        return self.reservation.borrower


# Déclarées ici et non dans `Item`, qui ne peut pas importer `Avis` sans import circulaire. Ce sont des
# sous-requêtes dans le SELECT de l'item : le catalogue entier ne coûte qu'une requête.
_avis_de_l_item = (
    select(Avis)
    .join(Reservation, Avis.reservation_id == Reservation.id)
    .where(Reservation.item_id == Item.id)
    .correlate(Item)
)
Item.nombre_avis = column_property(
    _avis_de_l_item.with_only_columns(func.count(Avis.id)).scalar_subquery()
)
Item.note_moyenne = column_property(
    _avis_de_l_item.with_only_columns(func.round(func.avg(Avis.note), 1)).scalar_subquery()
)
