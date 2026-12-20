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
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.reservation import Reservation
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

    reservation: Mapped["Reservation"] = relationship(back_populates="avis")

    @property
    def auteur(self) -> "User":
        return self.reservation.borrower
