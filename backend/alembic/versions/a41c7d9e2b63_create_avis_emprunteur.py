"""create avis_emprunteur

Revision ID: a41c7d9e2b63
Revises: 63b548f6afaa
Create Date: 2026-12-19 10:03:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "a41c7d9e2b63"
down_revision: Union[str, Sequence[str], None] = "63b548f6afaa"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "avis_emprunteur",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("reservation_id", sa.Integer(), nullable=False),
        sa.Column("note", sa.Integer(), nullable=False),
        sa.Column("commentaire", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "note >= 1 AND note <= 5",
            name="ck_avis_emprunteur_note_range",
        ),
        sa.ForeignKeyConstraint(
            ["reservation_id"],
            ["reservations.id"],
            name="fk_avis_emprunteur_reservation_id",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "reservation_id",
            name="uq_avis_emprunteur_reservation_id",
        ),
    )
    op.create_index(
        op.f("ix_avis_emprunteur_id"),
        "avis_emprunteur",
        ["id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_avis_emprunteur_id"), table_name="avis_emprunteur")
    op.drop_table("avis_emprunteur")
