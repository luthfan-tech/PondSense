# PondSense

> **An open-source, solar-powered, floating water quality buoy for smallholder aquaculture farmers.**  
> Continuous monitoring of Dissolved Oxygen, pH, Temperature, and Turbidity transmitted over long-range LoRa (865 MHz) with zero cellular subscription fees.

---

## 🌊 The Problem: The Overnight Dissolved Oxygen Crisis

Aquaculture is a **₹50,000 Crore** industry in India, providing livelihoods for millions of rural fish farmers. However, fish mortality caused by poor water conditions—primarily **rapid dissolved oxygen (DO) depletion**, sudden pH swings, and ammonia surges—remains the single largest source of financial disaster.

```
       [ Daytime Photosynthesis ]                 [ Nighttime Respiration & Decay ]
  Sunlight + Phytoplankton = High Oxygen          Algae & Fish Consume Oxygen (No Sun)
                                                                  |
                                                                  v
                                                     [ 2:00 AM – 6:00 AM Hazard Window ]
                                                     DO drops below 3.0 mg/L -> Asphyxiation
                                                     Mass fish death occurs in hours.
```

- **The Status Quo:** Commercial industrial water monitors cost **₹20,000 to ₹80,000+** per pond, pricing out small and medium farmers.
- **The Current Workaround:** Farmers test manually with chemical test strips once during the day, completely missing lethal overnight drops.
- **The Consequence:** A farmer can lose an entire season’s harvest and life savings overnight without warning.

---

## 💡 The Solution: PondSense

**PondSense** is a modular, solar-harvesting floating buoy designed from the ground up to cost **under ₹2,000 (~$25 USD)** to build. It sits autonomously in the middle of a fish pond, samples water parameters 24/7, and transmits real-time telemetry over license-free **LoRa (865–867 MHz ISM band)** to a farmhouse gateway up to 5 km away.

When dissolved oxygen dips below safe thresholds, the system triggers loud audible alarms and mobile dashboard alerts, giving farmers actionable time to turn on aerators before fish begin to die.

<p align="center">
  <img src="docs/buoy-exploded-reference.jpg" alt="PondSense Mechanical Architecture Exploded View" width="600" />
</p>

---

## 🛠️ System Architecture

```mermaid
flowchart TD
    subgraph BuoyNode["PondSense Floating Buoy (Node)"]
        SP[Solar Panel 5V 1.5W] --> CHG[TP4056 + 18650 LiPo]
        CHG --> MCU[ESP32 Microcontroller]
        
        DO[Dissolved Oxygen Probe] --> MCU
        PH[Analog pH Sensor] --> MCU
        TMP[DS18B20 Temp Probe] --> MCU
        TURB[Turbidity Sensor TS-300B] --> MCU
        
        MCU --> LORA_TX[SX1276 LoRa Transmitter 865 MHz]
    end

    LORA_TX -- "LoRa RF (2 - 10 km Range, No SIM)" --> LORA_RX

    subgraph BaseGateway["Farmhouse Base Station (Gateway)"]
        LORA_RX[SX1276 LoRa Receiver] --> GW_MCU[ESP32 / Raspberry Pi]
        GW_MCU --> API[Python Flask Server]
        API --> DB[(Local Telemetry Log)]
    end

    subgraph UserInterface["Farmer Mobile UI"]
        API --> DASH[Mobile Web Dashboard]
        API --> ALRT[Audible / Telegram Alert Trigger]
    end
```

---

## 📊 Sensor Suite

| Parameter | Sensor Module | Why It Matters in Aquaculture | Safe Range |
| :--- | :--- | :--- | :--- |
| **Dissolved Oxygen (DO)** | Galvanic DO Probe / Sensor Circuit | **Primary kill factor.** Fish suffocate rapidly when DO drops below critical levels. | > 4.5 mg/L |
| **pH Level** | Analog pH Electrode Probe | Extreme acidity or alkalinity damages fish gills and accelerates toxic ammonia formation. | 6.5 – 8.5 |
| **Water Temperature** | DS18B20 (Waterproof digital probe) | Dictates fish metabolic rate, feeding efficiency, and maximum oxygen saturation capacity. | 24°C – 32°C |
| **Turbidity (TSS)** | TS-300B Optical Sensor | Measures suspended organic solids; acts as an early indicator of algal blooms or pond siltation. | < 50 NTU |
| **Battery / Solar V** | Voltage Divider to ADC | Monitors energy harvesting state of charge to ensure 24/7 continuous operation. | 3.3V – 4.2V |

