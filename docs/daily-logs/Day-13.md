# Day 13: Electrical Schematics & Power Management Circuitry

- **Date:** 30 November 2026
- **Phase:** Hardware & Electronics Engineering (Schematics & Power Management)
- **Focus:** Designing the complete electrical schematic specification ([`docs/hardware/electrical-schematics.md`](../hardware/electrical-schematics.md)), formalizing low-quiescent power conditioning, and establishing anti-corrosion sensor power gating.

---

## 1. Electrical Engineering Milestone: The Hardware Blueprint

Today, the physical electrical architecture for the **PondSense** buoy was finalized. A floating marine IoT node operates under severe environmental constraints: **finite battery reserves during monsoonal cloud cover**, **high ambient temperatures**, and **electrolytic corrosion of submerged probes**.

### Key Architectural Solutions Implemented:
1. **Solar Energy Harvesting Tree:** 
   * $5\text{V } 1.5\text{W}$ monocrystalline panel feeds a TP4056 lithium charge management module with DW01A/FS8205A overcharge and overdischarge protection.
   * Regulated via a low-dropout (LDO) regulator ($V_{drop} \approx 250\text{ mV}$) delivering a continuous $3.3\text{V}$ rail down to $3.4\text{V}$ battery depletion.
2. **High-Side Sensor Power Gating (Anti-Electrolysis):**
   * Uses an AO3401A P-channel MOSFET switch driven by ESP32 GPIO 21 (`PIN_SENSOR_POWER`).
   * Cuts power to the analog pH amplifier and optical turbidity emitter during the 120-second deep sleep cycle.
   * **Impact:** Reduces standby idle current from $40\text{ mA}$ to $0\text{ mA}$ and eliminates DC electrolytic corrosion on submerged probe electrodes.
3. **High-Impedance Battery Divider ($21\text{ }\mu\text{A}$ Drain):**
   * $100\text{ k}\Omega / 100\text{ k}\Omega$ precision resistive divider with a $100\text{ nF}$ filtering capacitor on ADC1 GPIO 36 (VP pin).
   * Scales $3.0\text{V} - 4.2\text{V}$ battery range safely down to $1.5\text{V} - 2.1\text{V}$ for the ESP32 ADC.

---

## 2. Complete Wiring Netlist Summary

```
POWER RAIL:
[ Solar Panel ] ────> [ TP4056 ] <───> [ 18650 Battery ] ────> [ LDO 3.3V ] ────> ESP32 & LoRa

SPI RADIO BUS:
SX1276 SCK   ────> ESP32 GPIO 18
SX1276 MISO  ────> ESP32 GPIO 19
SX1276 MOSI  ────> ESP32 GPIO 23
SX1276 NSS   ────> ESP32 GPIO 5
SX1276 RST   ────> ESP32 GPIO 14
SX1276 DIO0  ────> ESP32 GPIO 2

ANALOG SENSORS (ADC1 ONLY):
DS18B20 Temp ────> ESP32 GPIO 4  (with 4.7kΩ pull-up to gated 3.3V)
Analog pH    ────> ESP32 GPIO 34 (ADC1_CH6)
Turbidity    ────> ESP32 GPIO 35 (ADC1_CH7)
Battery Vdiv ────> ESP32 GPIO 36 (ADC1_CH0, VP pin)
Sensor Gate  ────> ESP32 GPIO 21 (P-MOSFET Gate)
```

Full engineering schematics and Mermaid diagrams: [`docs/hardware/electrical-schematics.md`](../hardware/electrical-schematics.md).

---

## 3. Next Steps (Day 14)
* Author the **End-of-Week 2 Comprehensive Systems Review**:
  * Bill of Materials (BOM) cost reconciliation (< ₹2,000 target verified).
  * 3D CAD mechanical assembly verification.
  * Embedded firmware, RF link budget, and backend telemetry readiness audit.
