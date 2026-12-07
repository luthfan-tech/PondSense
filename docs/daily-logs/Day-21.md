# Day 21: Field Deployment SOP, Firmware Parity Checks & Week 3 Sign-Off

- **Date:** 07 December 2026
- **Phase:** Week 3 Completion — Verification, Calibration SOP & Pre-Launch Sign-Off
- **Focus:** Authoring the field deployment & 3-point calibration SOP ([`docs/deployment/field-deployment-sop.md`](../deployment/field-deployment-sop.md)), building a pre-launch system diagnostic check ([`backend/system_check.py`](../../backend/system_check.py)), and adding automated C++ node/gateway header parity tests.

---

## 1. Field Deployment & Calibration SOP ([`docs/deployment/field-deployment-sop.md`](../deployment/field-deployment-sop.md))

Prepared a structured 4-stage checklist for physical assembly and pond launch:
1. **Stage 1 — Hydrostatic Watertightness:** Silicone O-ring seating (`2.5 mm` cord in `Ø 120–126 mm` track), star-pattern M3 torque, and 24-hour `50 cm` bucket dunk test (`< 0.5 g` mass delta pass threshold).
2. **Stage 2 — 3-Point Benchtop pH Calibration:** Distilled rinse discipline between `6.86` (`CAL7`), `4.01` (`CAL4`), and `9.18` (`CAL9`) buffers plus NVS reboot persistence verification.
3. **Stage 3 — RF Link Walk-Test:** Confirming LoRa `865 MHz` (`SF9`) link quality (`RSSI >= -100 dBm`, `SNR > 0 dB`) across the pond embankment and validating hypoxia alerts.
4. **Stage 4 — Pond Mooring & Maintenance:** Anchoring through the `Ø 8.0 mm` bottom cage port with `1.5× pond depth` nylon slack and monthly biofilm wiping.

---

## 2. Automated Pre-Launch Parity & System Check ([`backend/system_check.py`](../../backend/system_check.py))

In dual-MCU RF projects (`node.ino` + `gateway.ino`), silently editing `BuoyTelemetryPacket` or `LORA_SPREAD_FACTOR` on one board causes unrecoverable `Packet size mismatch` errors in the field.

* **`parse_struct_fields()` & `parse_macro()`:** Automatically parse both [`firmware/node/config.h`](../../firmware/node/config.h) and [`firmware/gateway/config.h`](../../firmware/gateway/config.h) to guarantee exact `865E6` / `SF9` parity and identical 8-field packed struct layouts (`BuoyTelemetryPacket`).
* **Flask Route Verification:** Confirms `/api/health`, `/api/nodes`, `/api/telemetry/latest`, and `/api/advisory` all respond HTTP `200` on startup.
* **Test Integration ([`tests/test_firmware_parity.py`](../../tests/test_firmware_parity.py)):** Wired directly into the `unittest` suite.

---

## 3. Week 3 Milestone Summary

* Multi-point `4.01 / 6.86 / 9.18` pH calibration with NVS persistence + salinity/altitude DO solubility.
* Home Assistant MQTT auto-discovery & redundant SMS/webhook fallback alerts.
* Multi-node pond fleet registry & buoy health diagnostics (`ONLINE` / `STALE` / battery SoC / RF quality).
* 24-hour shift analytics & downloadable CSV spreadsheet export.
* Aquaculture feeding/aeration advisory engine + 15-second ESP32 Task Watchdog protection.
* Cross-MCU firmware parity verification & Field Deployment SOP.

---

## 4. Next Steps (Week 4 — Day 22)
* Begin **Final Polish, Demo Mode & Showcase Preparation**:
  * Build a **Live Demo Mode launcher** (`run_demo.bat` / `scripts/demo_runner.py`) that boots the backend server + realistic multi-pond simulator in one command and opens the dashboard automatically for viva / hackathon / portfolio demos.
