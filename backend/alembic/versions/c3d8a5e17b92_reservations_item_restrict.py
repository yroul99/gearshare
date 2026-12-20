"""un item déjà réservé ne peut plus être supprimé

La clé étrangère passe de CASCADE à RESTRICT : supprimer un item effaçait l'historique de l'emprunteur et ses
avis. Aucune donnée n'est modifiée.

Revision ID: c3d8a5e17b92
Revises: b7e2d91c4f60

"""
from collections.abc import Sequence

from alembic import op

revision: str = "c3d8a5e17b92"
down_revision: str | None = "b7e2d91c4f60"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.drop_constraint("reservations_item_id_fkey", "reservations", type_="foreignkey")
    op.create_foreign_key(
        "reservations_item_fk", "reservations", "items", ["item_id"], ["id"], ondelete="RESTRICT"
    )


def downgrade() -> None:
    op.drop_constraint("reservations_item_fk", "reservations", type_="foreignkey")
    op.create_foreign_key(
        "reservations_item_id_fkey", "reservations", "items", ["item_id"], ["id"], ondelete="CASCADE"
    )
