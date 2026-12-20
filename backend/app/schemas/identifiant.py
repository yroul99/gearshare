from typing import Annotated

from pydantic import Field

# La borne haute est celle d'un BIGINT : au-delà, PostgreSQL échoue et l'API répondrait 500.
Identifiant = Annotated[int, Field(ge=1, le=2**63 - 1)]
