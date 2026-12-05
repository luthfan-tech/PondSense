# Day 18: CSV Telemetry Export & 24-Hour Shift Summary Reports

- **Date:** 05 December 2026
- **Phase:** Aquaculture Reporting & Data Portability (Python / SQLite / Flask / Web UI)
- **Focus:** Adding SQLite 24-hour shift analytics (`get_telemetry_summary`), downloadable CSV log exports (`/api/telemetry/export`), and an interactive summary strip + export button on the farmer dashboard.

---

## 1. Shift Analytics & Telemetry Export ([`backend/database.py`](../../backend/database.py), [`backend/app.py`](../../backend/app.py))

Aquaculture extension officers, feed consultants, and pond managers frequently review overnight trends in Excel or Google Sheets to correlate aeration schedules and feed conversion ratios (FCR) with water quality:

* **Aggregated Shift Summary (`GET /api/telemetry/summary?node_id=1&hours=24`):**
  * Computes `sample_count`, `min_do` / `max_do` / `avg_do`, water temperature range, pH range, peak turbidity, minimum battery voltage, and **hypoxia event count** (`dissolved_oxygen < 3.0 mg/L`) over the requested UTC window.
* **One-Click CSV Export (`GET /api/telemetry/export?node_id=1&hours=24`):**
  * Streams chronological telemetry rows directly as `text/csv` with `Content-Disposition: attachment; filename="pondsense_node_<id>_<hours>h.csv"`.
  * Standard spreadsheet columns: `timestamp_utc`, `node_id`, `message_id`, `water_temp_c`, `ph`, `turbidity_ntu`, `dissolved_oxygen_mg_l`, `battery_voltage_v`, `rssi_dbm`, `snr_db`, `status`.

---

## 2. Dashboard Summary Strip & Download Action ([`dashboard/`](../../dashboard/))

Updated [`dashboard/index.html`](../../dashboard/index.html), [`dashboard/styles.css`](../../dashboard/styles.css), and [`dashboard/app.js`](../../dashboard/app.js) with:
* **`⬇ Export 24h CSV` Button:** Downloads the active pond's CSV spreadsheet straight from the chart header.
* **24-Hour Shift Summary Cards:** Displays live `24h Samples`, `Min / Avg DO`, `Temp Range`, `pH Range`, and color-coded `Hypoxia Events`.

---

## 3. Automated Test Verification ([`tests/test_backend.py`](../../tests/test_backend.py))

Added `test_24h_summary_and_csv_export_endpoints` verifying SQL aggregation accuracy, `/api/telemetry/summary` JSON output, and `/api/telemetry/export` MIME headers + CSV payload rows.

---

## 4. Next Steps (Day 19)
* Add **Feeding & Aeration Advice Engine + Firmware Watchdog / Calibration Audit** (`firmware/node/node.ino` + backend advisory guidance) so PondSense recommends feeding pause / aerator runtimes based on real-time temperature and DO trends.
