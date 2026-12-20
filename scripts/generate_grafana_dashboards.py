"""Generate the provisioned Grafana dashboards.

Run from the repository root:
    python scripts/generate_grafana_dashboards.py

The dashboards target the PostgreSQL datasource provisioned with uid
"agri-postgres" and the tables created by the Alembic migration.
"""

from __future__ import annotations

import json
from pathlib import Path

OUTPUT_DIR = Path(__file__).resolve().parent.parent / "frontend" / "grafana" / "dashboards"
DATASOURCE = {"type": "postgres", "uid": "agri-postgres"}
SCHEMA_VERSION = 39


def target(sql: str, fmt: str = "time_series", ref: str = "A") -> dict:
    return {
        "datasource": DATASOURCE,
        "editorMode": "code",
        "format": fmt,
        "rawQuery": True,
        "rawSql": sql,
        "refId": ref,
    }


def panel(
    panel_id: int,
    panel_type: str,
    title: str,
    sql: str,
    x: int,
    y: int,
    w: int = 12,
    h: int = 8,
    fmt: str = "time_series",
    unit: str | None = None,
    description: str | None = None,
    options: dict | None = None,
) -> dict:
    defaults: dict = {}
    if unit:
        defaults["unit"] = unit
    if panel_type == "timeseries":
        defaults["custom"] = {
            "drawStyle": "line",
            "fillOpacity": 12,
            "lineWidth": 2,
            "showPoints": "never",
        }
    result = {
        "id": panel_id,
        "type": panel_type,
        "title": title,
        "datasource": DATASOURCE,
        "gridPos": {"h": h, "w": w, "x": x, "y": y},
        "fieldConfig": {"defaults": defaults, "overrides": []},
        "targets": [target(sql, fmt=fmt)],
    }
    if description:
        result["description"] = description
    if options:
        result["options"] = options
    else:
        result["options"] = {"legend": {"displayMode": "list", "placement": "bottom", "showLegend": True}}
    return result


def stat(panel_id: int, title: str, sql: str, x: int, y: int, w: int = 6, h: int = 4, unit: str | None = None, description: str | None = None) -> dict:
    return panel(
        panel_id,
        "stat",
        title,
        sql,
        x,
        y,
        w=w,
        h=h,
        fmt="table",
        unit=unit,
        description=description,
        options={
            "reduceOptions": {"calcs": ["lastNotNull"], "fields": "", "values": False},
            "colorMode": "value",
            "graphMode": "area",
            "justifyMode": "auto",
            "textMode": "auto",
        },
    )


def dashboard(uid: str, title: str, description: str, panels: list[dict], time_from: str = "now-24h") -> dict:
    return {
        "annotations": {"list": []},
        "description": description,
        "editable": True,
        "fiscalYearStartMonth": 0,
        "graphTooltip": 1,
        "id": None,
        "links": [],
        "panels": panels,
        "refresh": "30s",
        "schemaVersion": SCHEMA_VERSION,
        "tags": ["smart-agriculture", "iot"],
        "templating": {"list": []},
        "time": {"from": time_from, "to": "now"},
        "timepicker": {},
        "timezone": "browser",
        "title": title,
        "uid": uid,
        "version": 1,
    }


def overview() -> dict:
    panels = [
        stat(
            1,
            "Soil moisture (latest)",
            "SELECT soil_moisture FROM sensor_readings "
            "WHERE soil_moisture IS NOT NULL ORDER BY received_at DESC LIMIT 1;",
            0, 0, unit="percent",
        ),
        stat(
            2,
            "Temperature (latest)",
            "SELECT temperature FROM sensor_readings "
            "WHERE temperature IS NOT NULL ORDER BY received_at DESC LIMIT 1;",
            6, 0, unit="celsius",
        ),
        stat(
            3,
            "Humidity (latest)",
            "SELECT humidity FROM sensor_readings "
            "WHERE humidity IS NOT NULL ORDER BY received_at DESC LIMIT 1;",
            12, 0, unit="percent",
        ),
        stat(
            4,
            "Light (latest)",
            "SELECT light_intensity FROM sensor_readings "
            "WHERE light_intensity IS NOT NULL ORDER BY received_at DESC LIMIT 1;",
            18, 0, unit="lux",
        ),
        panel(
            5,
            "timeseries",
            "Soil moisture & temperature",
            "SELECT received_at AS time, soil_moisture AS \"soil %\", temperature AS \"temperature C\" "
            "FROM sensor_readings WHERE $__timeFilter(received_at) ORDER BY received_at;",
            0, 4, w=16, h=9,
            description="Temperature uses a separate unit and is best read on its own dashboard.",
        ),
        panel(
            6,
            "table",
            "Devices",
            "SELECT device_id, online, last_seen, firmware_version, ip_address, rssi "
            "FROM device_status ORDER BY device_id;",
            16, 4, w=8, h=9, fmt="table",
        ),
        panel(
            7,
            "table",
            "Open alerts",
            "SELECT created_at, device_id, severity, code, message FROM alerts "
            "WHERE resolved = false ORDER BY created_at DESC LIMIT 20;",
            0, 13, w=12, h=8, fmt="table",
        ),
        panel(
            8,
            "timeseries",
            "Pump activity",
            "SELECT occurred_at AS time, action AS \"pump\" FROM actuator_events "
            "WHERE actuator = 'pump' AND $__timeFilter(occurred_at) ORDER BY occurred_at;",
            12, 13, w=12, h=8,
            description="Pump on/off events reported by the device (acknowledged commands).",
        ),
    ]
    return dashboard(
        "agri-overview",
        "Agriculture Overview",
        "Live farm status: latest readings, device health, open alerts and pump activity.",
        panels,
    )


