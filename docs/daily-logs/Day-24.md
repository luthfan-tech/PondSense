# Day 24: API Input Validation, CSV Hardening & Security Audit

- **Date:** 10 December 2026
- **Phase:** Security Hardening & API Reliability (Python / Flask)
- **Focus:** Eliminating unhandled 500 errors on invalid REST requests, enforcing strict integer/float bounds across API endpoints, neutralizing spreadsheet CSV formula injection, and hardening default Flask server headers & bind configuration.

---

## 1. Security & Reliability Fixes Implemented ([`backend/app.py`](../../backend/app.py))

Audited all Flask endpoints and identified five production-readiness gaps that were fixed cleanly today:

1. **Strict Input Validation (`_parse_int_arg` & `POST /api/nodes`):**
   * Enforces valid numeric ranges (`node_id`: `1–255`, `limit`: `1–500`, `hours`: `1–720`, `stale_sec`: `30–86400`, `salinity_ppt`: `0.0–50.0`, `altitude_m`: `0.0–6000.0`) and allow-listed `pond_type` values (`Freshwater`, `Brackish`, `Marine`).
   * Rejects malformed strings, out-of-range numbers, or empty pond names with clean **HTTP `400`** JSON responses instead of unhandled Python exceptions.
2. **CSV Formula Injection Neutralization (`_sanitize_csv_cell`):**
   * Escapes string fields starting with `=`, `+`, `-`, `@`, `\t`, or `\r` with a leading apostrophe (`'`) before writing rows in `/api/telemetry/export`, protecting Excel / LibreOffice / Google Sheets users from malicious cell payloads.
3. **Safe Server Defaults (`PONDSENSE_DEBUG=0`, `PONDSENSE_HOST=127.0.0.1`):**
   * Disabled Flask's interactive Werkzeug debugger by default on network-accessible binds so code execution cannot be exposed on farm LANs.
4. **Security Response Headers (`@app.after_request`):**
   * Automatically attaches `X-Content-Type-Options: nosniff`, `X-Frame-Options: SAMEORIGIN`, and `Referrer-Policy: no-referrer`.
5. **Proper Resource Status Codes:**
   * `POST /api/alerts/<id>/ack` now checks `cursor.rowcount` and returns **HTTP `404`** for nonexistent alert IDs, and `/api/*` 404s return structured JSON instead of HTML error pages.

---

## 2. Automated Security Verification ([`tests/test_backend.py`](../../tests/test_backend.py))

Added `test_api_input_validation_and_security_headers` verifying HTTP `400` rejections, HTTP `404` on missing alert IDs, security response headers, and `=CMD|...` formula neutralization in exported CSV streams.

---

## 3. Next Steps (Day 25)
* **Comprehensive User Documentation & Quick-Start Polish (`README.md` + `docs/architecture.md`):** Add full Quick-Start run instructions (`run_demo.bat`), REST API reference table, and updated architecture overview ahead of final Week 4 sign-off.
