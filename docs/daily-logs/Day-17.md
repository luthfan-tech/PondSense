# Day 17: Multi-Node Pond Registry & Buoy Health Diagnostics

- **Date:** 04 December 2026
- **Phase:** Multi-Pond Fleet Management & Link/Battery Diagnostics (Python / Flask / Web UI)
- **Focus:** Adding a SQLite multi-node pond registry (`nodes`), live connectivity & RF/battery diagnostics endpoints (`/api/nodes`, `/api/diagnostics/<id>`), and a pond switcher in the farmer dashboard.

---

## 1. Multi-Node Pond Registry ([`backend/database.py`](../../backend/database.py))

Aquaculture farms typically operate multiple adjacent ponds (nursery, grow-out, broodstock) within range of a single farmhouse LoRa gateway. Today's update scales PondSense from single-node tracking to a multi-pond fleet:

* **`nodes` Table Schema:** Tracks `node_id`, human-readable `name`, `pond_type` (`Freshwater` / `Brackish`), `salinity_ppt`, `altitude_m`, and `last_seen` (UTC).
* **Automatic Node Discovery:** Receiving any telemetry packet in `insert_telemetry()` automatically updates `last_seen` and registers unseen buoy IDs without manual SQL commands.
* **Buoy Health Diagnostics Engine (`compute_node_health`):**
  * **Connectivity State:** Marks nodes `ONLINE` if `last_seen <= 300s` ago, or flags `STALE` if radio packets stop arriving (e.g., submerged antenna or depleted cell).
  * **18650 Battery SoC Estimation:** Maps `3.0V – 4.2V` to `0% – 100%` and flags `low_battery` below `3.45V`.
  * **LoRa RF Link Classification:** Categorizes RSSI into `STRONG` ($\ge -85\text{ dBm}$), `FAIR` ($\ge -100\text{ dBm}$), or `WEAK` ($< -100\text{ dBm}$).

---

## 2. REST API & Fleet Dashboard Upgrades

### A. Flask Endpoints ([`backend/app.py`](../../backend/app.py))
* `GET /api/nodes` — Returns all registered ponds with battery %, RF link quality, and connectivity status.
* `POST /api/nodes` — Registers or renames a pond (`node_id`, `name`, `pond_type`, `salinity_ppt`, `altitude_m`).
* `GET /api/diagnostics/<node_id>` — Exposes per-buoy hardware health, alert counts, and packet freshness.

### B. Multi-Pond Dashboard Switcher ([`dashboard/`](../../dashboard/))
* Interactive header selector (`#nodeSelect`) lets farmers switch seamlessly between ponds (`Pond #1`, `Pond #2`, etc.), updating live gauges, hypoxia alerts, turbidity descriptions, and Chart.js history tracks cleanly.
* Simulator support: `python serial_bridge.py --simulate --nodes 2` simulates multi-pond traffic immediately.

---

## 3. Automated Verification ([`tests/test_backend.py`](../../tests/test_backend.py))

Added unit and API integration tests covering battery SoC scaling, RSSI classification, stale timestamp detection, and Flask test client assertions on `/api/nodes` and `/api/diagnostics/<id>`.

---

## 4. Next Steps (Day 18)
* Add **CSV Telemetry Data Export & 24-Hour Shift Summary Reports** (`/api/telemetry/export` + dashboard Download CSV button) for pond managers and fisheries extension officers.
