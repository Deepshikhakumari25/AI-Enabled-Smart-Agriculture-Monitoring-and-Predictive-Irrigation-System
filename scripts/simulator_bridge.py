#!/usr/bin/env python3
"""ESP32 simulator bridge for local demos.

This is NOT hardware. It emulates the ESP32 node contract so that the rest of
the platform (MQTT -> FastAPI -> PostgreSQL -> dashboards) can be exercised
when the Wokwi simulator cannot reach the local broker. Every emitted value is
synthetic; none of it is a physical measurement.

The real ESP32 firmware lives in firmware/src and is simulated by Wokwi.

Usage:
    python scripts/simulator_bridge.py --host localhost --port 1883
"""

from __future__ import annotations

import argparse
import json
import math
import random
import signal
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone

import paho.mqtt.client as mqtt


def iso_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


@dataclass
class NodeState:
    device_id: str = "node1"
    soil: float = 55.0
    temperature: float = 26.0
    humidity: float = 60.0
    light: float = 700.0
    pump: bool = False
    fan: bool = False
    grow_light: bool = False
    manual_mode: bool = False
    emergency: bool = False
    soil_on: float = 30.0
    soil_off: float = 65.0
    temp_on: float = 32.0
    temp_off: float = 28.0
    light_on: float = 300.0
    light_off: float = 500.0
    pump_max_runtime_s: int = 300
    pump_started: float | None = None
    cooldown_until: float = 0.0
    sensor_fault: bool = False
    scenario: str = "normal"
    pending_acks: list[dict] = field(default_factory=list)
    seen_commands: list[str] = field(default_factory=list)

    # -- environment model (synthetic) ----------------------------------
    def step(self, dt: float, t: float) -> None:
        self.temperature = 26 + 4 * math.sin(t / 600) + random.uniform(-0.4, 0.4)
        self.humidity = clamp(
            62 - (self.temperature - 26) * 2 + random.uniform(-1, 1), 20, 100
        )
        self.light = max(0, 600 + 500 * math.sin(t / 900) + random.uniform(-40, 40))
        if self.scenario == "dry":
            self.soil = clamp(self.soil - 0.5 * dt, 0, 100)
        elif self.scenario == "wet":
            self.soil = clamp(self.soil + 0.5 * dt, 0, 100)
        elif self.scenario == "sensor-fault":
            self.sensor_fault = True
        else:
            drying = (
                0.02
                + max(0.0, self.temperature - 20) * 0.002
                + self.light * 0.000005
            ) * dt
            refill = 1.5 * dt if self.pump else 0.0
            self.soil = clamp(self.soil - drying + refill, 0, 100)

        if self.emergency:
            self._set_pump(False, t, "emergency")
            self.fan = False
            self.grow_light = False
            return

        if not self.manual_mode:
            desired = self.pump
            if self.soil < self.soil_on:
                desired = True
            elif self.soil > self.soil_off:
                desired = False
            self._set_pump(desired, t, "automation")

            if self.temperature > self.temp_on:
                self.fan = True
            elif self.temperature < self.temp_off:
                self.fan = False

            if self.light < self.light_on:
                self.grow_light = True
            elif self.light > self.light_off:
                self.grow_light = False

        # Safety: maximum pump runtime and cooldown.
        if (
            self.pump
            and self.pump_started is not None
            and t - self.pump_started > self.pump_max_runtime_s
        ):
            self._set_pump(False, t, "max runtime exceeded")

    def _set_pump(self, on: bool, t: float, reason: str) -> None:
        if on == self.pump:
            return
        if on and t < self.cooldown_until:
            return
        self.pump = on
        if on:
            self.pump_started = t
        else:
            self.pump_started = None
            self.cooldown_until = t + 20  # shortened cooldown for the demo
        self.pending_acks.append(
            {
                "actuator": "pump",
                "state": "on" if on else "off",
                "status": "ack",
                "reason": reason,
            }
        )

    # -- command handling (mirrors firmware semantics) -----------------
    def handle_command(self, payload: dict) -> None:
        command_id = str(payload.get("command_id", ""))
        command_type = payload.get("type", "")
        if not command_id or not command_type:
            return
        if command_id in self.seen_commands:
            print(f"[SIM] duplicate command ignored: {command_id}")
            return
        self.seen_commands = (self.seen_commands + [command_id])[-8:]
        now = time.monotonic()

        def ack(actuator: str, state: str, status: str = "ack", reason: str = "") -> None:
            self.pending_acks.append(
                {
                    "actuator": actuator,
                    "state": state,
                    "status": status,
                    "reason": reason,
                    "command_id": command_id,
                }
            )

        if command_type == "mode":
            mode = payload.get("mode")
            if mode in ("auto", "manual"):
                self.manual_mode = mode == "manual"
                ack("all", mode)
            else:
                ack("all", str(mode), "rejected", "invalid mode")
        elif command_type == "emergency":
            self.emergency = payload.get("action") != "clear"
            ack("all", "off", "ack", "emergency stop" if self.emergency else "emergency cleared")
        elif command_type == "config":
            thresholds = payload.get("thresholds", {})
            self.soil_on = float(thresholds.get("soil_on", self.soil_on))
            self.soil_off = float(thresholds.get("soil_off", self.soil_off))
            self.temp_on = float(thresholds.get("temperature_on", self.temp_on))
            self.temp_off = float(thresholds.get("temperature_off", self.temp_off))
            self.light_on = float(thresholds.get("light_on", self.light_on))
            self.light_off = float(thresholds.get("light_off", self.light_off))
            self.pump_max_runtime_s = int(
                thresholds.get("pump_max_runtime_s", self.pump_max_runtime_s)
            )
            ack("all", "config")
        elif command_type == "actuator":
            actuator = payload.get("actuator")
            action = payload.get("action")
            if not self.manual_mode:
                ack(str(actuator), str(action), "rejected", "device is in automatic mode")
                return
            on = action == "on"
            if actuator == "pump":
                self._set_pump(on, now, "manual")
            elif actuator == "fan":
                self.fan = on
            elif actuator == "grow_light":
                self.grow_light = on
            else:
                ack(str(actuator), str(action), "rejected", "unknown actuator")
                return
            ack(str(actuator), str(action))
        else:
            ack("all", "unknown", "rejected", "unsupported type")


