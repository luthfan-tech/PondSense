# Day 14: Mid-Project Comprehensive Systems Review & Technical Audit

- **Date:** 01 December 2026
- **Phase:** Week 2 Milestone Review & Cross-Subsystem Audit
- **Focus:** Conducting the mid-project technical audit across all four engineering pillars (Mechanical CAD, Embedded Node Firmware, Base Gateway & Power Hardware, and Backend/Dashboard Software) alongside BOM cost reconciliation.

---

## 1. The 4-Pillar Engineering Audit

At the completion of Week 2, all four core subsystems of **PondSense** have been designed, documented, and integrated across the repository:

```
       [ 1. MECHANICAL CAD ]           [ 2. EMBEDDED FIRMWARE ]
       ├── Conical Flotation Hull      ├── 1-Wire DS18B20 Temp
       ├── Top Solar Lid (O-Ring)      ├── Nernst Comp. pH Driver
       ├── Submerged Sensor Cage       ├── TS-300B Optical Turbidity
       └── Internal Sled Chassis       └── SX1276 LoRa 865MHz + Sleep
                     │                               │
                     └───────────────┬───────────────┘
                                     │
                     ┌───────────────┴───────────────┐
                     ▼                               ▼
       [ 3. HARDWARE & GATEWAY ]       [ 4. WEB & DATA PIPELINE ]
       ├── Solar TP4056 Power Rail     ├── Flask REST API Server
       ├── Anti-Corrosion Power Gate   ├── SQLite Database Engine
       ├── 24/7 Gateway Receiver       ├── Responsive Mobile Dashboard
       └── Emergency Piezo Alarm       └── Telegram Push Notifications
```

| Engineering Pillar | Verified Repository Deliverables | Audit Status |
| :--- | :--- | :---: |
| **1. Mechanical CAD & Manufacturing** | 4 discrete parametric parts modeled in Fusion 360 (`PondSense_Solar_Lid`, `PondSense_Main_Hull`, `PondSense_Sensor_Cage`, `PondSense_Internal_Sled`), Section Analysis cutaway verified, and PETG watertight slicing specification authored in [`docs/manufacturing/3d-printing-guide.md`](../manufacturing/3d-printing-guide.md). | **Complete** ✅ |
| **2. Buoy Node Firmware** | Modular ESP32 C++ drivers in [`firmware/node/`](../../firmware/node/) (`config.h`, `temp_sensor.h`, `ph_sensor.h`, `turbidity_sensor.h`, `lora_radio.h`, `node.ino`) with CRC16-CCITT, Benson-Krause DO saturation, Nernst pH compensation, and RTC deep sleep. | **Complete** ✅ |
| **3. Hardware & Base Gateway** | Electrical power tree & AO3401A anti-electrolysis power gate documented in [`docs/hardware/electrical-schematics.md`](../hardware/electrical-schematics.md); 24/7 gateway RX bridge and emergency hypoxia buzzer implemented in [`firmware/gateway/`](../../firmware/gateway/). | **Complete** ✅ |
| **4. Backend, UI & QA Tests** | SQLite persistence ([`backend/database.py`](../../backend/database.py)), USB serial bridge + simulator ([`backend/serial_bridge.py`](../../backend/serial_bridge.py)), Flask REST API ([`backend/app.py`](../../backend/app.py)), Telegram dispatcher ([`backend/telegram_alerts.py`](../../backend/telegram_alerts.py)), responsive web UI ([`dashboard/`](../../dashboard/)), and 8-test `unittest` suite ([`tests/`](../../tests/)). | **Complete** ✅ |

---

## 2. Printable Enclosure vs. COTS Hardware Boundary

A key architectural clarification recorded during Week 2 manufacturing review:
* **Custom 3D Printed (PETG):** Only the mechanical body and structural mounts (Lid, Conical Hull, Sensor Cage, and Internal Electronics Sled) are fabricated via FDM 3D printing.
* **Commercial Off-The-Shelf (COTS):** Electronic modules (ESP32 DevKit, SX1276 LoRa, TP4056, 18650 Li-ion cell, solar panel, PG7 glands, and probes) are sourced directly and mounted onto the Internal Electronics Sled.

---

## 3. Bill of Materials (BOM) Cost Audit

Reconciled against [`docs/bom/bill-of-materials.md`](../bom/bill-of-materials.md):

| Component | Sourcing Channel (India) | Est. Price (INR) |
| :--- | :--- | :---: |
| ESP32-WROOM-32 (30-pin DevKit) | ROBU.in | ₹380 |
| SX1276 / Ra-02 LoRa Module (865 MHz) | ROBU.in / Evelta | ₹350 |
| DS18B20 Waterproof Temp Probe | ROBU.in | ₹95 |
| TS-300B Analog Turbidity Module | QuartzComponents | ₹240 |
| Analog pH Sensor Kit v1.1 | ROBU.in | ₹520 |
| 18650 Li-Ion Cell (3.7V 2600 mAh) | Local / ROBU.in | ₹140 |
| 5V 1.5W Monocrystalline Solar Panel | ROBU.in | ₹130 |
| TP4056 Charger with DW01A Protection | QuartzComponents | ₹25 |
| Enclosure Hardware (M3 SS Screws, O-Ring, PG7 Glands) | Local Hardware Store | ₹80 |
| PETG / ASA Filament (~250g) | Indian RepRap | ₹150 |
| **Total Node Build Cost** | **Complete Buoy Hardware** | **~₹2,110** |

*Commercial industrial aquaculture monitors range between ₹20,000 and ₹80,000+. PondSense stays near the ₹2,000 target while delivering automated overnight hypoxia alerts.*

---

## 4. Next Steps (Week 3 Kickoff — Day 15)
* Multi-point pH buffer calibration (`pH 4.01`, `6.86`, `9.18`) with persistent non-volatile storage (`Preferences`/NVS) on ESP32.
* Dissolved Oxygen atmospheric pressure and salinity compensation extensions.
* Gateway MQTT / Home Assistant telemetry integration and SMS fallback alert hooks.
