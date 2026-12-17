"""Add interview slots."""

from alembic import op
import sqlalchemy as sa

revision = "b92c8fd8e401"
down_revision = "a9ce2243291d"


def upgrade() -> None:
    op.create_table(
        "interviews",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("full_name", sa.String(), nullable=False),
        sa.Column("email", sa.String(), nullable=False),
        sa.Column(
            "starts_at",
            sa.DateTime(timezone=True),
            nullable=False,
            unique=True,
        ),
    )


def downgrade() -> None:
    op.drop_table("interviews")
