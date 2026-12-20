"""Static Wokwi readiness validation (no simulation required).

Checks diagram.json structure, part references and that every firmware pin in
config.h is wired to the expected Wokwi part pin. Also checks wokwi.toml
against the built firmware artifacts.

Run from the repository root:
    python scripts/validate_wokwi_readiness.py
"""

from __future__ import annotations

import json
import pathlib
import re
import tomllib

ROOT = pathlib.Path(__file__).resolve().parent.parent


def main() -> None:
    diagram = json.loads((ROOT / "firmware/diagram.json").read_text(encoding="utf-8"))
    config = (ROOT / "firmware/include/config.h").read_text(encoding="utf-8")
    wokwi = tomllib.loads((ROOT / "firmware/wokwi.toml").read_text(encoding="utf-8"))

    lines: list[str] = []

    def out(text: str) -> None:
        lines.append(text)
        print(text)

    out("Wokwi readiness static validation")
    out("=" * 60)
    out(f"diagram version field: {diagram.get('version')!r} (Wokwi requires integer 1)")
    out(f"editor field: {diagram.get('editor')!r}")
    parts = {part["id"]: part["type"] for part in diagram["parts"]}
    out(f"parts: {len(diagram['parts'])}, unique ids: {len(parts) == len(diagram['parts'])}")

    required = [
        "wokwi-esp32-devkit-v1",
        "wokwi-dht22",
        "wokwi-potentiometer",
        "wokwi-photoresistor-sensor",
        "wokwi-led",
        "wokwi-resistor",
        "wokwi-pushbutton",
    ]
    for part_type in required:
        state = "present" if part_type in parts.values() else "MISSING"
        out(f"  part type {part_type}: {state}")

    bad: list[str] = []
    for connection in diagram["connections"]:
        for endpoint in connection[:2]:
            part = endpoint.split(":")[0]
            if part.startswith("$"):
                continue
            if part not in parts:
                bad.append(endpoint)
    out(f"connection endpoints referencing unknown parts: {bad or 'none'}")

    pins = {name: int(value) for name, value in re.findall(r"#define\s+(PIN_\w+)\s+(\d+)", config)}
    expected = {
        "PIN_SOIL_MOISTURE": ("soil", "SIG"),
        "PIN_DHT": ("dht", "SDA"),
        "PIN_LDR": ("ldr", "AO"),
        "PIN_PUMP_RELAY": ("r_pump", "1"),
        "PIN_FAN_RELAY": ("r_fan", "1"),
        "PIN_GROW_LIGHT_RELAY": ("r_light", "1"),
        "PIN_EMERGENCY_STOP": ("estop", "1.l"),
    }
    pairs = {frozenset((connection[0], connection[1])) for connection in diagram["connections"]}
    for macro, (part, pin) in expected.items():
        esp_endpoint = f"esp:D{pins[macro]}"
        target = f"{part}:{pin}"
        ok = frozenset((esp_endpoint, target)) in pairs
        out(f"  {macro}=GPIO{pins[macro]} <-> {target}: {'OK' if ok else 'MISMATCH'}")

    serial = {
        frozenset((connection[0], connection[1]))
        for connection in diagram["connections"]
        if "serialMonitor" in connection[0] + connection[1]
    }
    out(f"serial monitor wired: {'yes' if len(serial) == 2 else 'NO'}")

    out("")
    out("wokwi.toml")
    firmware = ROOT / "firmware" / wokwi["wokwi"]["firmware"]
    elf = ROOT / "firmware" / wokwi["wokwi"]["elf"]
    out(f"  firmware: {wokwi['wokwi']['firmware']} exists={firmware.exists()}")
    out(f"  elf: {wokwi['wokwi']['elf']} exists={elf.exists()}")
    out("")
    out("Note: part pin names were checked against public Wokwi example diagrams;")
    out("the simulation itself was NOT executed (no Wokwi CLI/account token).")

    target = ROOT / "screenshots/Testing/wokwi-readiness.txt"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    main()
