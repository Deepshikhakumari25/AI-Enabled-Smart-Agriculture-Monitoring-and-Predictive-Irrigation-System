"""Static validation of the Node-RED dashboard flow.

Checks JSON structure, unique IDs, wire targets, config-node references,
MQTT topics and that every node type is a core node or a Dashboard 2.0 node.

Run from the repository root:
    python scripts/validate_nodered_flow.py
"""

from __future__ import annotations

import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
FLOW = ROOT / "frontend/nodered/flows.json"

CORE_TYPES = {
    "mqtt in",
    "mqtt out",
    "mqtt-broker",
    "json",
    "function",
    "inject",
    "http request",
    "change",
}

# Node types registered by @flowfuse/node-red-dashboard 1.41.0.
DASHBOARD_TYPES = {
    "ui-base",
    "ui-page",
    "ui-link",
    "ui-group",
    "ui-theme",
    "ui-form",
    "ui-text-input",
    "ui-number-input",
    "ui-file-input",
    "ui-button",
    "ui-button-group",
    "ui-dropdown",
    "ui-radio-group",
    "ui-slider",
    "ui-spacer",
    "ui-switch",
    "ui-text",
    "ui-table",
    "ui-chart",
    "ui-gauge",
    "ui-notification",
    "ui-audio",
    "ui-markdown",
    "ui-template",
    "ui-event",
    "ui-control",
    "ui-progress",
}

DOCUMENTED_TOPICS = {
    "farm/node1/telemetry",
    "farm/node1/status",
    "farm/node1/control",
    "farm/node1/actuators",
    "farm/node1/alerts",
}


def main() -> None:
    nodes = json.loads(FLOW.read_text(encoding="utf-8"))
    lines: list[str] = []

    def out(text: str) -> None:
        lines.append(text)
        print(text)

    out("Node-RED flow static validation")
    out("=" * 60)
    out(f"nodes: {len(nodes)}")

    ids = [node["id"] for node in nodes]
    out(f"unique ids: {len(ids) == len(set(ids))}")
    by_id = {node["id"]: node for node in nodes}

    unknown_types = sorted(
        {node["type"] for node in nodes} - CORE_TYPES - DASHBOARD_TYPES
    )
    out(f"unknown node types: {unknown_types or 'none'}")

    missing_wire_targets: list[str] = []
    for node in nodes:
        for output in node.get("wires", []):
            for target in output:
                if target not in by_id:
                    missing_wire_targets.append(f"{node['id']} -> {target}")
    out(f"wires pointing to missing nodes: {missing_wire_targets or 'none'}")

    missing_refs: list[str] = []
    for node in nodes:
        ref_fields = ["group", "ui", "page"]
        if node["type"] in ("mqtt in", "mqtt out"):
            ref_fields.append("broker")
        for ref_field in ref_fields:
            ref = node.get(ref_field)
            if isinstance(ref, str) and ref and ref not in by_id:
                missing_refs.append(f"{node['id']}.{ref_field} -> {ref}")
    out(f"config references to missing nodes: {missing_refs or 'none'}")

    types_used = {node["type"] for node in nodes}
    out(f"ui-base present: {'ui-base' in types_used}")
    out(f"ui-page present: {'ui-page' in types_used}")
    out(f"mqtt broker config present: {'mqtt-broker' in types_used}")

    topics = {
        node["topic"] for node in nodes if node["type"] in ("mqtt in", "mqtt out") and node.get("topic")
    }
    out(f"MQTT topics used: {sorted(topics)}")
    undocumented = topics - DOCUMENTED_TOPICS
    out(f"topics outside the documented set: {sorted(undocumented) or 'none'}")

    widgets = sorted(t for t in types_used if t.startswith("ui-") and t not in {"ui-base", "ui-page", "ui-group"})
    out(f"dashboard widgets: {widgets}")

    out("")
    out("Runtime note: the flow was NOT executed in a browser in this")
    out("environment; this is static validation only.")

    target = ROOT / "screenshots/Testing/nodered-flow-validation.txt"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    main()