def soil_trend() -> dict:
    panels = [
        panel(
            1,
            "timeseries",
            "Soil moisture trend",
            "SELECT received_at AS time, soil_moisture AS \"soil moisture %\" FROM sensor_readings "
            "WHERE $__timeFilter(received_at) AND soil_moisture IS NOT NULL ORDER BY received_at;",
            0, 0, w=24, h=10, unit="percent",
            description="Raw soil moisture readings. Decline-rate analysis feeds the irrigation prediction.",
        ),
        panel(
            2,
            "table",
            "Irrigation-candidate windows (soil below 15%)",
            "SELECT received_at, device_id, soil_moisture FROM sensor_readings "
            "WHERE $__timeFilter(received_at) AND soil_moisture < 15 ORDER BY received_at DESC LIMIT 100;",
            0, 10, w=24, h=9, fmt="table",
        ),
    ]
    return dashboard("agri-soil-moisture", "Soil Moisture Trend", "Soil moisture history and critical windows.", panels)


def climate() -> dict:
    panels = [
        panel(
            1,
            "timeseries",
            "Temperature (separate scale)",
            "SELECT received_at AS time, temperature AS \"temperature C\" FROM sensor_readings "
            "WHERE $__timeFilter(received_at) AND temperature IS NOT NULL ORDER BY received_at;",
            0, 0, w=12, h=10, unit="celsius",
        ),
        panel(
            2,
            "timeseries",
            "Relative humidity (separate scale)",
            "SELECT received_at AS time, humidity AS \"humidity %\" FROM sensor_readings "
            "WHERE $__timeFilter(received_at) AND humidity IS NOT NULL ORDER BY received_at;",
            12, 0, w=12, h=10, unit="percent",
            description="Humidity is plotted in its own panel to avoid mixing scales with temperature.",
        ),
        panel(
            3,
            "timeseries",
            "Heat index proxy (temperature above 32 C)",
            "SELECT received_at AS time, temperature FROM sensor_readings "
            "WHERE $__timeFilter(received_at) AND temperature > 32 ORDER BY received_at;",
            0, 10, w=24, h=8, unit="celsius",
        ),
    ]
    return dashboard("agri-temp-humidity", "Temperature and Humidity", "Climate readings with separate scales.", panels)


def pump_timeline() -> dict:
    panels = [
        panel(
            1,
            "state-timeline",
            "Pump state timeline",
            "SELECT occurred_at AS time, action AS state, source FROM actuator_events "
            "WHERE actuator = 'pump' AND $__timeFilter(occurred_at) ORDER BY occurred_at;",
            0, 0, w=24, h=10,
            description="State changes come from device acknowledgements.",
        ),
        panel(
            2,
            "table",
            "Recent actuator events",
            "SELECT occurred_at, device_id, actuator, action, status, source, command_id FROM actuator_events "
            "ORDER BY occurred_at DESC LIMIT 100;",
            0, 10, w=24, h=9, fmt="table",
        ),
    ]
    return dashboard("agri-pump-timeline", "Pump State Timeline", "Pump and actuator state history.", panels)


def irrigation_history() -> dict:
    panels = [
        panel(
            1,
            "timeseries",
            "Irrigation duration (seconds)",
            "SELECT started_at AS time, duration_seconds AS \"duration s\" FROM irrigation_history "
            "WHERE $__timeFilter(started_at) ORDER BY started_at;",
            0, 0, w=24, h=9, unit="s",
        ),
        panel(
            2,
            "table",
            "Irrigation sessions",
            "SELECT started_at, ended_at, duration_seconds, estimated_water_liters, trigger, device_id "
            "FROM irrigation_history ORDER BY started_at DESC LIMIT 100;",
            0, 9, w=24, h=10, fmt="table",
            description="Water volume is an estimate from configured flow rate x runtime.",
        ),
    ]
    return dashboard("agri-irrigation-history", "Irrigation History", "Recorded irrigation sessions.", panels)


