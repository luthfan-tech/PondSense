# PondSense: Electrical Schematics & Hardware Wiring Specification

> **System Voltage:** 3.3V DC Regulated  
> **Primary Power Source:** 5V 1.5W Monocrystalline Solar Panel (`80×80 mm`)  
> **Energy Storage:** Single 18650 Li-ion Cell (3.7V 2600 mAh) + TP4056 Charge Management  
> **Microcontroller:** ESP32-WROOM-32 (30-pin DevKit V1)  
> **Wireless Radio:** Semtech SX1276 LoRa Transceiver (865 MHz Indian ISM Band)

---

## 1. System Power Architecture

```mermaid
flowchart TD
    SOLAR["Solar Panel (5V 1.5W)<br>80x80 mm on Lid"] -->|5.5V Max| TP4056["TP4056 Li-Ion Charger<br>+ DW01A / FS8205A Protection"]
    
    subgraph BatterySubsystem["Energy Storage (Lower Apex)"]
        TP4056 <-->|B+ / B-| BATT["18650 Li-Ion Cell<br>3.7V 2600 mAh"]
    end

    TP4056 -->|OUT+ (3.0V - 4.2V)| LDO["Low-Dropout Regulator (AP2112K)<br>3.3V 600mA (Vdrop ~ 250mV)"]
    TP4056 -->|OUT+| VDIV["Battery Voltage Divider<br>100kΩ + 100kΩ (2:1 Ratio)"]
    
    VDIV -->|V_bat / 2 (1.5V - 2.1V)| GPIO36["ESP32 GPIO 36 (VP)<br>ADC1_CH0"]

    LDO -->|3.3V Always-On Rail| ESP32["ESP32 Microcontroller<br>Active: ~120mA | Deep Sleep: ~10µA"]
    LDO -->|3.3V Always-On Rail| LORA["SX1276 LoRa Radio (865 MHz)<br>TX: ~120mA | Sleep: 0.2µA"]

    ESP32 -->|GPIO 21 (Gate Control)| PFET["High-Side P-MOSFET Switch<br>(AO3401A / Transistor)"]
    
    LDO -->|Source| PFET
    PFET -->|3.3V Gated Sensor Rail| SENSORS

    subgraph SENSORS["Submerged Sensor Suite (Gated Power)"]
        PH["Analog pH Sensor Board"]
        TURB["TS-300B Optical Turbidity"]
        TEMP["DS18B20 Waterproof Temp"]
    end
```

---

## 2. Complete Pinout & Wiring Netlist

### A. Power & Radio Bus

| Component | Component Pin | ESP32 Pin | Function / Notes |
| :--- | :--- | :--- | :--- |
| **SX1276 LoRa** | SCK | **GPIO 18** | SPI Clock |
| **SX1276 LoRa** | MISO | **GPIO 19** | SPI Master In Slave Out |
| **SX1276 LoRa** | MOSI | **GPIO 23** | SPI Master Out Slave In |
| **SX1276 LoRa** | NSS / CS | **GPIO 5** | SPI Chip Select |
| **SX1276 LoRa** | RST | **GPIO 14** | Hardware Radio Reset |
| **SX1276 LoRa** | DIO0 | **GPIO 2** | Packet RX/TX Interrupt |
| **SX1276 LoRa** | 3.3V / GND | 3.3V / GND | Requires $10\mu\text{F} + 100\text{nF}$ decoupling caps |

### B. Sensor Signal Conditioning (Conflict-Free on ADC1)

| Sensor Module | Signal Pin | ESP32 Pin | Conditioning Circuit Required |
| :--- | :--- | :--- | :--- |
| **DS18B20 Temp** | DQ (Data) | **GPIO 4** | **$4.7\text{ k}\Omega$ Pull-up Resistor** between DQ and Gated 3.3V |
| **Analog pH Probe** | Analog OUT | **GPIO 34** (ADC1_CH6) | Direct input (0.0V – 3.0V buffered output) |
| **TS-300B Turbidity**| Analog OUT | **GPIO 35** (ADC1_CH7) | Direct input (0.8V – 3.0V optical receiver) |
| **Battery Divider** | Midpoint | **GPIO 36** (ADC1_CH0) | $100\text{ k}\Omega / 100\text{ k}\Omega$ divider + $100\text{ nF}$ filter cap |
| **Sensor Power Gate**| Gate / Base | **GPIO 21** | High = Power OFF, Low = Power ON (P-MOSFET) |
| **Status LED** | Anode | **GPIO 22** | $330\text{ }\Omega$ series current-limiting resistor |

---

## 3. Critical Circuit Sub-Blocks

### Block 1: Battery Voltage Divider (Low Quiescent Drain)
To measure battery voltage ($3.0\text{V} - 4.2\text{V}$) using the ESP32 ADC (safe input limit $\le 3.3\text{V}$):

```
       BATT+ (3.0V - 4.2V)
             │
            [R1: 100kΩ 1%]
             │
             ├───●─── ESP32 GPIO 36 (ADC1_CH0)
             │   │
            [R2: 100kΩ 1%]
             │  [C1: 100nF Ceramic]
             │   │
            GND GND
```
* **Divided Voltage:** $V_{ADC} = V_{bat} \times \frac{100\text{k}}{100\text{k} + 100\text{k}} = \frac{V_{bat}}{2} = 1.50\text{V} \text{ to } 2.10\text{V}$.
* **Ultra-Low Drain:** Continuous leakage is only $I = \frac{4.2\text{V}}{200\text{k}\Omega} = 21\text{ }\mu\text{A}$!
* **Filter Capacitor ($C_1$):** Stabilizes the high-impedance divider output against the ESP32 SAR ADC sample-and-hold capacitor switching transients.

---

### Block 2: High-Side Sensor Power Gate (Anti-Corrosion)
Continuous DC current through water causes rapid electrolytic deplating of pH glass and turbidity photodiodes. The sensor rail is powered **only during the 2-second sampling window**:

```
           3.3V Main LDO Rail
                  │
                Source
           ┌──────┴──────┐
   GPIO 21 ┤ P-MOSFET    ├ Drain ───●─── Gated 3.3V Sensor Rail (pH, DO, Turbidity)
           │ (AO3401A)   │
           └──────┬──────┘
                  │ [10kΩ Pull-up to 3.3V]
                 Gate
```
* When ESP32 sleeps, GPIO 21 floats / pulls HIGH: **P-MOSFET cuts off completely**. Sensor current drops from $40\text{ mA}$ to **$0.0\text{ }\mu\text{A}$**.
* During wake: GPIO 21 drives LOW: **P-MOSFET turns ON**, powering sensors with ultra-low $R_{DS(on)} < 50\text{ m}\Omega$ (negligible voltage drop).

---

### Block 3: DS18B20 1-Wire Pull-Up
The Dallas 1-Wire protocol uses an open-drain bidirectional line:

```
       Gated 3.3V Rail
             │
           [R_pull: 4.7kΩ]
             │
  GPIO 4 ────●──── DS18B20 Yellow (Data Line)
```
* Without this $4.7\text{ k}\Omega$ pull-up, the bus floats and the ESP32 reports disconnection code `-127.00°C`.

---

## 4. Benchtop Perfboard Layout Dimensions

The entire circuit fits onto a standard single-sided prototype perfboard:
* **Board Dimensions:** `45 mm × 65 mm`
* **Mounting:** Screws directly to the 4 mounting standoffs on the **Internal Electronics Sled** (Part 4).
* **Wire Harness:** Heavy-gauge silicone wire (`22 AWG`) for battery and solar leads; ribbon cable (`28 AWG`) for SPI and sensor channels.
