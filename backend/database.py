"""
PondSense Telemetry Database Interface
SQLite persistent storage for multi-node pond registry, telemetry, alerts, and health diagnostics.
"""

import sqlite3
import os
from datetime import datetime, timezone

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pondsense.db")


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_connection()
    cursor = conn.cursor()

    # Multi-node pond registry table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS nodes (
        node_id INTEGER PRIMARY KEY,
        name TEXT NOT NULL,
        pond_type TEXT DEFAULT 'Freshwater',
        salinity_ppt REAL DEFAULT 0.0,
        altitude_m REAL DEFAULT 0.0,
        last_seen DATETIME
    );
    """)

    # Telemetry historical log table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS telemetry (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
        node_id INTEGER NOT NULL,
        message_id INTEGER NOT NULL,
        water_temp REAL NOT NULL,
        ph REAL NOT NULL,
        turbidity REAL NOT NULL,
        dissolved_oxygen REAL NOT NULL,
        battery_voltage REAL NOT NULL,
        rssi INTEGER,
        snr REAL,
        status TEXT NOT NULL
    );
    """)

    # Alerts table for threshold violations
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS alerts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
        node_id INTEGER NOT NULL,
        parameter TEXT NOT NULL,
        value REAL NOT NULL,
        threshold REAL NOT NULL,
        severity TEXT NOT NULL,
        message TEXT NOT NULL,
        acknowledged INTEGER DEFAULT 0
    );
    """)

    cursor.execute("CREATE INDEX IF NOT EXISTS idx_telemetry_node_ts ON telemetry(node_id, timestamp);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_alerts_unack ON alerts(acknowledged, timestamp);")

    # Seed default Pond #1 if registry is empty
    cursor.execute("SELECT COUNT(*) FROM nodes WHERE node_id = 1")
    if cursor.fetchone()[0] == 0:
        cursor.execute(
            "INSERT INTO nodes (node_id, name, pond_type, salinity_ppt, altitude_m) VALUES (?, ?, ?, ?, ?)",
            (1, "Pond #1 (Nursery)", "Freshwater", 0.0, 0.0),
        )

    conn.commit()
    conn.close()
    print(f"[DB] Initialized SQLite database at {DB_PATH}")


def upsert_node(node_id: int, name: str, pond_type: str = "Freshwater", salinity_ppt: float = 0.0, altitude_m: float = 0.0):
    """Registers a new pond buoy or updates existing metadata."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
    INSERT INTO nodes (node_id, name, pond_type, salinity_ppt, altitude_m)
    VALUES (?, ?, ?, ?, ?)
    ON CONFLICT(node_id) DO UPDATE SET
        name = excluded.name,
        pond_type = excluded.pond_type,
        salinity_ppt = excluded.salinity_ppt,
        altitude_m = excluded.altitude_m
    """, (node_id, name, pond_type, salinity_ppt, altitude_m))
    conn.commit()
    conn.close()


def touch_node_last_seen(node_id: int, seen_at: str = None):
    """Auto-registers unseen node IDs and updates last_seen timestamp (UTC)."""
    ts = seen_at or datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
    INSERT INTO nodes (node_id, name, last_seen)
    VALUES (?, ?, ?)
    ON CONFLICT(node_id) DO UPDATE SET last_seen = excluded.last_seen
    """, (node_id, f"Pond #{node_id}", ts))
    conn.commit()
    conn.close()


def insert_telemetry(data: dict, timestamp: str = None) -> int:
    node_id = int(data.get("node_id", 1))
    ts_utc = timestamp or datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
    INSERT INTO telemetry (
        timestamp, node_id, message_id, water_temp, ph, turbidity,
        dissolved_oxygen, battery_voltage, rssi, snr, status
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        ts_utc,
        node_id,
        data.get("msg_id", 0),
        data.get("water_temp", 25.0),
        data.get("ph", 7.0),
        data.get("turbidity", 0.0),
        data.get("do", 5.0),
        data.get("battery", 4.0),
        data.get("rssi", -80),
        data.get("snr", 8.0),
        data.get("status", "NORMAL")
    ))
    record_id = cursor.lastrowid
    cursor.execute("""
    INSERT INTO nodes (node_id, name, last_seen)
    VALUES (?, ?, ?)
    ON CONFLICT(node_id) DO UPDATE SET last_seen = excluded.last_seen
    """, (node_id, f"Pond #{node_id}", ts_utc))
    conn.commit()
    conn.close()
    return record_id


