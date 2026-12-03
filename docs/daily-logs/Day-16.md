# Day 16: Gateway MQTT / Home Assistant Integration & SMS/Webhook Fallback Alerts

- **Date:** 03 December 2026
- **Phase:** Telemetry Interoperability & Alert Redundancy (Python / MQTT / Webhooks)
- **Focus:** Integrating Home Assistant MQTT Auto-Discovery publishing ([`backend/mqtt_publisher.py`](../../backend/mqtt_publisher.py)) and resilient SMS/Webhook emergency fallback alerts ([`backend/sms_webhook_alerts.py`](../../backend/sms_webhook_alerts.py)) into the farmhouse serial gateway bridge.

---

## 1. Gateway MQTT & Home Assistant Auto-Discovery ([`backend/mqtt_publisher.py`](../../backend/mqtt_publisher.py))

To let tech-savvy farms, aquaculture co-ops, and research stations connect PondSense seamlessly to existing dashboards or pump-automation relays, the gateway bridge now emits standard MQTT messages:

* **State Topic:** `pondsense/node/<node_id>/telemetry` (retained JSON packet).
* **Home Assistant MQTT Auto-Discovery (`homeassistant/sensor/pondsense_<id>_<metric>/config`):** Automatically registers 6 entities per buoy with zero manual YAML configuration:
  * Dissolved Oxygen (`mg/L`)
  * Water pH (`pH`)
  * Water Temperature (`°C`)
  * Turbidity (`NTU`)
  * Buoy Battery (`V`)
  * LoRa Signal RSSI (`dBm`)
* **Zero-Crash Offline Fallback:** When `PONDSENSE_MQTT_BROKER` is unset (or `paho-mqtt` is absent in minimal setups), the module gracefully logs `[MQTT SIM]` frames without interrupting SQLite logging or alerts.

---

## 2. Redundant SMS / Webhook Emergency Escalation ([`backend/sms_webhook_alerts.py`](../../backend/sms_webhook_alerts.py))

Rural ponds often experience flaky internet or farmers using basic feature phones without Telegram:

```
[ Critical Hypoxia: DO < 3.0 mg/L ]
              │
              ▼
[ dispatch_emergency_alert() in serial_bridge.py ]
       ├── Primary: Telegram Bot Push (telegram_alerts.py)
       │        └── Succeeds ➔ Done (unless PONDSENSE_ALWAYS_WEBHOOK=1)
       └── Escalation on Failure / Opt-In:
                └── SMS / HTTP JSON Webhook (sms_webhook_alerts.py)
                      └── Fast2SMS / Twilio / ntfy / GSM Relay
```

* **5-Minute Cooldown Guard:** Prevents alert storms across both Telegram and SMS/Webhook channels.
* **Compact SMS Summary:** Generates concise plain-text summaries (`PONDSENSE CRITICAL: Pond #1 DO Crash = 2.35 mg/L. Start aerator`).

---

## 3. End-to-End Pipeline & Test Verification

Expanded [`tests/test_backend.py`](../../tests/test_backend.py) to cover MQTT discovery payloads, offline MQTT simulation, SMS/webhook formatting, and full `serial_bridge.process_telemetry_line()` ingestion.

```bash
python -m unittest discover -s tests -v
```

---

## 4. Next Steps (Day 17)
* Build a **Multi-Node Pond Registry & Sensor Health Diagnostics View** in the Flask API and mobile dashboard (supporting multiple ponds/buoys on one gateway, battery discharge curve warnings, and stale-node offline detection).
