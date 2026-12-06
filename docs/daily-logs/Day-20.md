# Day 20: Aquaculture Feeding/Aeration Advisory Engine & ESP32 Watchdog Protection

- **Date:** 06 December 2026
- **Phase:** Decision Support & Unattended Field Reliability (Python / Flask / Web UI / ESP32 C++)
- **Focus:** Implementing the rule-based Aquaculture Feeding & Aeration Advisory Engine ([`backend/advisory.py`](../../backend/advisory.py)), live advisory cards in the farmer dashboard, and hardware Task Watchdog (TWDT) fail-safe recovery across both ESP32 firmwares.

---

## 1. Aquaculture Feeding & Aeration Advisory Engine ([`backend/advisory.py`](../../backend/advisory.py))

Raw water numbers alone require experience to interpret; rural pond operators need clear daily decisions on **feed quantity** and **aerator runtime** (since feed accounts for ~60% of aquaculture operating costs):

| Water Condition | Aeration Guidance | Feeding Ration | Pond Care Recommendation |
| :--- | :--- | :---: | :--- |
| `DO < 3.0 mg/L` | **RUN_EMERGENCY_AERATORS** | **0% (STOP FEEDING)** | Halt feeding immediately; run all paddlewheels |
| `3.0 <= DO < 4.5 mg/L` | **RUN_PREVENTIVE_AERATION** | **50% (REDUCE)** | Build oxygen buffer before nighttime respiration |
| `Temp < 24°C` or `> 32°C` | Standby / Monitor | **50% (REDUCE)** | Prevent uneaten feed waste at slow/stressed metabolism |
| `pH < 6.5` | Standby / Monitor | **Check Risk** | Apply agricultural lime ($\text{CaCO}_3$) alkalinity buffer |
| `pH > 8.5` + `Temp > 28°C` | Partial Exchange / Aerate | **Monitor Ammonia** | Elevated un-ionized ammonia ($\text{NH}_3$) toxicity risk |

Exposed via `GET /api/advisory?node_id=1` in [`backend/app.py`](../../backend/app.py) and displayed in the live advisory card on [`dashboard/`](../../dashboard/).

---

## 2. Unattended Field Reliability: Hardware Task Watchdog (`node.ino` & `gateway.ino`)

Remote pond buoys cannot be manually power-cycled if a 1-Wire probe locks up or SPI bus stalls:

* **15-Second ESP32 TWDT (`esp_task_wdt`):**
  * [`firmware/node/node.ino`](../../firmware/node/node.ino) arms a 15-second hardware Task Watchdog Timer on boot, feeds it cleanly between each sensor/LoRa stage, and disarms it prior to `esp_deep_sleep_start()`.
  * Tracks `watchdogResetCount` in persistent `RTC_DATA_ATTR` memory and logs reset causes (`ESP_RST_TASK_WDT`, `ESP_RST_BROWNOUT`).
  * [`firmware/gateway/gateway.ino`](../../firmware/gateway/gateway.ino) continuously resets its 15-second watchdog inside `loop()`, automatically rebooting the farmhouse receiver within 15 seconds if the LoRa radio hangs.

---

## 3. Automated Test Verification ([`tests/test_backend.py`](../../tests/test_backend.py))

Added `test_aquaculture_advisory_engine_and_endpoint` verifying optimal 100% feeding, 0% stop-feeding under hypoxia, 50% ration reduction, lime tip generation on acidic water, and `/api/advisory` HTTP JSON responses.

---

## 4. Next Steps (Day 21)
* **Week 3 End-to-End Hardware/Firmware Verification & Calibration Checklist:** Generate a printable field-deployment SOP covering benchtop 3-point pH calibration, 24h bucket dunk leak test, LoRa range test, and pre-pond launch checklist.
