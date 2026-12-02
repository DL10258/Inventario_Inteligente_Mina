"""Esquema inicial completo del sistema de inventario minero y mantenimiento predictivo

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-02 02:20:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "0001_initial_schema"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "warehouses",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column(
            "code",
            sa.Enum("MINA", "LIMA", name="warehousecode", native_enum=False, length=16),
            nullable=False,
        ),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("location", sa.String(length=200), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_warehouses_code", "warehouses", ["code"], unique=True)
    op.create_index("ix_warehouses_id", "warehouses", ["id"], unique=False)

    op.create_table(
        "parts",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("component_code", sa.String(length=64), nullable=False),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("category", sa.String(length=80), nullable=False),
        sa.Column("unit", sa.String(length=16), nullable=False),
        sa.Column("criticality", sa.String(length=24), nullable=False),
        sa.Column("lead_time_hours", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_parts_component_code", "parts", ["component_code"], unique=True)
    op.create_index("ix_parts_id", "parts", ["id"], unique=False)

    op.create_table(
        "machines",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("code", sa.String(length=64), nullable=False),
        sa.Column("name", sa.String(length=150), nullable=False),
        sa.Column("model", sa.String(length=100), nullable=False),
        sa.Column("area", sa.String(length=120), nullable=False),
        sa.Column(
            "status",
            sa.Enum(
                "OPERATIONAL",
                "WARNING",
                "MAINTENANCE_REQUIRED",
                "OFFLINE",
                name="machinestatus",
                native_enum=False,
                length=32,
            ),
            nullable=False,
        ),
        sa.Column("warehouse_id", sa.Integer(), nullable=False),
        sa.Column("last_telemetry_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["warehouse_id"], ["warehouses.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_machines_code", "machines", ["code"], unique=True)
    op.create_index("ix_machines_id", "machines", ["id"], unique=False)
    op.create_index("ix_machines_warehouse_id", "machines", ["warehouse_id"], unique=False)

    op.create_table(
        "machine_component_states",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("machine_id", sa.Integer(), nullable=False),
        sa.Column("part_id", sa.Integer(), nullable=False),
        sa.Column(
            "last_status",
            sa.Enum(
                "OK",
                "WARNING",
                "REPLACE_NOW",
                name="telemetrystatus",
                native_enum=False,
                length=24,
            ),
            nullable=False,
        ),
        sa.Column("last_metric_value", sa.Float(), nullable=False),
        sa.Column("last_sensor_timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["machine_id"], ["machines.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["part_id"], ["parts.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("machine_id", "part_id", name="uq_machine_part_component_state"),
    )
    op.create_index(
        "ix_machine_component_states_id", "machine_component_states", ["id"], unique=False
    )
    op.create_index(
        "ix_machine_component_states_machine_id",
        "machine_component_states",
        ["machine_id"],
        unique=False,
    )
    op.create_index(
        "ix_machine_component_states_part_id",
        "machine_component_states",
        ["part_id"],
        unique=False,
    )

    op.create_table(
        "stock_items",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("warehouse_id", sa.Integer(), nullable=False),
        sa.Column("part_id", sa.Integer(), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("reserved_quantity", sa.Integer(), nullable=False),
        sa.Column("min_threshold", sa.Integer(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["part_id"], ["parts.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["warehouse_id"], ["warehouses.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("warehouse_id", "part_id", name="uq_warehouse_part_stock"),
    )
    op.create_index("ix_stock_items_id", "stock_items", ["id"], unique=False)
    op.create_index("ix_stock_items_part_id", "stock_items", ["part_id"], unique=False)
    op.create_index(
        "ix_stock_items_warehouse_id", "stock_items", ["warehouse_id"], unique=False
    )

    op.create_table(
        "alerts",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("machine_id", sa.Integer(), nullable=False),
        sa.Column("part_id", sa.Integer(), nullable=False),
        sa.Column(
            "severity",
            sa.Enum(
                "OK",
                "WARNING",
                "REPLACE_NOW",
                name="telemetrystatus",
                native_enum=False,
                length=24,
            ),
            nullable=False,
        ),
        sa.Column(
            "status",
            sa.Enum(
                "OPEN",
                "ACKNOWLEDGED",
                "RESOLVED",
                name="alertstatus",
                native_enum=False,
                length=24,
            ),
            nullable=False,
        ),
        sa.Column("metric_value", sa.Float(), nullable=False),
        sa.Column("occurrence_count", sa.Integer(), nullable=False),
        sa.Column("reserved_in_mine", sa.Boolean(), nullable=False),
        sa.Column("sensor_timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("message", sa.String(length=255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["machine_id"], ["machines.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["part_id"], ["parts.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_alerts_id", "alerts", ["id"], unique=False)
    op.create_index("ix_alerts_machine_id", "alerts", ["machine_id"], unique=False)
    op.create_index("ix_alerts_part_id", "alerts", ["part_id"], unique=False)
    op.create_index("ix_alerts_status", "alerts", ["status"], unique=False)

    op.create_table(
        "dispatch_orders",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("order_code", sa.String(length=48), nullable=False),
        sa.Column("origin_warehouse_id", sa.Integer(), nullable=False),
        sa.Column("destination_warehouse_id", sa.Integer(), nullable=False),
        sa.Column("part_id", sa.Integer(), nullable=False),
        sa.Column("alert_id", sa.Integer(), nullable=True),
        sa.Column("target_machine_id", sa.Integer(), nullable=True),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column(
            "status",
            sa.Enum(
                "PENDING",
                "IN_TRANSIT",
                "DELIVERED",
                "CANCELLED",
                name="dispatchorderstatus",
                native_enum=False,
                length=24,
            ),
            nullable=False,
        ),
        sa.Column(
            "priority",
            sa.Enum(
                "NORMAL",
                "URGENT",
                name="dispatchpriority",
                native_enum=False,
                length=24,
            ),
            nullable=False,
        ),
        sa.Column(
            "request_source",
            sa.Enum(
                "SENSOR_AUTO",
                "SENSOR_PREDICTIVE",
                "MANUAL",
                name="dispatchrequestsource",
                native_enum=False,
                length=24,
            ),
            nullable=False,
        ),
        sa.Column("requested_by", sa.String(length=100), nullable=True),
        sa.Column("notes", sa.String(length=255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("dispatched_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("delivered_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["alert_id"], ["alerts.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(
            ["destination_warehouse_id"], ["warehouses.id"], ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(
            ["origin_warehouse_id"], ["warehouses.id"], ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(["part_id"], ["parts.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["target_machine_id"], ["machines.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_dispatch_orders_alert_id", "dispatch_orders", ["alert_id"], unique=False)
    op.create_index(
        "ix_dispatch_orders_destination_warehouse_id",
        "dispatch_orders",
        ["destination_warehouse_id"],
        unique=False,
    )
    op.create_index("ix_dispatch_orders_id", "dispatch_orders", ["id"], unique=False)
    op.create_index("ix_dispatch_orders_order_code", "dispatch_orders", ["order_code"], unique=True)
    op.create_index(
        "ix_dispatch_orders_origin_warehouse_id",
        "dispatch_orders",
        ["origin_warehouse_id"],
        unique=False,
    )
    op.create_index("ix_dispatch_orders_part_id", "dispatch_orders", ["part_id"], unique=False)
    op.create_index("ix_dispatch_orders_status", "dispatch_orders", ["status"], unique=False)
    op.create_index(
        "ix_dispatch_orders_target_machine_id",
        "dispatch_orders",
        ["target_machine_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_dispatch_orders_target_machine_id", table_name="dispatch_orders")
    op.drop_index("ix_dispatch_orders_status", table_name="dispatch_orders")
    op.drop_index("ix_dispatch_orders_part_id", table_name="dispatch_orders")
    op.drop_index("ix_dispatch_orders_origin_warehouse_id", table_name="dispatch_orders")
    op.drop_index("ix_dispatch_orders_order_code", table_name="dispatch_orders")
    op.drop_index("ix_dispatch_orders_id", table_name="dispatch_orders")
    op.drop_index("ix_dispatch_orders_destination_warehouse_id", table_name="dispatch_orders")
    op.drop_index("ix_dispatch_orders_alert_id", table_name="dispatch_orders")
    op.drop_table("dispatch_orders")

    op.drop_index("ix_alerts_status", table_name="alerts")
    op.drop_index("ix_alerts_part_id", table_name="alerts")
    op.drop_index("ix_alerts_machine_id", table_name="alerts")
    op.drop_index("ix_alerts_id", table_name="alerts")
    op.drop_table("alerts")

    op.drop_index("ix_stock_items_warehouse_id", table_name="stock_items")
    op.drop_index("ix_stock_items_part_id", table_name="stock_items")
    op.drop_index("ix_stock_items_id", table_name="stock_items")
    op.drop_table("stock_items")

    op.drop_index("ix_machine_component_states_part_id", table_name="machine_component_states")
    op.drop_index("ix_machine_component_states_machine_id", table_name="machine_component_states")
    op.drop_index("ix_machine_component_states_id", table_name="machine_component_states")
    op.drop_table("machine_component_states")

    op.drop_index("ix_machines_warehouse_id", table_name="machines")
    op.drop_index("ix_machines_id", table_name="machines")
    op.drop_index("ix_machines_code", table_name="machines")
    op.drop_table("machines")

    op.drop_index("ix_parts_id", table_name="parts")
    op.drop_index("ix_parts_component_code", table_name="parts")
    op.drop_table("parts")

    op.drop_index("ix_warehouses_id", table_name="warehouses")
    op.drop_index("ix_warehouses_code", table_name="warehouses")
    op.drop_table("warehouses")
