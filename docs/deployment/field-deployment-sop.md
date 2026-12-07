# PondSense: Field Deployment & Benchtop Calibration Standard Operating Procedure (SOP)

> **Scope:** End-to-end validation steps to execute once physical 3D prints, sensors, and electronics are assembled prior to launching into an active fish pond.

---

## Stage 1: Hydrostatic Watertightness Verification (Before Electronics Install)

1. **Silicone O-Ring Seating:** Wipe the underside lid groove (`Ø 120–126 mm`, depth `2.0 mm`) clean of any PETG stringing. Apply a thin film of food-grade silicone grease to the `2.5 mm` silicone O-ring cord and seat it evenly.
2. **PG7 Gland Compression:** Tighten all 3× nylon PG7 glands through the lower `12.5 mm` bulkhead holes with rubber washers seated against the exterior bottom face. Insert dummy probe cables or silicone plugs into the glands.
3. **Star-Pattern Bolt Torque:** Fasten the Top Solar Lid using 6× M3 stainless bolts in an alternating criss-cross star pattern until the lid sits flush against the upper hull rim (`0.5 mm` O-ring crush).
4. **24-Hour Bucket Dunk Test:**
   * Weigh the sealed empty assembly on a `0.1 g` digital scale ($M_0$).
   * Submerge under `50 cm` water for **24 hours** (place a small brick or weight on top).
   * Dry all exterior seams thoroughly with a cloth and re-weigh ($M_1$).
   * **PASS CRITERIA:** $\Delta M = M_1 - M_0 < 0.5\text{ g}$, and zero visible droplets inside the cone.

---

## Stage 2: Benchtop Sensor Calibration (3-Point pH & Temperature)

1. **Prepare Standard Buffer Solutions:** Dissolve `pH 4.01`, `pH 6.86`, and `pH 9.18` calibration powder sachets into three clean labeled cups (`250 mL` distilled water each at `~25°C`).
2. **Verify DS18B20 Temperature Probe:** Connect USB to the ESP32 (`115200 baud`). Confirm live water temperature reads ambient room water (`~25–28°C`) and **never** prints `-127.00°C` (disconnect error).
3. **Calibrate pH Probe via Boot Serial Window (`firmware/node/node.ino`):**
   * Rinse the glass bulb with distilled water and blot gently with clean tissue (never rub the glass membrane!).
   * **Neutral Point:** Immerse in `pH 6.86` for 45 seconds until voltage stabilizes ➔ Reset/boot ESP32 and send **`CAL7`** within the 1.5s boot prompt.
   * **Acid Slope:** Rinse bulb, immerse in `pH 4.01` for 45 seconds ➔ Send **`CAL4`**.
   * **Alkaline Slope:** Rinse bulb, immerse in `pH 9.18` for 45 seconds ➔ Send **`CAL9`**.
   * **Verify Persistence:** Power-cycle the ESP32 and check the startup banner prints matching `v_acid`, `v_neut`, and `v_alk` values loaded from NVS flash.
4. **Configure Pond Site Constants (`firmware/node/config.h`):**
   * Set `POND_SALINITY_PPT` (`0.0f` for freshwater Rohu/Catla, `15.0f–25.0f` for brackish shrimp).
   * Set `POND_ALTITUDE_METERS` to local elevation.

---

## Stage 3: Dry-Run RF Link & Backend Telemetry Test

1. **Start Farmhouse Gateway & Software Stack:**
   * Connect the Base Station Gateway ESP32 via USB (`COM3` / `/dev/ttyUSB0`).
   * Start `python backend/app.py` and `python backend/serial_bridge.py --port <PORT>`.
2. **Walk-Test Across Embankment:**
   * Walk the powered PondSense buoy out to the far side of the fish pond while keeping the antenna vertical above shoulder height.
   * Verify packets arrive on `http://localhost:5000` with **LoRa RF Link** rated **`STRONG`** (`>= -85 dBm`) or **`FAIR`** (`>= -100 dBm`) and `SNR > 0 dB`.
3. **Verify Hypoxia Alarm:**
   * Trigger a test low-DO threshold or run `python backend/telegram_alerts.py` and confirm push/SMS fallback alerts reach the farmer's smartphone.

---

## Stage 4: Pond Mooring & Routine Field Maintenance

1. **Anchor Rigging:** Tie a braided nylon line through the `Ø 8.0 mm` bottom cage mooring port. Allow **`1.5× pond depth`** rope slack so rising monsoon water levels never pull the buoy underwater.
2. **Placement:** Anchor at least `5 meters` clear of direct paddlewheel aerator splash jets and embankment weed beds so measurements represent true pond bulk chemistry.
3. **Monthly 5-Minute Maintenance:**
   * Wipe algae biofilm off the solar panel top deck (`80×80 mm`).
   * Inspect the slotted sensor shroud for snagged netting and rinse the turbidity lens & pH bulb softly with clean pond water.
   * Check **Battery SoC %** on the dashboard (should recharge back above `85%` every sunny afternoon).
