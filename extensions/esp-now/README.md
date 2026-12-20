# Extension: ESP-NOW multi-node mesh

Status: **not implemented** (interface design only).

## Use case
Low-latency, low-power communication between several ESP32 nodes and a
gateway without a WiFi router. Useful for a cluster of sensors in one field.

## Architecture
```
soil node --ESP-NOW--> gateway ESP32 --WiFi/MQTT--> broker --> backend
```

## Interface
- Peer MAC addresses stored in configuration.
- Fixed-size binary packet (to stay within 250 bytes):

```cpp
struct EspNowPacket {
  uint8_t version;      // 1
  char device_id[16];
  uint16_t message_id;
  float soil_moisture;  // NAN when invalid
  float temperature;
  float humidity;
  float light_lux;
  uint32_t uptime_ms;
} __attribute__((packed));
```
- Gateway converts the packet to the standard JSON telemetry payload and
  publishes it, so backend, Node-RED and Grafana need no changes.

## Reliability
- ESP-NOW delivery callbacks with a retry queue.
- Message IDs for deduplication at the gateway.
- Gateway publishes a status topic for each node.

## Caveats
No built-in encryption unless ESP-NOW encryption is configured; pairing is by
MAC address. Keep the gateway and nodes on the same WiFi channel.
