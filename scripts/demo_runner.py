"""
PondSense One-Command Live Demo Launcher
Boots preflight validation, seeds realistic multi-pond diurnal history,
launches the Flask REST API + Dashboard, opens the browser, and streams
live simulated 865 MHz LoRa telemetry for project showcase & viva demos.
"""

import argparse
import json
import math
import os
import random
import sys
import threading
import time
import webbrowser
from datetime import datetime, timedelta, timezone

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
BACKEND_DIR = os.path.join(ROOT_DIR, "backend")
sys.path.insert(0, BACKEND_DIR)

import database
import serial_bridge
import system_check
from app import app as flask_app


def seed_demo_ponds_and_history(points_per_pond: int = 16) -> int:
    """
    Registers 2 showcase ponds and populates smooth diurnal water-quality curves
    spanning the last 8 hours so the dashboard charts are populated immediately.
    """
    database.init_db()
    database.upsert_node(1, "Pond #1 (Nursery - Rohu)", "Freshwater", salinity_ppt=0.0, altitude_m=120.0)
    database.upsert_node(2, "Pond #2 (Grow-Out - Shrimp)", "Brackish", salinity_ppt=18.0, altitude_m=15.0)

    now = datetime.now(timezone.utc)
    inserted = 0

    for node_id in (1, 2):
        # Skip heavy seeding if this pond already has recent showcase history
        existing = database.get_historical_readings(node_id=node_id, limit=points_per_pond)
        if len(existing) >= points_per_pond:
            continue

        base_temp = 28.5 if node_id == 1 else 29.5
        base_do = 5.6 if node_id == 1 else 5.0

        for idx in range(points_per_pond):
            minutes_ago = (points_per_pond - idx) * 30
            ts = (now - timedelta(minutes=minutes_ago)).strftime("%Y-%m-%d %H:%M:%S")
            phase = (idx / max(1, points_per_pond - 1)) * math.pi * 1.5

            temp = round(base_temp - 1.4 * math.sin(phase), 2)
            do_val = round(max(2.6, base_do - 1.8 * math.sin(phase) + random.uniform(-0.15, 0.15)), 2)
            ph_val = round(7.45 - 0.25 * math.sin(phase), 2)
            turb = round(16.0 + (idx % 4) * 2.5, 1)
            bat = round(4.12 - idx * 0.004, 2)

            database.insert_telemetry(
                {
                    "node_id": node_id,
                    "msg_id": 1000 + idx,
                    "water_temp": temp,
                    "ph": ph_val,
                    "turbidity": turb,
                    "do": do_val,
                    "battery": bat,
                    "rssi": -82 if node_id == 1 else -89,
                    "snr": 8.4 if node_id == 1 else 6.8,
                    "status": "CRITICAL_HYPOXIA" if do_val < 3.0 else "NORMAL",
                },
                timestamp=ts,
            )
            inserted += 1

    return inserted


def start_flask_background(host: str, port: int):
    thread = threading.Thread(
        target=lambda: flask_app.run(host=host, port=port, debug=False, use_reloader=False, threaded=True),
        daemon=True,
    )
    thread.start()
    return thread


def main():
    parser = argparse.ArgumentParser(description="PondSense One-Command Showcase Launcher")
    parser.add_argument("--host", default="127.0.0.1", help="Flask bind host (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=5000, help="Flask HTTP port (default: 5000)")
    parser.add_argument("--no-browser", action="store_true", help="Do not launch default web browser")
    parser.add_argument("--skip-check", action="store_true", help="Skip preflight parity checks")
    parser.add_argument("--duration", type=int, default=0, help="Auto-stop after N seconds (0 = run until Ctrl+C)")
    args = parser.parse_args()

    if not args.skip_check:
        if not system_check.run_preflight():
            print("[DEMO] Preflight check failed. Aborting launch.")
            sys.exit(1)

    seeded = seed_demo_ponds_and_history()
    print(f"[DEMO] Ready with 2 ponds ({seeded} new diurnal seed samples added).")

    start_flask_background(args.host, args.port)
    url = f"http://{args.host}:{args.port}"
    print(f"[DEMO] Dashboard live at {url} (Press Ctrl+C to stop)")

    if not args.no_browser:
        threading.Timer(1.2, lambda: webbrowser.open(url)).start()

    start_time = time.time()
    msg_id = 2000
    try:
        while True:
            for node_id in (1, 2):
                msg_id += 1
                do_level = round(random.uniform(2.5, 2.9), 2) if random.random() < 0.15 else round(random.uniform(4.9, 6.6), 2)
                sample = {
                    "node_id": node_id,
                    "msg_id": msg_id,
                    "water_temp": round(28.2 + random.uniform(-1.0, 1.2), 2),
                    "ph": round(7.4 + random.uniform(-0.3, 0.3), 2),
                    "turbidity": round(16.0 + random.uniform(-4.0, 8.0), 1),
                    "do": do_level,
                    "battery": round(4.06 - (msg_id % 50) * 0.002, 2),
                    "rssi": random.randint(-91, -79),
                    "snr": round(random.uniform(6.5, 9.2), 1),
                    "status": "CRITICAL_HYPOXIA" if do_level < 3.0 else "NORMAL",
                }
                serial_bridge.process_telemetry_line(json.dumps(sample))

            if args.duration > 0 and (time.time() - start_time) >= args.duration:
                print(f"[DEMO] Demo duration ({args.duration}s) reached. Exiting cleanly.")
                break
            time.sleep(3)
    except KeyboardInterrupt:
        print("\n[DEMO] Shutting down PondSense showcase cleanly.")


if __name__ == "__main__":
    main()
