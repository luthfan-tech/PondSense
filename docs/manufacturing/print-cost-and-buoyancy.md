# PondSense: 3D Print Budget, Hydrostatic Buoyancy & CAD Export Readiness

> **Calculated via:** [`backend/buoyancy_calc.py`](../../backend/buoyancy_calc.py)  
> **Target Slicer Profile:** PETG (`1.27 g/cm³`), `0.20 mm` layer height, `6` solid perimeters, `103%` flow ([`3d-printing-guide.md`](3d-printing-guide.md))

---

## 1. Per-Part Solid PETG Weight & Print Time Estimates

| CAD Component | Print Orientation | Supports Needed | Solid PETG Mass | Est. Print Time |
| :--- | :--- | :---: | :---: | :---: |
| **Part 1: Top Solar Lid** (`Ø136×6 mm`) | Flat on outer deck | None | `89.4 g` | ~2 hr 10 min |
| **Part 2: Conical Main Hull** (`120 mm`) | Inverted on `Ø136 mm` flange | None | `177.2 g` | ~4 hr 15 min |
| **Part 3: Sensor Shroud Cage** (`Ø65×70 mm`) | Flat on bottom plate | None | `55.0 g` | ~1 hr 25 min |
| **Part 4: Internal Electronics Sled** | Flat on back spine | Tree supports under collar | `28.5 g` | ~55 min |
| **Total 3D-Printed Enclosure** | **4 Modular Parts** | **Minimal** | **`350.1 g`** | **~8 hr 45 min total** |

* **Filament Cost & Weight Note:** Day 2's early BOM estimated `~250 g` (`₹150`) before Part 3 (cage) and Part 4 (sled) were added. Printing all four parts 100% solid in PETG uses **`350.1 g`** (`~₹350` at ₹1,000/kg) — or `~270 g` if Part 4's internal sled uses `25%` gyroid infill as specified in [`3d-printing-guide.md`](3d-printing-guide.md).

---

## 2. Archimedes Hydrostatic Equilibrium Check (`buoyancy_calc.py`)

* **Total Sealed Cone Displacement Volume:** `754.8 cm³` (max buoyant lift = **`754.8 g`** in freshwater).
* **Total Buoy Dry Mass:** `350.1 g` PETG shell + `175.0 g` COTS electronics (`18650 cell`, ESP32, LoRa, solar panel, PG7 glands, probes, M3 screws) = **`525.1 g`**.
* **Equilibrium Waterline Draft:** **`93.6 mm`** submerged (out of `120.0 mm` cone height).
* **Freeboard Above Water:** **`26.4 mm`** clearance from waterline to the Top Solar Lid rim.
  * Keeps the `80×80 mm` solar panel dry above mild pond ripples and keeps the 865 MHz LoRa antenna elevated.
* **Reserve Buoyancy Margin:** **`30.4%`** extra lift before submergence (can be boosted further by using `25%` gyroid infill on non-wetted structural cores of the Lid and Sled).

---

## 3. CAD Export Checklist ([`cad/`](../../cad/))

| Part | Render Archived | STEP / STL Export Status |
| :--- | :---: | :---: |
| **Part 2: Conical Main Hull** | ✅ | ✅ [`PondSense_Main_Hull.step`](../../cad/PondSense_Main_Hull.step) |
| **Part 1: Top Solar Lid** | ✅ | ⏳ Export `PondSense_Solar_Lid.stl` / `.step` from Fusion 360 |
| **Part 3: Sensor Cage** | ✅ | ⏳ Export `PondSense_Sensor_Cage.stl` / `.step` from Fusion 360 |
| **Part 4: Internal Sled** | ✅ | ⏳ Export `PondSense_Internal_Sled.stl` / `.step` from Fusion 360 *(currently only `.step.png` preview image exists)* |
