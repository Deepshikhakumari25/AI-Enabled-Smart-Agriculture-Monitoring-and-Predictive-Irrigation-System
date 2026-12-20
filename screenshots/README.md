# Screenshots and Evidence

Genuine screenshots are only added when the corresponding UI actually ran.
Nothing here is mocked up or generated.

## Present (text evidence)

`screenshots/Testing/` contains fresh command output with exit codes from the
Part 1.5 verification run:

| File | Content |
| --- | --- |
| backend-pytest.txt | 47 backend tests passed |
| integration-pytest.txt | 5 MQTT integration tests passed (Aedes broker) |
| performance-pytest.txt | API latency + MQTT->DB throughput |
| firmware-build.txt | ESP32 build SUCCESS |
| firmware-native-tests.txt | Native tests did NOT run; no host g++ |
| wokwi-readiness.txt | Static Wokwi diagram/pin validation |
| nodered-flow-validation.txt | Static Node-RED flow validation |
| grafana-validation.txt | Static Grafana dashboard/SQL validation |
| postgres-migration.txt | Offline PostgreSQL DDL generation |
| tooling-probes.txt | Docker/Wokwi/compiler/Postgres availability |

## Pending (cannot be captured on this machine)

| Folder | Intended content | Blocker |
| --- | --- | --- |
| Wokwi/ | Virtual circuit running | No Wokwi CLI/account token |
| Serial-Monitor/ | ESP32 serial output | Wokwi not executed |
| Node-RED/ | Dashboard in a browser | Dashboard palette did not register; node process terminated by the environment |
| Grafana/ | Dashboards | Docker daemon unavailable; no PostgreSQL |
| MQTT/ | Broker/UI capture | Broker UI not used; logs exist as text |
| LinkedIn/ | Marketing graphic | Part 2 |
| Instagram/ | Marketing graphic | Part 2 |

No placeholder image is created for a service that did not run. See
`docs/finalization/part-1.5-readiness-report.md` for the full status.