def water_usage() -> dict:
    panels = [
        stat(
            1,
            "Estimated water, last 24 h (L)",
            "SELECT COALESCE(SUM(estimated_water_liters), 0) AS liters FROM irrigation_history "
            "WHERE started_at >= now() - interval '24 hours';",
            0, 0, w=8, unit="litre",
            description="ESTIMATE: assumed flow rate x pump runtime. Not a measured volume.",
        ),
        stat(
            2,
            "Estimated water, all time (L)",
            "SELECT COALESCE(SUM(estimated_water_liters), 0) AS liters FROM irrigation_history;",
            8, 0, w=8, unit="litre",
            description="ESTIMATE only.",
        ),
        stat(
            3,
            "Pump runtime, last 24 h (min)",
            "SELECT COALESCE(SUM(duration_seconds), 0) / 60.0 AS minutes FROM irrigation_history "
            "WHERE started_at >= now() - interval '24 hours';",
            16, 0, w=8, unit="min",
        ),
        panel(
            4,
            "timeseries",
            "Estimated water usage per hour",
            "SELECT date_trunc('hour', started_at) AS time, SUM(estimated_water_liters) AS \"estimated liters\" "
            "FROM irrigation_history WHERE $__timeFilter(started_at) GROUP BY 1 ORDER BY 1;",
            0, 4, w=24, h=10, unit="litre",
            description="ESTIMATE = configured flow rate (L/min) x pump runtime. No flow sensor is installed.",
        ),
    ]
    return dashboard(
        "agri-water-usage",
        "Estimated Water Usage",
        "Water usage ESTIMATES derived from configured flow rate and pump runtime - no flow meter data.",
        panels,
    )


def device_health() -> dict:
    panels = [
        panel(
            1,
            "table",
            "Device status",
            "SELECT device_id, online, last_seen, firmware_version, ip_address, rssi FROM device_status "
            "ORDER BY device_id;",
            0, 0, w=24, h=8, fmt="table",
        ),
        panel(
            2,
            "timeseries",
            "Sensor fault timeline (null readings)",
            "SELECT received_at AS time, "
            "CASE WHEN soil_moisture IS NULL THEN 1 ELSE 0 END AS soil_fault, "
            "CASE WHEN temperature IS NULL THEN 1 ELSE 0 END AS temp_fault "
            "FROM sensor_readings WHERE $__timeFilter(received_at) ORDER BY received_at;",
            0, 8, w=24, h=9,
            description="A value of 1 means the sensor was missing/invalid in that telemetry message.",
        ),
        panel(
            3,
            "table",
            "Automation recommendations",
            "SELECT created_at, device_id, rule, actuator, recommended_action, reason FROM automation_logs "
            "ORDER BY created_at DESC LIMIT 100;",
            0, 17, w=24, h=9, fmt="table",
        ),
    ]
    return dashboard("agri-device-health", "Device Health", "Device connectivity, sensor faults and automation logs.", panels)


def alerts_events() -> dict:
    panels = [
        panel(
            1,
            "table",
            "Open alerts",
            "SELECT created_at, device_id, severity, code, message FROM alerts "
            "WHERE resolved = false ORDER BY created_at DESC;",
            0, 0, w=24, h=8, fmt="table",
        ),
        panel(
            2,
            "table",
            "Resolved alerts",
            "SELECT created_at, resolved_at, device_id, severity, code, message FROM alerts "
            "WHERE resolved = true ORDER BY resolved_at DESC LIMIT 100;",
            0, 8, w=24, h=8, fmt="table",
        ),
        panel(
            3,
            "timeseries",
            "Alerts per hour by severity",
            "SELECT date_trunc('hour', created_at) AS time, COUNT(*) FILTER (WHERE severity = 'critical') AS critical, "
            "COUNT(*) FILTER (WHERE severity = 'warning') AS warning, COUNT(*) FILTER (WHERE severity = 'info') AS info "
            "FROM alerts WHERE $__timeFilter(created_at) GROUP BY 1 ORDER BY 1;",
            0, 16, w=24, h=9,
        ),
    ]
    return dashboard("agri-alerts", "Alerts and Events", "Alert history and event volume.", panels)


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    dashboards = [
        overview(),
        soil_trend(),
        climate(),
        pump_timeline(),
        irrigation_history(),
        water_usage(),
        device_health(),
        alerts_events(),
    ]
    for item in dashboards:
        path = OUTPUT_DIR / f"{item['uid']}.json"
        path.write_text(json.dumps(item, indent=2), encoding="utf-8")
        print(f"wrote {path.relative_to(OUTPUT_DIR.parent.parent.parent)}")


if __name__ == "__main__":
    main()
