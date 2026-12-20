"""reservations sans chevauchement

Garantit en base qu'un item n'a jamais deux réservations actives sur des dates qui se chevauchent.
Si des données existantes violent déjà la règle, la migration échoue sans rien modifier : il faut
annuler l'une des deux réservations, puis la relancer.

Revision ID: a1f4c7d20b35
Revises: c206aba807eb

"""
from collections.abc import Sequence

from alembic import op

revision: str = "a1f4c7d20b35"
down_revision: str | None = "c206aba807eb"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS btree_gist")
    op.execute(
        """
        ALTER TABLE reservations
        ADD CONSTRAINT reservations_sans_chevauchement
        EXCLUDE USING gist (item_id WITH =, daterange(date_debut, date_fin) WITH &&)
        WHERE (statut = 'active')
        """
    )


def downgrade() -> None:
    # L'extension est laissée en place : elle peut servir ailleurs et ne change aucune donnée.
    op.drop_constraint("reservations_sans_chevauchement", "reservations")
