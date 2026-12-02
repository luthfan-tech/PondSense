# Day 15: Multi-Point pH Calibration (NVS) & Salinity/Altitude DO Compensation

- **Date:** 02 December 2026
- **Phase:** Week 3 Kickoff — Sensor Calibration & Environmental Modeling (C++ / Python)
- **Focus:** Upgrading the ESP32 pH driver with 3-point standard buffer calibration (`4.01`, `6.86`, `9.18`) stored persistently in NVS (`Preferences`), and extending the Dissolved Oxygen saturation model for pond salinity and barometric altitude.

---

## 1. 3-Point pH Buffer Calibration & NVS Persistence ([`firmware/node/ph_sensor.h`](../../firmware/node/ph_sensor.h))

Real-world analog glass pH probes suffer from two physical non-idealities over time:
1. **Zero-Point Offset Drift:** Neutral `pH 6.86` rarely outputs an exact `1.500 V`.
2. **Asymmetric Slope Degradation:** An aged glass bulb often responds with a slightly different $\text{mV/pH}$ sensitivity in acidic water (`4.01–6.86`) versus alkaline water (`6.86–9.18`).

### Key Upgrades Implemented:
* **Piecewise Two-Segment Calibration:** Measures independent slopes on both sides of the neutral `6.86` buffer (`4.01 ➔ 6.86` and `6.86 ➔ 9.18`) and scales them dynamically using the live DS18B20 water temperature ($T_K / T_{\text{cal},K}$).
* **ESP32 NVS Flash Persistence (`Preferences`):** Calibration voltages (`v_acid`, `v_neut`, `v_alk`, `cal_t`) survive deep sleep cycles and battery swaps without reflashing code.
* **Boot Serial Calibration Commands (`node.ino`):** Supports instant benchtop calibration commands over USB Serial (`CAL4`, `CAL7`, `CAL9`, `CALRESET`).

---

## 2. Multi-Factor DO Saturation Model ([`firmware/node/temp_sensor.h`](../../firmware/node/temp_sensor.h))

PondSense supports both inland freshwater carp ponds (Rohu/Catla at varied elevations) and coastal brackish shrimp farms:

1. **Benson-Krause Salinity Salting-Out Correction:** Dissolved salts reduce gas solubility exponentially:
   $$\ln F_s = -S \cdot \left(0.017674 - \frac{10.754}{T_K} + \frac{2140.7}{T_K^2}\right)$$
2. **Hypsometric Barometric Altitude Scaling:** Higher elevations reduce atmospheric partial pressure of oxygen:
   $$P_{\text{atm}} = \left(1 - 2.25577 \times 10^{-5} \cdot h\right)^{5.25588}$$
   *(For example, a pond on the Deccan plateau at 920 m elevation holds ~10.4% less maximum oxygen than a coastal pond at sea level).*

Configurable site parameters (`POND_SALINITY_PPT`, `POND_ALTITUDE_METERS`) are centralized in [`firmware/node/config.h`](../../firmware/node/config.h).

---

## 3. Automated Test Coverage ([`tests/test_telemetry.py`](../../tests/test_telemetry.py))

Added verification cases covering:
* **3-Point Asymmetric pH Calibration:** Confirms exact recovery of `4.01`, `6.86`, and `9.18` buffers under shifted probe voltages.
* **Salinity & Altitude Compensation:** Verifies brackish (20 ppt) salting-out reduction and 920 m highland pressure scaling (`~0.896 atm`).

---

## 4. Next Steps (Day 16)
* Add **Gateway MQTT / Home Assistant Telemetry Publishing** (`backend/mqtt_publisher.py`) alongside SMS/webhook fallback alert hooks.
* Prepare physical benchtop calibration checklist for `pH 4.01 / 6.86 / 9.18` powder sachets.
