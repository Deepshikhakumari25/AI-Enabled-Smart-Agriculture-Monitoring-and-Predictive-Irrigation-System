"""Initial schema for the smart agriculture platform.

Revision ID: 0001
Revises:
Create Date: 2026-12-20
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "sensor_readings",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("device_id", sa.String(length=64), nullable=False),
        sa.Column("temperature", sa.Float(), nullable=True),
        sa.Column("humidity", sa.Float(), nullable=True),
        sa.Column("soil_moisture", sa.Float(), nullable=True),
        sa.Column("light_intensity", sa.Float(), nullable=True),
        sa.Column("tank_level", sa.Float(), nullable=True),
        sa.Column("faults", sa.JSON(), nullable=False, server_default=sa.text("'[]'")),
        sa.Column("device_timestamp", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "received_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
    )
    op.create_index("ix_sensor_readings_device_id", "sensor_readings", ["device_id"])
    op.create_index("ix_sensor_readings_received_at", "sensor_readings", ["received_at"])

    op.create_table(
        "actuator_events",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("device_id", sa.String(length=64), nullable=False),
        sa.Column("actuator", sa.String(length=32), nullable=False),
        sa.Column("action", sa.String(length=16), nullable=False),
        sa.Column("source", sa.String(length=32), nullable=False, server_default="manual"),
        sa.Column("status", sa.String(length=16), nullable=False, server_default="ack"),
        sa.Column("command_id", sa.String(length=64), nullable=True),
        sa.Column("reason", sa.String(length=255), nullable=True),
        sa.Column(
            "occurred_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
    )
    op.create_index("ix_actuator_events_device_id", "actuator_events", ["device_id"])
    op.create_index("ix_actuator_events_actuator", "actuator_events", ["actuator"])
    op.create_index("ix_actuator_events_command_id", "actuator_events", ["command_id"])

    op.create_table(
        "irrigation_history",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("device_id", sa.String(length=64), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ended_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("duration_seconds", sa.Float(), nullable=False, server_default="0"),
        sa.Column("estimated_water_liters", sa.Float(), nullable=False, server_default="0"),
        sa.Column("trigger", sa.String(length=32), nullable=False, server_default="automation"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
    )
    op.create_index("ix_irrigation_history_device_id", "irrigation_history", ["device_id"])

    op.create_table(
        "automation_logs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("device_id", sa.String(length=64), nullable=False),
        sa.Column("rule", sa.String(length=64), nullable=False),
        sa.Column("actuator", sa.String(length=32), nullable=False),
        sa.Column("recommended_action", sa.String(length=16), nullable=False),
        sa.Column("actual_action", sa.String(length=16), nullable=False, server_default="none"),
        sa.Column("reason", sa.Text(), nullable=True),
        sa.Column("soil_moisture", sa.Float(), nullable=True),
        sa.Column("temperature", sa.Float(), nullable=True),
        sa.Column("light_intensity", sa.Float(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
    )
    op.create_index("ix_automation_logs_device_id", "automation_logs", ["device_id"])
    op.create_index("ix_automation_logs_created_at", "automation_logs", ["created_at"])

    op.create_table(
        "device_status",
        sa.Column("device_id", sa.String(length=64), primary_key=True),
        sa.Column("online", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("last_seen", sa.DateTime(timezone=True), nullable=True),
        sa.Column("firmware_version", sa.String(length=32), nullable=True),
        sa.Column("ip_address", sa.String(length=64), nullable=True),
        sa.Column("rssi", sa.Integer(), nullable=True),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
    )

    op.create_table(
        "alerts",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("device_id", sa.String(length=64), nullable=False),
        sa.Column("severity", sa.String(length=16), nullable=False, server_default="warning"),
        sa.Column("code", sa.String(length=64), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("resolved", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_alerts_device_id", "alerts", ["device_id"])
    op.create_index("ix_alerts_code", "alerts", ["code"])
    op.create_index("ix_alerts_resolved", "alerts", ["resolved"])
    op.create_index("ix_alerts_created_at", "alerts", ["created_at"])

    op.create_table(
        "automation_config",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("mode", sa.String(length=16), nullable=False, server_default="auto"),
        sa.Column(
            "emergency_stop", sa.Boolean(), nullable=False, server_default=sa.false()
        ),
        sa.Column("soil_on_threshold", sa.Float(), nullable=False, server_default="30"),
        sa.Column("soil_off_threshold", sa.Float(), nullable=False, server_default="65"),
        sa.Column(
            "temperature_on_threshold", sa.Float(), nullable=False, server_default="32"
        ),
        sa.Column(
            "temperature_off_threshold", sa.Float(), nullable=False, server_default="28"
        ),
        sa.Column("light_on_threshold", sa.Float(), nullable=False, server_default="300"),
        sa.Column("light_off_threshold", sa.Float(), nullable=False, server_default="500"),
        sa.Column(
            "pump_max_runtime_seconds", sa.Integer(), nullable=False, server_default="300"
        ),
        sa.Column(
            "pump_cooldown_seconds", sa.Integer(), nullable=False, server_default="120"
        ),
        sa.Column(
            "tank_min_level_percent", sa.Float(), nullable=False, server_default="10"
        ),
        sa.Column("pump_flow_lpm", sa.Float(), nullable=False, server_default="4"),
        sa.Column(
            "irrigation_seconds_per_percent",
            sa.Float(),
            nullable=False,
            server_default="30",
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
    )


def downgrade() -> None:
    op.drop_table("automation_config")
    op.drop_table("alerts")
    op.drop_table("device_status")
    op.drop_table("automation_logs")
    op.drop_table("irrigation_history")
    op.drop_table("actuator_events")
    op.drop_table("sensor_readings")
