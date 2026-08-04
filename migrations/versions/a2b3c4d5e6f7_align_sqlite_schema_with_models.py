"""Align the SQLite development schema with the SQLAlchemy models.

Revision ID: a2b3c4d5e6f7
Revises: f3a4b5c6d7e8
Create Date: 2026-07-03
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "a2b3c4d5e6f7"
down_revision: str | None = "f3a4b5c6d7e8"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name != "sqlite":
        return

    with op.batch_alter_table("products") as batch_op:
        batch_op.alter_column(
            "price",
            existing_type=sa.Float(),
            type_=sa.Numeric(10, 2),
            existing_nullable=False,
        )

    with op.batch_alter_table("users") as batch_op:
        batch_op.alter_column("full_name", type_=sa.String(200), existing_nullable=True)
        batch_op.alter_column("address_line", type_=sa.String(500), existing_nullable=True)
        batch_op.alter_column("city", type_=sa.String(100), existing_nullable=True)
        batch_op.alter_column("postal_code", type_=sa.String(20), existing_nullable=True)
        batch_op.alter_column("phone", type_=sa.String(20), existing_nullable=True)

    with op.batch_alter_table("order_items") as batch_op:
        batch_op.alter_column(
            "product_name",
            type_=sa.String(200),
            nullable=False,
            existing_nullable=True,
        )
        batch_op.alter_column(
            "price",
            existing_type=sa.Float(),
            type_=sa.Numeric(10, 2),
            existing_nullable=True,
        )

    inspector = sa.inspect(bind)
    order_indexes = {index["name"] for index in inspector.get_indexes("orders")}
    order_foreign_keys = {
        tuple(foreign_key["constrained_columns"])
        for foreign_key in inspector.get_foreign_keys("orders")
    }

    with op.batch_alter_table("orders") as batch_op:
        batch_op.alter_column("customer_name", nullable=False, existing_nullable=True)
        batch_op.alter_column(
            "customer_email",
            type_=sa.String(255),
            existing_nullable=True,
        )
        batch_op.alter_column("customer_phone", nullable=False, existing_nullable=True)
        batch_op.alter_column("delivery_address", nullable=False, existing_nullable=True)
        batch_op.alter_column("delivery_city", nullable=False, existing_nullable=True)
        batch_op.alter_column("delivery_postal_code", nullable=False, existing_nullable=True)
        batch_op.alter_column("payment_method", nullable=False, existing_nullable=True)
        batch_op.alter_column("delivery_fee", nullable=False, existing_nullable=True)
        batch_op.alter_column(
            "total_price",
            existing_type=sa.Float(),
            type_=sa.Numeric(10, 2),
            existing_nullable=True,
        )
        batch_op.alter_column("created_at", nullable=False, existing_nullable=True)
        batch_op.alter_column("updated_at", nullable=False, existing_nullable=True)
        if "ix_orders_status" not in order_indexes:
            batch_op.create_index("ix_orders_status", ["status"])
        if "ix_orders_user_id" not in order_indexes:
            batch_op.create_index("ix_orders_user_id", ["user_id"])
        if ("user_id",) not in order_foreign_keys:
            batch_op.create_foreign_key(
                "fk_orders_user_id_users",
                "users",
                ["user_id"],
                ["id"],
            )


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name != "sqlite":
        return

    with op.batch_alter_table("orders") as batch_op:
        batch_op.alter_column("updated_at", nullable=True, existing_nullable=False)
        batch_op.alter_column("created_at", nullable=True, existing_nullable=False)
        batch_op.alter_column(
            "total_price",
            existing_type=sa.Numeric(10, 2),
            type_=sa.Float(),
            existing_nullable=True,
        )
        batch_op.alter_column("delivery_fee", nullable=True, existing_nullable=False)
        batch_op.alter_column("payment_method", nullable=True, existing_nullable=False)
        batch_op.alter_column("delivery_postal_code", nullable=True, existing_nullable=False)
        batch_op.alter_column("delivery_city", nullable=True, existing_nullable=False)
        batch_op.alter_column("delivery_address", nullable=True, existing_nullable=False)
        batch_op.alter_column("customer_phone", nullable=True, existing_nullable=False)
        batch_op.alter_column(
            "customer_email",
            type_=sa.Text(),
            existing_nullable=True,
        )
        batch_op.alter_column("customer_name", nullable=True, existing_nullable=False)

    with op.batch_alter_table("order_items") as batch_op:
        batch_op.alter_column(
            "price",
            existing_type=sa.Numeric(10, 2),
            type_=sa.Float(),
            existing_nullable=True,
        )
        batch_op.alter_column(
            "product_name",
            type_=sa.Text(),
            nullable=True,
            existing_nullable=False,
        )

    with op.batch_alter_table("users") as batch_op:
        batch_op.alter_column("phone", type_=sa.Text(), existing_nullable=True)
        batch_op.alter_column("postal_code", type_=sa.Text(), existing_nullable=True)
        batch_op.alter_column("city", type_=sa.Text(), existing_nullable=True)
        batch_op.alter_column("address_line", type_=sa.Text(), existing_nullable=True)
        batch_op.alter_column("full_name", type_=sa.Text(), existing_nullable=True)

    with op.batch_alter_table("products") as batch_op:
        batch_op.alter_column(
            "price",
            existing_type=sa.Numeric(10, 2),
            type_=sa.Float(),
            existing_nullable=False,
        )
