"""
PondSense REST API Server
Exposes multi-node aquaculture telemetry, pond registry, health diagnostics,
CSV export, advisory feeds, and alert management with strict input validation.
"""

import csv
import io
import os
from flask import Flask, Response, jsonify, request, send_from_directory
from flask_cors import CORS
import database
import advisory

app = Flask(__name__, static_folder="../dashboard", static_url_path="/")
CORS(app)

VALID_POND_TYPES = {"Freshwater", "Brackish", "Marine"}

# Ensure database tables exist
database.init_db()


def _parse_int_arg(name: str, default: int, min_val: int, max_val: int) -> tuple:
    """Validates and bounds an integer query parameter. Returns (value, error_response_or_None)."""
    raw = request.args.get(name, default=None)
    if raw is None or raw == "":
        return default, None
    try:
        val = int(raw)
    except ValueError:
        return None, (jsonify({"error": f"Parameter '{name}' must be an integer"}), 400)
    if val < min_val or val > max_val:
        return None, (jsonify({"error": f"Parameter '{name}' must be between {min_val} and {max_val}"}), 400)
    return val, None


def _sanitize_csv_cell(value):
    """Neutralizes spreadsheet formula injection on string CSV cells."""
    if isinstance(value, str) and value.startswith(("=", "+", "-", "@", "\t", "\r")):
        return "'" + value
    return value


@app.after_request
def add_security_headers(response):
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
    response.headers.setdefault("Referrer-Policy", "no-referrer")
    return response


@app.errorhandler(404)
def handle_not_found(err):
    if request.path.startswith("/api/"):
        return jsonify({"error": "Endpoint or resource not found"}), 404
    return err


@app.route("/")
def serve_dashboard():
    return send_from_directory(app.static_folder, "index.html")


@app.route("/<path:path>")
def serve_static_files(path):
    return send_from_directory(app.static_folder, path)


@app.route("/api/health", methods=["GET"])
def healthcheck():
    conn = database.get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM telemetry")
    count = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM nodes")
    node_count = cursor.fetchone()[0]
    conn.close()
    return jsonify({
        "status": "ONLINE",
        "service": "PondSense Gateway API",
        "telemetry_records": count,
        "registered_nodes": node_count,
        "frequency": "865.0 MHz (India ISM)"
    })


@app.route("/api/nodes", methods=["GET", "POST"])
def nodes_endpoint():
    if request.method == "POST":
        payload = request.get_json(silent=True)
        if not isinstance(payload, dict):
            return jsonify({"error": "Request body must be a valid JSON object"}), 400

        if "node_id" not in payload or "name" not in payload:
            return jsonify({"error": "Both 'node_id' and 'name' are required"}), 400

        try:
            node_id = int(payload["node_id"])
            salinity_ppt = float(payload.get("salinity_ppt", 0.0))
            altitude_m = float(payload.get("altitude_m", 0.0))
        except (TypeError, ValueError):
            return jsonify({"error": "'node_id', 'salinity_ppt', and 'altitude_m' must be numeric"}), 400

        name = str(payload["name"]).strip()
        pond_type = str(payload.get("pond_type", "Freshwater")).strip()

        if not (1 <= node_id <= 255):
            return jsonify({"error": "'node_id' must be between 1 and 255"}), 400
        if not (1 <= len(name) <= 80):
            return jsonify({"error": "'name' must be 1 to 80 characters"}), 400
        if pond_type not in VALID_POND_TYPES:
            return jsonify({"error": f"'pond_type' must be one of {sorted(VALID_POND_TYPES)}"}), 400
        if not (0.0 <= salinity_ppt <= 50.0):
            return jsonify({"error": "'salinity_ppt' must be between 0.0 and 50.0"}), 400
        if not (0.0 <= altitude_m <= 6000.0):
            return jsonify({"error": "'altitude_m' must be between 0.0 and 6000.0"}), 400

        database.upsert_node(
            node_id=node_id,
            name=name,
            pond_type=pond_type,
            salinity_ppt=salinity_ppt,
            altitude_m=altitude_m,
        )
        return jsonify({"success": True, "node_id": node_id}), 201

    stale_sec, err = _parse_int_arg("stale_sec", default=300, min_val=30, max_val=86400)
    if err:
        return err
    return jsonify(database.get_nodes_with_health(stale_after_seconds=stale_sec))


@app.route("/api/diagnostics/<int:node_id>", methods=["GET"])
def node_diagnostics(node_id):
    if not (1 <= node_id <= 255):
        return jsonify({"error": "'node_id' must be between 1 and 255"}), 400
    stale_sec, err = _parse_int_arg("stale_sec", default=300, min_val=30, max_val=86400)
    if err:
        return err
    diag = database.get_node_diagnostics(node_id, stale_after_seconds=stale_sec)
    if not diag:
        return jsonify({"error": f"Node #{node_id} not registered"}), 404
    return jsonify(diag)


