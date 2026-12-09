# Day 23: Hydrostatic Buoyancy Physics, Filament Cost Budget & CAD Export Audit

- **Date:** 09 December 2026
- **Phase:** Naval Architecture Verification & Print Readiness (Python Physics + Manufacturing Docs)
- **Focus:** Mathematically validating PondSense's Archimedes waterline draft, freeboard margin above waves, and per-part PETG filament budget ([`backend/buoyancy_calc.py`](../../backend/buoyancy_calc.py) & [`docs/manufacturing/print-cost-and-buoyancy.md`](../manufacturing/print-cost-and-buoyancy.md)).

---

## 1. Hydrostatic Displacement & Freeboard Proof ([`backend/buoyancy_calc.py`](../../backend/buoyancy_calc.py))

Before sending four CAD parts to a 3D printer, engineers must prove the floating body satisfies **Archimedes' Principle** with positive reserve lift:

* **Sealed Conical Hull Displacement ($55\text{ mm} \to 120\text{ mm} \times 120\text{ mm}$):** **`754.8 g`** max freshwater lift.
* **Total Loaded Buoy Weight (`350.1 g` solid PETG + `175.0 g` COTS Electronics):** **`525.1 g`**.
* **Calculated Waterline Draft:** **`93.6 mm`** up from cone base, leaving **`26.4 mm` freeboard clearance** above the pond surface so waves don't swamp the solar panel or detune the 865 MHz LoRa antenna.
* **Reserve Buoyancy Safety Margin:** **`30.4%`** extra lift capacity.

---

## 2. Print Time & Filament Budget ([`docs/manufacturing/print-cost-and-buoyancy.md`](../manufacturing/print-cost-and-buoyancy.md))

Compiled per-part solid PETG filament mass (`1.27 g/cm³` = `350.1 g` / `~₹350`), estimated print durations (`~8 hr 45 min` combined), and an honest CAD export audit showing [`PondSense_Main_Hull.step`](../../cad/PondSense_Main_Hull.step) complete alongside the remaining STL/STEP export checklist for Parts 1, 3, and 4.

---

## 3. Automated Physics Verification ([`tests/test_telemetry.py`](../../tests/test_telemetry.py))

Added `test_hydrostatic_buoyancy_and_petg_budget` asserting cone displacement `> 700 cm³`, full solid PETG filament `< 365 g`, freeboard height `> 25 mm`, and reserve buoyancy `> 25%`.

---

## 4. Next Steps (Day 24)
* **Security Hardening, Input Validation & Packaging Audit:** Add explicit bounds validation on Flask API parameters (`node_id`, `hours`, `limit`), harden JSON request error handling, and verify clean `unittest` / startup hygiene.