def log_alert(node_id: int, parameter: str, value: float, threshold: float, severity: str, message: str):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
    INSERT INTO alerts (node_id, parameter, value, threshold, severity, message)
    VALUES (?, ?, ?, ?, ?, ?)
    """, (node_id, parameter, value, threshold, severity, message))
    conn.commit()
    conn.close()
    print(f"[ALERT] Logged {severity} alert: {message}")


def get_latest_reading(node_id: int = 1) -> dict:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
    SELECT * FROM telemetry WHERE node_id = ? ORDER BY id DESC LIMIT 1
    """, (node_id,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None


def get_historical_readings(node_id: int = 1, limit: int = 100) -> list:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
    SELECT * FROM telemetry WHERE node_id = ? ORDER BY id DESC LIMIT ?
    """, (node_id, limit))
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in reversed(rows)]


def get_telemetry_for_export(node_id: int = 1, hours: int = 24, limit: int = 2000) -> list:
    """Fetches chronological telemetry records over the last N hours (UTC) for CSV export."""
    hours = max(1, min(720, int(hours)))
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
    SELECT timestamp, node_id, message_id, water_temp, ph, turbidity,
           dissolved_oxygen, battery_voltage, rssi, snr, status
    FROM telemetry
    WHERE node_id = ? AND timestamp >= datetime('now', ?)
    ORDER BY timestamp ASC, id ASC
    LIMIT ?
    """, (node_id, f"-{hours} hours", limit))
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_telemetry_summary(node_id: int = 1, hours: int = 24) -> dict:
    """Computes aggregated shift statistics (min/max/avg and hypoxia event count) over N hours."""
    hours = max(1, min(720, int(hours)))
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
    SELECT
        COUNT(*) AS sample_count,
        MIN(dissolved_oxygen) AS min_do,
        MAX(dissolved_oxygen) AS max_do,
        AVG(dissolved_oxygen) AS avg_do,
        MIN(water_temp) AS min_temp,
        MAX(water_temp) AS max_temp,
        AVG(water_temp) AS avg_temp,
        MIN(ph) AS min_ph,
        MAX(ph) AS max_ph,
        AVG(ph) AS avg_ph,
        MAX(turbidity) AS max_turbidity,
        AVG(turbidity) AS avg_turbidity,
        MIN(battery_voltage) AS min_battery,
        SUM(CASE WHEN dissolved_oxygen < 3.0 THEN 1 ELSE 0 END) AS hypoxia_events
    FROM telemetry
    WHERE node_id = ? AND timestamp >= datetime('now', ?)
    """, (node_id, f"-{hours} hours"))
    row = dict(cursor.fetchone())
    conn.close()

    def _r(val, digits=2):
        return round(float(val), digits) if val is not None else None

    return {
        "node_id": node_id,
        "window_hours": hours,
        "sample_count": int(row["sample_count"] or 0),
        "min_do": _r(row["min_do"]),
        "max_do": _r(row["max_do"]),
        "avg_do": _r(row["avg_do"]),
        "min_temp": _r(row["min_temp"], 1),
        "max_temp": _r(row["max_temp"], 1),
        "avg_temp": _r(row["avg_temp"], 1),
        "min_ph": _r(row["min_ph"]),
        "max_ph": _r(row["max_ph"]),
        "avg_ph": _r(row["avg_ph"]),
        "max_turbidity": _r(row["max_turbidity"], 1),
        "avg_turbidity": _r(row["avg_turbidity"], 1),
        "min_battery": _r(row["min_battery"]),
        "hypoxia_events": int(row["hypoxia_events"] or 0),
    }


def estimate_battery_pct(voltage: float) -> int:
    """Approximates 18650 Li-ion state of charge (3.0V=0% to 4.2V=100%)."""
    if voltage is None:
        return 0
    pct = ((voltage - 3.0) / 1.2) * 100.0
    return int(max(0, min(100, round(pct))))


def classify_rf_link(rssi: int) -> str:
    """Classifies SX1276 LoRa signal strength in dBm."""
    if rssi is None:
        return "UNKNOWN"
    if rssi >= -85:
        return "STRONG"
    if rssi >= -100:
        return "FAIR"
    return "WEAK"


def compute_node_health(node_row: dict, latest: dict, unack_alerts: int, stale_after_seconds: int = 300) -> dict:
    """Computes connectivity, battery, RF link, and alert health diagnostics for a node."""
    last_seen_str = node_row.get("last_seen") or (latest.get("timestamp") if latest else None)
    age_seconds = None
    connectivity = "AWAITING_DATA"

    if last_seen_str:
        try:
            seen_dt = datetime.strptime(last_seen_str, "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)
            age_seconds = max(0, int((datetime.now(timezone.utc) - seen_dt).total_seconds()))
            connectivity = "ONLINE" if age_seconds <= stale_after_seconds else "STALE"
        except ValueError:
            connectivity = "UNKNOWN"

    battery_v = latest["battery_voltage"] if latest else None
    rssi = latest["rssi"] if latest else None
    snr = latest["snr"] if latest else None

    return {
        "node_id": node_row["node_id"],
        "name": node_row["name"],
        "pond_type": node_row.get("pond_type", "Freshwater"),
        "salinity_ppt": node_row.get("salinity_ppt", 0.0),
        "altitude_m": node_row.get("altitude_m", 0.0),
        "connectivity": connectivity,
        "last_seen": last_seen_str,
        "age_seconds": age_seconds,
        "battery_voltage": battery_v,
        "battery_pct": estimate_battery_pct(battery_v),
        "low_battery": (battery_v is not None and battery_v < 3.45),
        "rssi": rssi,
        "snr": snr,
        "rf_quality": classify_rf_link(rssi),
        "unack_alerts": unack_alerts,
        "latest": latest,
    }


def get_node_diagnostics(node_id: int, stale_after_seconds: int = 300) -> dict:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM nodes WHERE node_id = ?", (node_id,))
    node_row = cursor.fetchone()
    if not node_row:
        conn.close()
        return None
    cursor.execute("SELECT COUNT(*) FROM alerts WHERE node_id = ? AND acknowledged = 0", (node_id,))
    unack = cursor.fetchone()[0]
    conn.close()
    latest = get_latest_reading(node_id)
    return compute_node_health(dict(node_row), latest, unack, stale_after_seconds=stale_after_seconds)


def get_nodes_with_health(stale_after_seconds: int = 300) -> list:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM nodes ORDER BY node_id ASC")
    node_rows = [dict(r) for r in cursor.fetchall()]

    cursor.execute("SELECT node_id, COUNT(*) AS cnt FROM alerts WHERE acknowledged = 0 GROUP BY node_id")
    alert_counts = {r["node_id"]: r["cnt"] for r in cursor.fetchall()}
    conn.close()

    results = []
    for row in node_rows:
        nid = row["node_id"]
        latest = get_latest_reading(nid)
        results.append(compute_node_health(row, latest, alert_counts.get(nid, 0), stale_after_seconds))
    return results


if __name__ == "__main__":
    init_db()
