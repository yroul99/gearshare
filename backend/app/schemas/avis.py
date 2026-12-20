from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class AvisCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # strict : sans lui, Pydantic accepterait 4.0, "4" ou true
    note: int = Field(strict=True, ge=1, le=5)
    commentaire: str | None = Field(default=None, max_length=1000)


class AuteurRead(BaseModel):
    """L'auteur d'un avis, vu par tout le monde : son nom affiché, rien d'autre."""

    model_config = ConfigDict(from_attributes=True)

    display_name: str


class AvisRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    note: int
    commentaire: str | None
    created_at: datetime
    auteur: AuteurRead
