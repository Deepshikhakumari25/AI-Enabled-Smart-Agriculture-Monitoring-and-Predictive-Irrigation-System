"""Validate Grafana dashboards and provisioning against the database schema.

- every dashboard JSON parses and has required fields
- datasource UIDs match the provisioning file
- provisioning YAML parses
- every SQL table/column referenced exists in the SQLAlchemy schema

Run from the repository root:
    python scripts/validate_grafana_assets.py
"""

from __future__ import annotations

import json
import os
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
DASHBOARDS = ROOT / "frontend/grafana/dashboards"
PROVISIONING = ROOT / "infrastructure/grafana/provisioning"

os.environ.setdefault("DATABASE_URL", "sqlite+pysqlite:///./schema-check.db")
sys.path.insert(0, str(ROOT / "backend"))

from app.database.session import Base  # noqa: E402
import app.models  # noqa: E402,F401


def schema() -> dict[str, set[str]]:
    return {
        table.name: {column.name for column in table.columns}
        for table in Base.metadata.sorted_tables
    }


def main() -> None:
    import yaml

    lines: list[str] = []

    def out(text: str) -> None:
        lines.append(text)
        print(text)

    tables = schema()
    out("Grafana asset validation")
    out("=" * 60)
    out(f"schema tables: {sorted(tables)}")

    datasources = yaml.safe_load(
        (PROVISIONING / "datasources/postgres.yml").read_text(encoding="utf-8")
    )
    datasource_uids = {item["uid"] for item in datasources["datasources"]}
    out(f"provisioned datasource uids: {sorted(datasource_uids)}")

    provider = yaml.safe_load(
        (PROVISIONING / "dashboards/dashboards.yml").read_text(encoding="utf-8")
    )
    out(f"provisioning path: {provider['providers'][0]['options']['path']}")

    files = sorted(DASHBOARDS.glob("*.json"))
    out(f"dashboard files: {len(files)}")

    known_columns = {column for columns in tables.values() for column in columns}
    problems: list[str] = []
    queries = 0

    for path in files:
        try:
            dashboard = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            problems.append(f"{path.name}: invalid JSON: {exc}")
            continue
        for field in ("uid", "title", "panels", "schemaVersion"):
            if field not in dashboard:
                problems.append(f"{path.name}: missing field {field}")
        for panel in dashboard.get("panels", []):
            if "gridPos" not in panel or "title" not in panel:
                problems.append(f"{path.name}: panel {panel.get('id')} missing gridPos/title")
            for target in panel.get("targets", []):
                datasource = target.get("datasource", {})
                if datasource.get("uid") not in datasource_uids:
                    problems.append(
                        f"{path.name}: panel '{panel['title']}' uses unknown datasource uid "
                        f"{datasource.get('uid')}"
                    )
                sql = target.get("rawSql", "")
                queries += 1
                cleaned = re.sub(r"\$__timeFilter\((\w+)\)", r"\1 >= '2000-01-01'", sql)
                referenced = set(
                    re.findall(
                        r"\b(?:FROM|JOIN)\s+([a-z_][a-z0-9_]*)", cleaned, flags=re.IGNORECASE
                    )
                )
                for table in referenced:
                    if table not in tables:
                        problems.append(
                            f"{path.name}: panel '{panel['title']}' references unknown table "
                            f"'{table}'"
                        )
                # Remove quoted aliases before tokenizing bare identifiers.
                unquoted = re.sub(r'"[^"]*"', " ", cleaned)
                for token in set(re.findall(r"\b[a-z_][a-z0-9_]*\b", unquoted.lower())):
                    if token in known_columns and not any(
                        token in tables.get(table, set()) for table in referenced
                    ):
                        problems.append(
                            f"{path.name}: panel '{panel['title']}' uses column '{token}' "
                            f"not present in referenced tables {sorted(referenced)}"
                        )

    out(f"SQL queries checked: {queries}")
    out(f"problems: {len(problems)}")
    for problem in problems:
        out(f"  - {problem}")
    if not problems:
        out("All dashboard tables/columns exist in the ORM schema.")

    out("")
    out("Runtime note: Grafana was NOT executed in this environment")
    out("(Docker daemon unavailable). This is static validation only.")

    target = ROOT / "screenshots/Testing/grafana-validation.txt"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    main()
