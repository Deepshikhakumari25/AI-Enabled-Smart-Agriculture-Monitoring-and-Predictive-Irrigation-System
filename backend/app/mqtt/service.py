import json
import logging
import queue
import threading
from collections.abc import Callable
from typing import Any

import paho.mqtt.client as mqtt

from app.config import Settings

logger = logging.getLogger(__name__)

MessageHandler = Callable[[str, dict[str, Any]], None]


class MqttUnavailable(RuntimeError):
    """Raised when a command cannot be published because the broker is down."""


class MqttService:
    """Thin paho-mqtt wrapper with a worker thread for message handling.

    Network callbacks never touch the database: they only enqueue messages,
    which a single worker thread processes in order.
    """

    def __init__(self, settings: Settings, handler: MessageHandler | None = None) -> None:
        self._settings = settings
        self._handler = handler
        self._client: mqtt.Client | None = None
        self._queue: queue.Queue[tuple[str, dict[str, Any]]] = queue.Queue(maxsize=1000)
        self._worker: threading.Thread | None = None
        self._running = threading.Event()
        self._connected = threading.Event()

    @property
    def is_connected(self) -> bool:
        return self._connected.is_set()

    @property
    def broker(self) -> str:
        return f"{self._settings.mqtt_host}:{self._settings.mqtt_port}"

    def start(self) -> None:
        if not self._settings.mqtt_enabled:
            logger.info("MQTT disabled by configuration (MQTT_ENABLED=false)")
            return
        if self._client is not None:
            return

        self._running.set()
        self._worker = threading.Thread(
            target=self._dispatch_loop, name="mqtt-dispatch", daemon=True
        )
        self._worker.start()

        client = mqtt.Client(
            mqtt.CallbackAPIVersion.VERSION2,
            client_id=self._settings.mqtt_client_id,
            protocol=mqtt.MQTTv311,
        )
        if self._settings.mqtt_username:
            client.username_pw_set(self._settings.mqtt_username, self._settings.mqtt_password)
        client.on_connect = self._on_connect
        client.on_disconnect = self._on_disconnect
        client.on_message = self._on_message
        client.reconnect_delay_set(min_delay=1, max_delay=30)

        self._client = client
        logger.info("connecting to MQTT broker %s", self.broker)
        client.connect_async(
            self._settings.mqtt_host,
            self._settings.mqtt_port,
            keepalive=self._settings.mqtt_keepalive,
        )
        client.loop_start()

    def stop(self) -> None:
        self._running.clear()
        self._connected.clear()
        if self._client is not None:
            try:
                self._client.disconnect()
            except Exception:  # noqa: BLE001 - shutdown must never raise
                logger.debug("MQTT disconnect failed", exc_info=True)
            self._client.loop_stop()
            self._client = None
        if self._worker is not None:
            self._worker.join(timeout=5)
            self._worker = None

    def publish(
        self, topic: str, payload: dict[str, Any], qos: int = 1, retain: bool = False
    ) -> bool:
        if self._client is None or not self.is_connected:
            return False
        info = self._client.publish(topic, json.dumps(payload), qos=qos, retain=retain)
        if info.rc != mqtt.MQTT_ERR_SUCCESS:
            logger.warning("MQTT publish failed rc=%s topic=%s", info.rc, topic)
            return False
        return True

    def publish_command(self, device_id: str, payload: dict[str, Any]) -> str:
        topic = f"{self._settings.mqtt_topic_prefix}/{device_id}/control"
        if not self.publish(topic, payload):
            raise MqttUnavailable("MQTT broker is not connected")
        return topic

    # -- paho callbacks -----------------------------------------------------
    def _on_connect(self, client, userdata, flags, reason_code, properties) -> None:
        if reason_code.is_failure:
            logger.warning("MQTT connection refused: %s", reason_code)
            return
        self._connected.set()
        prefix = self._settings.mqtt_topic_prefix
        for suffix in ("telemetry", "status", "actuators", "alerts"):
            client.subscribe(f"{prefix}/+/{suffix}", qos=1)
        logger.info("MQTT connected to %s, subscribed to %s/+/+", self.broker, prefix)

    def _on_disconnect(self, client, userdata, disconnect_flags, reason_code, properties) -> None:
        self._connected.clear()
        logger.warning("MQTT disconnected: %s", reason_code)

    def _on_message(self, client, userdata, message: mqtt.MQTTMessage) -> None:
        try:
            payload = json.loads(message.payload.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            logger.warning("discarding non-JSON MQTT message on %s", message.topic)
            return
        if not isinstance(payload, dict):
            logger.warning("discarding non-object MQTT payload on %s", message.topic)
            return
        try:
            self._queue.put_nowait((message.topic, payload))
        except queue.Full:
            logger.error("MQTT dispatch queue full, dropping message on %s", message.topic)

    def _dispatch_loop(self) -> None:
        while self._running.is_set():
            try:
                topic, payload = self._queue.get(timeout=0.5)
            except queue.Empty:
                continue
            if self._handler is None:
                continue
            try:
                self._handler(topic, payload)
            except Exception:  # noqa: BLE001 - one bad message must not kill the worker
                logger.exception("error while handling MQTT message on %s", topic)
