from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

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
