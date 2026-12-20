from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.schemas.user import OwnerRead


class ReservationCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    item_id: int = Field(ge=1)
    date_debut: date
    date_fin: date

    @model_validator(mode="after")
    def check_dates(self) -> "ReservationCreate":
        if self.date_fin <= self.date_debut:
            raise ValueError("date_fin doit être postérieure à date_debut")
        return self


class ReservationUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    statut: Literal["annulee", "terminee"]


class ItemReserveRead(BaseModel):
    """Le matériel vu depuis une réservation."""

    model_config = ConfigDict(from_attributes=True)

    titre: str
    owner: OwnerRead


class EmprunteurRead(BaseModel):
    """L'emprunteur vu par le prêteur : son nom affiché, jamais son email."""

    model_config = ConfigDict(from_attributes=True)

    display_name: str


class ReservationRead(BaseModel):
    """Privée : seulement pour l'emprunteur et le prêteur."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    item_id: int
    borrower_id: int
    date_debut: date
    date_fin: date
    statut: Literal["active", "annulee", "terminee"]
    avis_depose: bool
    a_cloturer: bool   # active, alors que la date de fin est passée
    item: ItemReserveRead
    borrower: EmprunteurRead


class CreneauRead(BaseModel):
    """Un créneau occupé, vu par tout le monde : ni emprunteur, ni identifiant de réservation."""

    model_config = ConfigDict(from_attributes=True)

    date_debut: date
    date_fin: date
