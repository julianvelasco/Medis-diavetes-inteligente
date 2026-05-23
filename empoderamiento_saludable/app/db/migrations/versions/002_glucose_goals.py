"""add glucose_goals table

Revision ID: 002_glucose_goals
Revises: 001_initial
Create Date: 2026-05-10

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "002_glucose_goals"
down_revision: Union[str, None] = "001_initial"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "glucose_goals",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("pre_meal_min", sa.Float, nullable=False, server_default=sa.text("80.0")),
        sa.Column("pre_meal_max", sa.Float, nullable=False, server_default=sa.text("130.0")),
        sa.Column("post_meal_max", sa.Float, nullable=False, server_default=sa.text("180.0")),
        sa.Column("bedtime_min", sa.Float, nullable=False, server_default=sa.text("100.0")),
        sa.Column("bedtime_max", sa.Float, nullable=False, server_default=sa.text("150.0")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )


def downgrade() -> None:
    op.drop_table("glucose_goals")