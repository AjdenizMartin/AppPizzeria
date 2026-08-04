"""Add indexes declared by the SQLAlchemy models.

Revision ID: b3c4d5e6f7a8
Revises: a2b3c4d5e6f7
Create Date: 2026-07-03
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "b3c4d5e6f7a8"
down_revision: str | None = "a2b3c4d5e6f7"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

INDEXES = {
    "delivery_zones": {"ix_delivery_zones_id": ["id"]},
    "opening_hours": {
        "ix_opening_hours_day_of_week": ["day_of_week"],
        "ix_opening_hours_id": ["id"],
    },
    "order_status_events": {"ix_order_status_events_id": ["id"]},
}


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    for table_name, indexes in INDEXES.items():
        existing_indexes = {
            index["name"] for index in inspector.get_indexes(table_name)
        }
        for index_name, columns in indexes.items():
            if index_name not in existing_indexes:
                op.create_index(index_name, table_name, columns)


def downgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    for table_name, indexes in reversed(INDEXES.items()):
        existing_indexes = {
            index["name"] for index in inspector.get_indexes(table_name)
        }
        for index_name in reversed(indexes):
            if index_name in existing_indexes:
                op.drop_index(index_name, table_name=table_name)