---

## 💰 Target Build Cost (< ₹2,000)

By utilizing standard, off-the-shelf maker components sourced from Indian distributors (ROBU.in, Evelta, QuartzComponents), PondSense cuts commercial system costs by **over 90%**:

| Component | Est. Price (INR) | Sourcing / Function |
| :--- | :--- | :--- |
| ESP32 DevKit V1 (30-pin) | ₹380 | Microcontroller with deep sleep & ADC |
| SX1276 LoRa Module (865 MHz) | ₹350 | Long-range radio transmitter |
| DS18B20 Waterproof Temp Probe | ₹95 | Digital water temperature sensor |
| TS-300B Analog Turbidity Sensor | ₹240 | Optical suspended solids sensor |
| Analog pH Sensor & Probe Kit | ₹520 | Water acidity/alkalinity electrode |
| 18650 Li-Ion Cell (2600 mAh) | ₹140 | Nighttime power storage |
| 5V 1.5W Solar Panel + TP4056 | ₹155 | Daylight solar battery harvester |
| Buoy Hardware (O-rings, PG7 glands, M3 SS screws) | ₹80 | Watertight sealing & strain relief |
| 3D Printed Hull (PETG filament ~250g) | ₹150 | Buoyant waterproof enclosure |
| **Total Build Cost** | **~₹2,110** | *Comparable commercial devices cost ₹20,000 – ₹80,000+* |

Detailed sourcing links and part numbers are documented in [docs/bom/bill-of-materials.md](docs/bom/bill-of-materials.md).

---

## 🚀 Quick Start (Run Offline Demo & Tests)

1. **Install Python dependencies:**
   ```bash
   pip install -r backend/requirements.txt
   ```
2. **Launch the 1-Command Live Showcase** (or double-click `run_demo.bat` on Windows):
   ```bash
   python scripts/demo_runner.py
   ```
   Opens `http://127.0.0.1:5000` with 2 seeded ponds, 8-hour diurnal trends, live simulated LoRa telemetry, CSV export, and feeding/aeration advisories.
3. **Run Verification & Physics Checks:**
   ```bash
   python backend/system_check.py
   python backend/buoyancy_calc.py
   python -m unittest discover -s tests -v
   ```

👉 Full endpoint & environment reference: [docs/api-reference.md](docs/api-reference.md)

---

## 📂 Repository Structure

```text
PondSense/
├── docs/
│   ├── research/          # Research papers, competitive analysis & PDF logs
│   ├── hardware/          # Electrical schematics & power management netlist
│   ├── manufacturing/     # Watertight PETG slicing guide & buoyancy report
│   ├── deployment/        # 4-stage Field Deployment & Calibration SOP
│   ├── daily-logs/        # Daily engineering logs (Day-01.md ... Day-25.md)
│   ├── bom/               # Bill of materials and supplier links
│   └── api-reference.md   # REST API endpoints & environment variable docs
├── cad/                   # Fusion 360 renders & STEP models
├── firmware/              # Microcontroller C++ code (ESP32 Arduino)
│   ├── node/              # Sensor drivers, 3-pt pH NVS cal, LoRa 865MHz & WDT
│   └── gateway/           # 24/7 LoRa receiver, CRC16, piezo alarm & JSON bridge
├── backend/               # Flask API, SQLite, advisory engine, MQTT & alerts
├── dashboard/             # Mobile-responsive multi-pond web UI + Chart.js
├── scripts/               # Showcase launcher (demo_runner.py)
├── tests/                 # Automated unit & API test suite (24 tests)
├── run_demo.bat           # Windows double-click demo launcher
└── README.md
```

---

## 🗺️ Roadmap

```mermaid
flowchart LR
    A["Phase 1: 30-Day Digital Build<br>(Active CAD Window)"] --> B["Phase 2: Physical Fabrication<br>(Vacation Build)"] --> C["Phase 3: Field Deployment<br>(Pond Testing)"]
    
    style A fill:#2563eb,stroke:#1d4ed8,color:#fff
    style B fill:#4b5563,stroke:#374151,color:#fff
    style C fill:#4b5563,stroke:#374151,color:#fff
```