@app.route("/api/telemetry/latest", methods=["GET"])
def get_latest():
    node_id, err = _parse_int_arg("node_id", default=1, min_val=1, max_val=255)
    if err:
        return err
    latest = database.get_latest_reading(node_id)
    if not latest:
        return jsonify({
            "node_id": node_id,
            "message_id": 0,
            "timestamp": "Waiting for RF telemetry...",
            "water_temp": 28.0,
            "ph": 7.4,
            "turbidity": 15.0,
            "dissolved_oxygen": 5.5,
            "battery_voltage": 4.10,
            "rssi": -85,
            "snr": 8.0,
            "status": "NORMAL"
        })
    return jsonify(latest)


@app.route("/api/telemetry/history", methods=["GET"])
def get_history():
    node_id, err = _parse_int_arg("node_id", default=1, min_val=1, max_val=255)
    if err:
        return err
    limit, err = _parse_int_arg("limit", default=50, min_val=1, max_val=500)
    if err:
        return err
    history = database.get_historical_readings(node_id, limit)
    return jsonify(history)


@app.route("/api/telemetry/summary", methods=["GET"])
def get_summary():
    node_id, err = _parse_int_arg("node_id", default=1, min_val=1, max_val=255)
    if err:
        return err
    hours, err = _parse_int_arg("hours", default=24, min_val=1, max_val=720)
    if err:
        return err
    return jsonify(database.get_telemetry_summary(node_id=node_id, hours=hours))


@app.route("/api/advisory", methods=["GET"])
def get_advisory():
    node_id, err = _parse_int_arg("node_id", default=1, min_val=1, max_val=255)
    if err:
        return err
    latest = database.get_latest_reading(node_id)
    if not latest:
        latest = {
            "node_id": node_id,
            "water_temp": 28.0,
            "ph": 7.4,
            "turbidity": 15.0,
            "dissolved_oxygen": 5.5,
        }
    return jsonify(advisory.compute_pond_advisory(latest))


@app.route("/api/telemetry/export", methods=["GET"])
def export_telemetry_csv():
    node_id, err = _parse_int_arg("node_id", default=1, min_val=1, max_val=255)
    if err:
        return err
    hours, err = _parse_int_arg("hours", default=24, min_val=1, max_val=720)
    if err:
        return err
    rows = database.get_telemetry_for_export(node_id=node_id, hours=hours)

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "timestamp_utc",
        "node_id",
        "message_id",
        "water_temp_c",
        "ph",
        "turbidity_ntu",
        "dissolved_oxygen_mg_l",
        "battery_voltage_v",
        "rssi_dbm",
        "snr_db",
        "status",
    ])
    for r in rows:
        writer.writerow([
            _sanitize_csv_cell(r["timestamp"]),
            r["node_id"],
            r["message_id"],
            r["water_temp"],
            r["ph"],
            r["turbidity"],
            r["dissolved_oxygen"],
            r["battery_voltage"],
            r["rssi"],
            r["snr"],
            _sanitize_csv_cell(r["status"]),
        ])

    filename = f"pondsense_node_{node_id}_{hours}h.csv"
    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.route("/api/alerts", methods=["GET"])
def get_alerts():
    node_id_raw = request.args.get("node_id", default=None)
    node_id = None
    if node_id_raw is not None and node_id_raw != "":
        node_id, err = _parse_int_arg("node_id", default=1, min_val=1, max_val=255)
        if err:
            return err

    conn = database.get_connection()
    cursor = conn.cursor()
    if node_id is not None:
        cursor.execute(
            "SELECT * FROM alerts WHERE acknowledged = 0 AND node_id = ? ORDER BY id DESC LIMIT 10",
            (node_id,),
        )
    else:
        cursor.execute("SELECT * FROM alerts WHERE acknowledged = 0 ORDER BY id DESC LIMIT 10")
    rows = cursor.fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


@app.route("/api/alerts/<int:alert_id>/ack", methods=["POST"])
def acknowledge_alert(alert_id):
    if alert_id < 1:
        return jsonify({"error": "'alert_id' must be positive"}), 400
    conn = database.get_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE alerts SET acknowledged = 1 WHERE id = ?", (alert_id,))
    updated = cursor.rowcount
    conn.commit()
    conn.close()
    if updated == 0:
        return jsonify({"error": f"Alert #{alert_id} not found"}), 404
    return jsonify({"success": True, "alert_id": alert_id})


if __name__ == "__main__":
    bind_host = os.environ.get("PONDSENSE_HOST", "127.0.0.1")
    bind_port = int(os.environ.get("PONDSENSE_PORT", "5000"))
    debug_mode = os.environ.get("PONDSENSE_DEBUG", "0") == "1"
    print(f"[API] Starting PondSense Web Server on http://{bind_host}:{bind_port} (debug={debug_mode})")
    app.run(host=bind_host, port=bind_port, debug=debug_mode)
