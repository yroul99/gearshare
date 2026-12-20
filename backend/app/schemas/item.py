from datetime import date
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.schemas.creneau import verifier_creneau
from app.schemas.texte import Texte
from app.schemas.user import OwnerRead


class ItemCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    titre: Texte = Field(min_length=3, max_length=120)
    description: Texte | None = Field(default=None, max_length=1000)
    tarif_jour: Decimal = Field(gt=0, max_digits=8, decimal_places=2)
    disponible: bool = True


class ItemUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    titre: Texte | None = Field(default=None, min_length=3, max_length=120)
    description: Texte | None = Field(default=None, max_length=1000)
    tarif_jour: Decimal | None = Field(default=None, gt=0, max_digits=8, decimal_places=2)
    disponible: bool | None = None


class ItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    titre: str
    description: str | None
    tarif_jour: Decimal
    disponible: bool
    owner: OwnerRead
    note_moyenne: float | None   # None tant qu'il n'y a pas d'avis
    nombre_avis: int


class ItemRecherche(BaseModel):
    """Les paramètres de `GET /items`."""

    model_config = ConfigDict(extra="forbid")

    q: Texte | None = Field(default=None, max_length=120)
    disponible: bool | None = None
    owner_id: int | None = Field(default=None, ge=1, le=2**63 - 1)   # plus grand BIGINT
    tarif_max: Decimal | None = Field(default=None, gt=0, max_digits=8, decimal_places=2)
    date_debut: date | None = None
    date_fin: date | None = None
    skip: int = Field(default=0, ge=0, le=2**31 - 1)   # bien au-delà de tout catalogue
    limit: int = Field(default=20, ge=1, le=100)

    @model_validator(mode="after")
    def check_dates(self) -> "ItemRecherche":
        verifier_creneau(self.date_debut, self.date_fin)
        return self
