# Extension: LoRa connectivity

Status: **not implemented** (interface design only).

## Use case
Long-range, low-power links between field nodes and the farm gateway where
WiFi is not available.

## Architecture
```
field node (ESP32 + SX1276) --LoRa--> gateway (ESP32 + SX1276) --WiFi/MQTT--> broker
```

## Hardware interface
- LoRa module: SX1276/SX1278 (Ra-01/Ra-02), 868/915 MHz depending on region.
- Wiring (SPI): SCK GPIO18, MISO GPIO19, MOSI GPIO23, NSS GPIO5, RST GPIO14, DIO0 GPIO2.
- Antenna is mandatory; never power the radio without one.

## Protocol
Keep JSON telemetry but compress field names for LoRa payload limits
(51-222 bytes depending on spreading factor). Example:
```json
{"d":"node1","t":29.5,"h":65,"s":42,"l":450,"ts":"..."}
```
The gateway expands the payload and republishes to `farm/node1/telemetry`,
so the backend is unchanged.

## Reliability
- ACK at the LoRa layer, retry with backoff.
- Store-and-forward queue on the node when the gateway is unreachable.
- Add message IDs to deduplicate at the gateway.

## Caveats
Radio duty cycle, regional frequency regulations and antenna licensing must be
respected. LoRa bandwidth is far too low for live dashboard control; it is for
telemetry and slow commands.
