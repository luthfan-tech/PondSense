# PondSense REST API & Environment Reference

> **Base URL (Default):** `http://127.0.0.1:5000`  
> **Server Entry:** [`backend/app.py`](../backend/app.py)

---

## 1. Endpoints Overview

| Method | Endpoint | Query / Body Parameters | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/health` | — | Gateway status, telemetry record count, registered node count, ISM band |
| `GET` | `/api/nodes` | `stale_sec` (`30–86400`, default `300`) | All registered ponds with `ONLINE`/`STALE` status, battery %, RF link quality |
| `POST` | `/api/nodes` | JSON `{node_id (1–255), name (1–80 chars), pond_type, salinity_ppt, altitude_m}` | Register or update a pond node (`pond_type`: `Freshwater`, `Brackish`, `Marine`) |
| `GET` | `/api/diagnostics/<node_id>` | `stale_sec` (`30–86400`) | Detailed battery SoC, RSSI/SNR link class, and unacknowledged alert count |
| `GET` | `/api/telemetry/latest` | `node_id` (`1–255`, default `1`) | Most recent packet for the selected pond (returns safe standby stub if empty) |
| `GET` | `/api/telemetry/history` | `node_id` (`1–255`), `limit` (`1–500`, default `50`) | Chronological telemetry readings for Chart.js |
| `GET` | `/api/telemetry/summary` | `node_id` (`1–255`), `hours` (`1–720`, default `24`) | Min/max/avg DO, temperature, pH, turbidity, and hypoxia event count |
| `GET` | `/api/telemetry/export` | `node_id` (`1–255`), `hours` (`1–720`, default `24`) | Streams downloadable CSV (`pondsense_node_<id>_<hours>h.csv`) with formula escaping |
| `GET` | `/api/advisory` | `node_id` (`1–255`, default `1`) | Live aerator control, feeding ration %, and lime/exchange recommendations |
| `GET` | `/api/alerts` | `node_id` (optional, `1–255`) | Up to 10 unacknowledged hazard alerts |
| `POST` | `/api/alerts/<alert_id>/ack` | `alert_id >= 1` | Marks an alert acknowledged (returns `404` if nonexistent) |

---

## 2. Optional Environment Variables

| Variable | Default | Purpose |
| :--- | :--- | :--- |
| `PONDSENSE_HOST` | `127.0.0.1` | Bind host (`0.0.0.0` for farm LAN phone viewing) |
| `PONDSENSE_PORT` | `5000` | HTTP port for Flask server |
| `PONDSENSE_DEBUG` | `0` | Keep `0` in production / LAN deployments |
| `PONDSENSE_BOT_TOKEN` | `""` | Telegram Bot API token (falls back to console log if empty) |
| `PONDSENSE_CHAT_ID` | `""` | Target Telegram chat ID for overnight hypoxia alerts |
| `PONDSENSE_MQTT_BROKER` | `""` | MQTT / Home Assistant broker hostname (`[MQTT SIM]` if empty) |
| `PONDSENSE_ALERT_WEBHOOK_URL` | `""` | HTTP webhook URL for Fast2SMS / Twilio / ntfy fallback |
| `PONDSENSE_ALWAYS_WEBHOOK` | `0` | Set `1` to dispatch SMS/webhook alongside Telegram |
