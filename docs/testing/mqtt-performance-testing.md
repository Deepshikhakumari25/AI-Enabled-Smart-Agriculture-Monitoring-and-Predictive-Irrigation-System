# MQTT and API Performance Testing

## 1. Purpose

Measure message delivery, API latency and database write throughput of the
platform on the development machine. These are **laptop-scale** numbers, not
production benchmarks.

## 2. Environment

| Item | Value |
| --- | --- |
| OS | Windows 11 |
| Python | 3.14 (virtual environment) |
| Database | SQLite (temporary file) - PostgreSQL was not available |
| MQTT broker | Aedes 0.51 development broker (Mosquitto binary blocked by the machine's Application Control policy) |
| Backend | uvicorn, single worker, localhost |
| Transport | plain TCP, no TLS |

## 3. Method

`tests/performance/test_api_performance.py`:

- 50 sequential HTTP requests for `/health` and `/api/v1/sensors/history`.
- 20 telemetry messages published with QoS 1; the test polls the history API
  until all 20 are persisted and reports end-to-end messages/second.
- p95 is the 95th percentile of measured latencies.

Run:

```powershell
$env:AGRI_BASE_URL="http://127.0.0.1:8020"
$env:MQTT_PORT="18840"
.\.venv\Scripts\python.exe -m pytest tests\performance -q -s
```

## 4. Results (executed)

| Metric | Run 1 | Run 2 | Run 3 (Part 1.5, latest) |
| --- | --- | --- | --- |
| /health mean latency | 26.3 ms | 13.4 ms | 14.3 ms |
| /health p95 | 36.6 ms | 25.8 ms | 24.7 ms |
| /health max | 100.7 ms | 28.0 ms | 65.3 ms |
| /sensors/history mean | 28.9 ms | 6.1 ms | 16.9 ms |
| /sensors/history p95 | 44.0 ms | 18.3 ms | 31.6 ms |
| MQTT -> DB throughput | 38.2 msg/s | 72.0 msg/s | 71.8 msg/s |

The three runs used the same code. The spread shows how sensitive a laptop is
to background load, which is exactly why these numbers must not be advertised
as production capacity. Run 3 is stored in
`screenshots/Testing/performance-pytest.txt`.

## 5. Interpretation

- API latency is dominated by HTTP overhead on localhost, not the database.
- Telemetry ingestion is asynchronous: the MQTT callback enqueues, the worker
  persists. Throughput is therefore bounded by the single database writer.
- PostgreSQL will add network and fsync latency; re-measure after deployment.
- No reconnection benchmark is reported: the shared environment terminated
  background node processes, so a clean stop/start cycle could not be
  scripted reliably. Disconnection was observed in the backend logs and the
  client is configured for automatic reconnect with backoff
  (`reconnect_delay_set`, `connect_async`, `loop_start`).

## 6. Not measured

- TLS throughput
- Long-running soak test
- Multiple concurrent publishers
- Dashboard freshness (Node-RED and Grafana could not be run here)