### Phase 1: 30-Day Digital Build *(Current)*
* **Mechanical CAD (Fusion 360):** Complete parametric 3D model of the hydrodynamic buoy hull, ballast chamber, O-ring gasket track, and modular internal electronics sled.
* **Firmware:** ESP32 drivers for DS18B20, pH, Turbidity, and DO sampling, combined with SX1276 LoRa packet transmission and sleep power management.
* **Gateway & Backend:** Gateway receiver code and Python/Flask server with local SQLite logging.
* **Dashboard:** Mobile-responsive real-time monitoring interface with visual threshold indicators.

### Phase 2: Physical Fabrication *(Post-30 Days / Vacation)*
* 3D print the buoy hull in PETG/ABS with 100% infill walls for watertight integrity.
* Benchtop electrical assembly on custom perfboard / milled PCB.
* Hydrostatic immersion and leak testing in water tanks.
* Multi-point sensor calibration using buffer solutions (pH 4.01/6.86/9.18).

### Phase 3: Field Deployment *(Pond Testing)*
* Tethered deployment in an active aquaculture fish pond.
* Long-range RF packet loss stress test across 1–3 km obstructed terrain.
* 72-hour continuous monitoring trial against manual reference tests.

---

## 📖 Daily Engineering Logs
Every step of the design, modeling, and coding journey is documented day by day:
- [Day 1: Project Kickoff, The 30-Day Constraint & Fusion 360 Basics](docs/daily-logs/Day-01.md)
- [Day 2: Ideation, Case Study & The Pivot to PondSense](docs/daily-logs/Day-02.md)
- [Day 3: Mechanical Architecture Blueprint & Conical Hull Design](docs/daily-logs/Day-03.md)
- [Day 4: 3D Conical Hull Complete & ESP32 Firmware Scaffolding](docs/daily-logs/Day-04.md)
- [Day 5: Top Solar Lid Design & DS18B20 Temperature Compensation](docs/daily-logs/Day-05.md)
- [Day 6: Submerged Sensor Shroud Design & Analog pH / Turbidity Drivers](docs/daily-logs/Day-06.md)
- [Day 7: Full Mechanical Buoy Assembly, Section Analysis & LoRa Deep Sleep](docs/daily-logs/Day-07.md)
- [Day 8: Internal Electronics Sled Design & Gateway Firmware Scaffolding](docs/daily-logs/Day-08.md)
- [Day 9: 18650 Battery Cradle Geometry & Python Telemetry Bridge](docs/daily-logs/Day-09.md)
- [Day 10: Flask REST API Server & Farmer Mobile Web Dashboard](docs/daily-logs/Day-10.md)
- [Day 11: Telegram Emergency Alert Engine & Automated Test Suite](docs/daily-logs/Day-11.md)
- [Day 12: Watertight 3D Printing Specifications & Slicing Toolpaths](docs/daily-logs/Day-12.md)
- [Day 13: Electrical Schematics & Power Management Circuitry](docs/daily-logs/Day-13.md)
- [Day 14: Mid-Project Comprehensive Systems Review & Technical Audit](docs/daily-logs/Day-14.md)
- [Day 15: Multi-Point pH Calibration (NVS) & Salinity/Altitude DO Compensation](docs/daily-logs/Day-15.md)
- [Day 16: Gateway MQTT / Home Assistant Integration & SMS/Webhook Fallback Alerts](docs/daily-logs/Day-16.md)
- [Day 17: Multi-Node Pond Registry & Buoy Health Diagnostics](docs/daily-logs/Day-17.md)
- [Day 18: CSV Telemetry Export & 24-Hour Shift Summary Reports](docs/daily-logs/Day-18.md)
- [Day 20: Aquaculture Feeding/Aeration Advisory Engine & ESP32 Watchdog Protection](docs/daily-logs/Day-20.md)
- [Day 21: Field Deployment SOP, Firmware Parity Checks & Week 3 Sign-Off](docs/daily-logs/Day-21.md)
- [Day 22: One-Command Live Demo Launcher & Showcase Preparation](docs/daily-logs/Day-22.md)
- [Day 23: Hydrostatic Buoyancy Physics, Filament Cost Budget & CAD Export Audit](docs/daily-logs/Day-23.md)
- [Day 24: API Input Validation, CSV Hardening & Security Audit](docs/daily-logs/Day-24.md)
- [Day 25: Quick-Start Documentation, REST API Reference & README Polish](docs/daily-logs/Day-25.md)
- *Upcoming logs committed daily.*

---

## 🤝 Contributing & License

Contributions, discussions, and sensor calibration improvements are welcome! Please open an issue or pull request.

Distributed under the **MIT License**. See `LICENSE` for more information.
