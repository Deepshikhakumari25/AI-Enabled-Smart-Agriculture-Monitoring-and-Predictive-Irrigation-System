#!/usr/bin/env python3
"""Seed SYNTHETIC demo data for dashboards and analytics.

Every generated value is synthetic: this is not measured field data. Use it to
exercise Grafana panels and the irrigation prediction endpoint, never to
validate agronomic models.

Example (PowerShell):
    $env:DATABASE_URL="sqlite+pysqlite:///./demo.db"
    $env:AUTO_CREATE_TABLES="true"
    python scripts/seed_demo_data.py --device node1 --hours 24
"""

from __future__ import annotations

import argparse
import math
import random
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from sqlalchemy import select  # noqa: E402

from app.database.init import init_database  # noqa: E402
from app.database.session import SessionLocal  # noqa: E402
from app.models import (  # noqa: E402
    ActuatorEvent,
    AutomationConfig,
    DeviceStatus,
    IrrigationHistory,
    SensorReading,
)

INTERVAL_MINUTES = 5


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed synthetic demo data")
    parser.add_argument("--device", default="node1")
    parser.add_argument("--hours", type=int, default=24)
    parser.add_argument("--seed", type=int, default=7)
    args = parser.parse_args()

    random.seed(args.seed)
    init_database()

    now = datetime.now(timezone.utc).replace(second=0, microsecond=0)
    start = now - timedelta(hours=args.hours)
    points = args.hours * 60 // INTERVAL_MINUTES

    soil = 74.0
    pump_on = False
    pump_start: datetime | None = None
    irrigation_water = 0.0
    readings = 0
    pump_cycles = 0

    with SessionLocal() as db:
        config = db.scalar(select(AutomationConfig).limit(1))
        flow_lpm = config.pump_flow_lpm if config else 4.0

        for index in range(points):
            timestamp = start + timedelta(minutes=INTERVAL_MINUTES * index)
            hour = timestamp.hour + timestamp.minute / 60
            temperature = 24 + 5 * math.sin((hour - 6) / 24 * 2 * math.pi) + random.uniform(-0.3, 0.3)
            humidity = max(20.0, min(95.0, 68 - (temperature - 24) * 2.2 + random.uniform(-1, 1)))
            light = max(0.0, 700 * math.sin(max(0.0, (hour - 6) / 12 * math.pi))) + random.uniform(-20, 20)

            # Synthetic water balance: evapotranspiration minus irrigation.
            soil -= 0.55 + 0.05 * math.sin(index / 5)
            if soil < 30 and not pump_on:
                pump_on = True
                pump_start = timestamp
                db.add(
                    ActuatorEvent(
                        device_id=args.device,
                        actuator="pump",
                        action="on",
                        source="automation",
                        status="ack",
                        command_id=f"seed-{index}",
                        reason="synthetic demo: soil below threshold",
                        occurred_at=timestamp,
                    )
                )
            if pump_on:
                soil += 2.2
                if soil >= 65:
                    pump_on = False
                    duration = (timestamp - pump_start).total_seconds()
                    liters = round(flow_lpm / 60 * duration, 3)
                    irrigation_water += liters
                    pump_cycles += 1
                    db.add(
                        IrrigationHistory(
                            device_id=args.device,
                            started_at=pump_start,
                            ended_at=timestamp,
                            duration_seconds=duration,
                            estimated_water_liters=liters,
                            trigger="automation",
                            created_at=timestamp,
                        )
                    )
                    db.add(
                        ActuatorEvent(
                            device_id=args.device,
                            actuator="pump",
                            action="off",
                            source="automation",
                            status="ack",
                            command_id=f"seed-{index}",
                            reason="synthetic demo: soil above threshold",
                            occurred_at=timestamp,
                        )
                    )
            soil = max(5.0, min(95.0, soil))

            db.add(
                SensorReading(
                    device_id=args.device,
                    temperature=round(temperature, 1),
                    humidity=round(humidity, 1),
                    soil_moisture=round(soil, 1),
                    light_intensity=round(max(0.0, light), 0),
                    faults=[],
                    device_timestamp=timestamp,
                    received_at=timestamp,
                )
            )
            readings += 1

        device = db.get(DeviceStatus, args.device)
        if device is None:
            db.add(
                DeviceStatus(
                    device_id=args.device,
                    online=True,
                    last_seen=now,
                    firmware_version="seed-demo",
                    ip_address="192.0.2.10",
                    rssi=-58,
                    updated_at=now,
                )
            )
        else:
            device.online = True
            device.last_seen = now
            device.updated_at = now
        db.commit()

    print("=" * 70)
    print(" SYNTHETIC DEMO DATA - NOT MEASURED FIELD DATA")
    print(f" device={args.device} readings={readings} hours={args.hours}")
    print(f" simulated irrigation cycles={pump_cycles} estimated water={irrigation_water:.2f} L")
    print("=" * 70)


if __name__ == "__main__":
    main()
