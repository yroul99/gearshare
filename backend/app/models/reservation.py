from datetime import date
from typing import TYPE_CHECKING

from sqlalchemy import (
    DDL,
    BigInteger,
    CheckConstraint,
    Date,
    ForeignKey,
    String,
    event,
    func,
    literal_column,
)
from sqlalchemy.dialects.postgresql import ExcludeConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.avis import Avis
    from app.models.item import Item
    from app.models.user import User

SANS_CHEVAUCHEMENT = "reservations_sans_chevauchement"
ITEM_RESERVE = "reservations_item_fk"


class Reservation(Base):
    __tablename__ = "reservations"
    __table_args__ = (
        CheckConstraint("date_fin > date_debut", name="dates_coherentes"),
        CheckConstraint("statut IN ('active', 'annulee', 'terminee')", name="statut_valide"),
        # Le service vérifie déjà le créneau, mais deux requêtes simultanées peuvent passer cette
        # vérification ensemble : seule la base garantit la règle. daterange est semi-ouvert
        # « [) » : deux réservations jointives restent permises.
        ExcludeConstraint(
            (literal_column("item_id"), "="),
            (func.daterange(literal_column("date_debut"), literal_column("date_fin")), "&&"),
            where=literal_column("statut") == "active",
            name=SANS_CHEVAUCHEMENT,
            using="gist",
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    item_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("items.id", ondelete="RESTRICT", name=ITEM_RESERVE),
        nullable=False, index=True,
    )
    borrower_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id"), nullable=False, index=True
    )
    date_debut: Mapped[date] = mapped_column(Date, nullable=False)
    date_fin: Mapped[date] = mapped_column(Date, nullable=False)
    statut: Mapped[str] = mapped_column(String(20), nullable=False, default="active")

    item: Mapped["Item"] = relationship(back_populates="reservations")
    borrower: Mapped["User"] = relationship(back_populates="reservations")
    avis: Mapped["Avis | None"] = relationship(
        back_populates="reservation", cascade="all, delete-orphan"
    )

    @property
    def avis_depose(self) -> bool:
        return self.avis is not None

    @property
    def a_cloturer(self) -> bool:
        return self.statut == "active" and self.date_fin < date.today()


# Nécessaire pour mélanger « = » et « && » dans un index GiST. En production, c'est la migration qui
# la crée ; ici, c'est pour `create_all`, utilisé par les tests.
event.listen(
    Reservation.__table__, "before_create", DDL("CREATE EXTENSION IF NOT EXISTS btree_gist")
)
