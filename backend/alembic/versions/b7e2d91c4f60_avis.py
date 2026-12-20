"""avis

Additive : aucune donnée existante n'est modifiée. Le `downgrade` supprime la table et donc tous les avis.

Revision ID: b7e2d91c4f60
Revises: a1f4c7d20b35

"""
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "b7e2d91c4f60"
down_revision: str | None = "a1f4c7d20b35"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "avis",
        sa.Column("id", sa.BigInteger(), nullable=False),
        sa.Column("reservation_id", sa.BigInteger(), nullable=False),
        sa.Column("note", sa.SmallInteger(), nullable=False),
        sa.Column("commentaire", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(
            ["reservation_id"], ["reservations.id"], name="avis_reservation_fk", ondelete="CASCADE"
        ),
        sa.UniqueConstraint("reservation_id", name="avis_reservation_unique"),
        sa.CheckConstraint("note BETWEEN 1 AND 5", name="avis_note_valide"),
        sa.CheckConstraint("char_length(commentaire) <= 1000", name="avis_commentaire_longueur"),
    )


def downgrade() -> None:
    op.drop_table("avis")