class SimulatorBridge:
    def __init__(self, args: argparse.Namespace) -> None:
        self.args = args
        self.state = NodeState(device_id=args.device, scenario=args.scenario)
        self.state.soil = args.initial_soil
        self.running = True
        self.client = mqtt.Client(
            mqtt.CallbackAPIVersion.VERSION2, client_id=f"sim-bridge-{args.device}"
        )
        self.client.on_connect = self._on_connect
        self.client.on_message = self._on_message
        self.client.will_set(
            f"farm/{args.device}/status",
            json.dumps({"device_id": args.device, "online": False}),
            qos=1,
            retain=True,
        )

    def publish(self, suffix: str, payload: dict, retain: bool = False) -> None:
        self.client.publish(
            f"farm/{self.args.device}/{suffix}", json.dumps(payload), qos=1, retain=retain
        )

    def _on_connect(self, client, userdata, flags, reason_code, properties):
        if reason_code.is_failure:
            print(f"[SIM] MQTT connection failed: {reason_code}")
            return
        print(f"[SIM] connected to {self.args.host}:{self.args.port}")
        client.subscribe(f"farm/{self.args.device}/control", qos=1)

    def _on_message(self, client, userdata, message):
        try:
            payload = json.loads(message.payload.decode())
        except (UnicodeDecodeError, json.JSONDecodeError):
            print("[SIM] invalid command JSON")
            return
        if isinstance(payload, dict):
            self.state.handle_command(payload)

    def run(self) -> None:
        self.client.connect(self.args.host, self.args.port, keepalive=30)
        self.client.loop_start()
        print("=" * 70)
        print(" SIMULATOR BRIDGE - SYNTHETIC DATA, NOT PHYSICAL HARDWARE")
        print(f" device={self.args.device} scenario={self.args.scenario}")
        print("=" * 70)
        started = time.monotonic()
        last_telemetry = 0.0
        last_status = 0.0
        try:
            while self.running:
                now = time.monotonic()
                elapsed = now - started
                dt = min(1.0, self.args.interval)
                self.state.step(dt, elapsed)

                if now - last_telemetry >= self.args.interval:
                    last_telemetry = now
                    fault = self.state.sensor_fault
                    telemetry = {
                        "device_id": self.state.device_id,
                        "temperature": round(self.state.temperature, 1),
                        "humidity": round(self.state.humidity, 1),
                        "soil_moisture": None if fault else round(self.state.soil, 1),
                        "light_intensity": round(self.state.light),
                        "timestamp": iso_now(),
                        "firmware_version": "sim-bridge-1.0",
                        "faults": ["soil_moisture"] if fault else [],
                    }
                    self.publish("telemetry", telemetry)
                    print(
                        f"[SIM] telemetry soil={telemetry['soil_moisture']} "
                        f"temp={telemetry['temperature']} light={telemetry['light_intensity']} "
                        f"pump={self.state.pump}"
                    )

                if now - last_status >= 30:
                    last_status = now
                    self.publish(
                        "status",
                        {
                            "device_id": self.state.device_id,
                            "online": True,
                            "firmware_version": "sim-bridge-1.0",
                            "ip_address": "simulated",
                            "rssi": -55,
                            "timestamp": iso_now(),
                        },
                        retain=True,
                    )

                while self.state.pending_acks:
                    ack = self.state.pending_acks.pop(0)
                    payload = {
                        "device_id": self.state.device_id,
                        "timestamp": iso_now(),
                        **ack,
                    }
                    self.publish("actuators", payload)
                    print(f"[SIM] ack {payload}")

                time.sleep(0.2)
        finally:
            self.publish(
                "status",
                {"device_id": self.state.device_id, "online": False, "timestamp": iso_now()},
                retain=True,
            )
            time.sleep(0.2)
            self.client.loop_stop()
            self.client.disconnect()


def main() -> None:
    parser = argparse.ArgumentParser(description="ESP32 simulator bridge (synthetic data)")
    parser.add_argument("--host", default="localhost")
    parser.add_argument("--port", type=int, default=1883)
    parser.add_argument("--device", default="node1")
    parser.add_argument("--interval", type=float, default=2.0, help="telemetry period in seconds")
    parser.add_argument("--initial-soil", type=float, default=55.0)
    parser.add_argument(
        "--scenario", choices=["normal", "dry", "wet", "sensor-fault"], default="normal"
    )
    args = parser.parse_args()

    bridge = SimulatorBridge(args)

    def stop(*_args) -> None:
        bridge.running = False

    signal.signal(signal.SIGINT, stop)
    bridge.run()


if __name__ == "__main__":
    main()
