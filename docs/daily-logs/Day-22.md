# Day 22: One-Command Live Demo Launcher & Showcase Preparation

- **Date:** 08 December 2026
- **Phase:** Week 4 Kickoff — Final Polish, Demo Automation & Project Showcase
- **Focus:** Building a one-command showcase launcher ([`scripts/demo_runner.py`](../../scripts/demo_runner.py) + [`run_demo.bat`](../../run_demo.bat)) that validates parity, seeds realistic 8-hour diurnal pond history for 2 ponds, launches Flask, opens the dashboard automatically, and streams live simulated telemetry.

---

## 1. Showcase Automation ([`scripts/demo_runner.py`](../../scripts/demo_runner.py))

Previously, running an offline demo required launching two separate terminal windows and waiting several cycles for the 24-hour chart to fill in. For hackathon pitches, college vivas, and farmer demonstrations, PondSense now launches cleanly with a single command:

```text
[ run_demo.bat / scripts/demo_runner.py ]
       ├── Step 1: Runs backend/system_check.py (Firmware parity + API preflight)
       ├── Step 2: Seeds 2 Showcase Ponds with 8-hour diurnal history (seed_demo_ponds_and_history)
       │        ├── Pond #1 (Nursery - Rohu / Freshwater)
       │        └── Pond #2 (Grow-Out - Shrimp / Brackish, 18 ppt)
       ├── Step 3: Starts threaded Flask server at http://127.0.0.1:5000
       ├── Step 4: Auto-opens the farmer web dashboard in default browser
       └── Step 5: Streams multi-pond telemetry + alerts every 3 seconds
```

* **Windows Batch Shortcut ([`run_demo.bat`](../../run_demo.bat)):** Lets evaluators launch the full PondSense stack with a single double-click.
* **Custom Timestamp Seeding ([`backend/database.py`](../../backend/database.py)):** Extended `insert_telemetry(data, timestamp=...)` so showcase seeding builds realistic backdated diurnal DO/temperature curves immediately visible on Chart.js load.

---

## 2. Automated Verification ([`tests/test_backend.py`](../../tests/test_backend.py))

Added `test_demo_seeder_populates_diurnal_history` verifying two-pond showcase registration and multi-point historical record seeding, plus executed a timed `--duration 2 --no-browser` live HTTP smoke run.

---

## 3. Next Steps (Day 23)
* **Complete CAD Mesh Exports & Hardware Verification:** Export final `.stl` binaries for all 4 buoy parts into [`cad/`](../../cad/) or organize the CAD manufacturing bill of files + Fusion 360 print-time/filament weight estimate summary for final documentation.
