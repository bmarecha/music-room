"""add current track and played tracks to events

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-08

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "events",
        sa.Column(
            "current_track_id",
            sa.String(50),
            sa.ForeignKey("tracks.id", ondelete="SET NULL"),
            nullable=True,
        ),
    )
    op.create_table(
        "event_played_tracks",
        sa.Column("event_id", sa.Integer(), sa.ForeignKey("events.id", ondelete="CASCADE"), nullable=False),
        sa.Column("track_id", sa.String(50), sa.ForeignKey("tracks.id", ondelete="CASCADE"), nullable=False),
        sa.Column("played_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.PrimaryKeyConstraint("event_id", "track_id"),
    )


def downgrade() -> None:
    op.drop_table("event_played_tracks")
    op.drop_column("events", "current_track_id")
