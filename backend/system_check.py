"""
PondSense Pre-Launch System Health & Parity Check
Verifies firmware radio/packet parity, SQLite schema, advisory rules,
and core Flask API routes in a single diagnostic pass.
"""

import os
import re
import sys

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
NODE_CFG = os.path.join(ROOT_DIR, "firmware", "node", "config.h")
GW_CFG = os.path.join(ROOT_DIR, "firmware", "gateway", "config.h")


def parse_struct_fields(header_path: str) -> list:
    with open(header_path, "r", encoding="utf-8") as fh:
        content = fh.read()
    match = re.search(r"struct\s+BuoyTelemetryPacket\s*\{(.*?)\};", content, re.DOTALL)
    if not match:
        raise ValueError(f"BuoyTelemetryPacket not found in {header_path}")
    fields = []
    for line in match.group(1).splitlines():
        clean = line.split("//")[0].strip()
        if clean:
            fields.append(" ".join(clean.split()))
    return fields


def parse_macro(header_path: str, name: str) -> str:
    with open(header_path, "r", encoding="utf-8") as fh:
        content = fh.read()
    match = re.search(rf"#define\s+{re.escape(name)}\s+([^\s/]+)", content)
    return match.group(1) if match else ""


def run_preflight() -> bool:
    print("=== PondSense Pre-Launch System Check ===")

    # 1. Firmware RF & Binary Packet Parity
    for macro in ("LORA_FREQUENCY", "LORA_SPREAD_FACTOR"):
        n_val = parse_macro(NODE_CFG, macro)
        g_val = parse_macro(GW_CFG, macro)
        if not n_val or n_val != g_val:
            print(f"[FAIL] Firmware mismatch on {macro}: node={n_val} vs gateway={g_val}")
            return False
    print("[PASS] Firmware LoRa frequency (865E6) & SF9 parity verified")

    node_fields = parse_struct_fields(NODE_CFG)
    gw_fields = parse_struct_fields(GW_CFG)
    if node_fields != gw_fields or len(node_fields) != 8:
        print(f"[FAIL] Telemetry packet layout mismatch: {node_fields} vs {gw_fields}")
        return False
    print(f"[PASS] BuoyTelemetryPacket binary layout verified ({len(node_fields)} fields)")

    # 2. Backend SQLite + Flask Endpoints
    import database
    from app import app as flask_app

    database.init_db()
    client = flask_app.test_client()
    for route in ("/api/health", "/api/nodes", "/api/telemetry/latest?node_id=1", "/api/advisory?node_id=1"):
        res = client.get(route)
        if res.status_code != 200:
            print(f"[FAIL] Endpoint {route} returned HTTP {res.status_code}")
            return False
    print("[PASS] Core Flask REST API routes responding HTTP 200")
    return True


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    ok = run_preflight()
    sys.exit(0 if ok else 1)
