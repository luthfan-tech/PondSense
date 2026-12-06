"""
PondSense REST API Server
Exposes multi-node aquaculture telemetry, pond registry, health diagnostics, and alert feeds.
"""

import csv
import io
from flask import Flask, Response, jsonify, request, send_from_directory
from flask_cors import CORS
import database
import advisory

app = Flask(__name__, static_folder="../dashboard", static_url_path="/")
CORS(app)

# Ensure database tables exist
database.init_db()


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
        payload = request.get_json(silent=True) or {}
        if "node_id" not in payload or "name" not in payload:
            return jsonify({"error": "Both 'node_id' and 'name' are required"}), 400
        database.upsert_node(
            node_id=int(payload["node_id"]),
            name=str(payload["name"]).strip(),
            pond_type=str(payload.get("pond_type", "Freshwater")),
            salinity_ppt=float(payload.get("salinity_ppt", 0.0)),
            altitude_m=float(payload.get("altitude_m", 0.0)),
        )
        return jsonify({"success": True, "node_id": int(payload["node_id"])}), 201

    stale_sec = request.args.get("stale_sec", default=300, type=int)
    return jsonify(database.get_nodes_with_health(stale_after_seconds=stale_sec))


@app.route("/api/diagnostics/<int:node_id>", methods=["GET"])
def node_diagnostics(node_id):
    stale_sec = request.args.get("stale_sec", default=300, type=int)
    diag = database.get_node_diagnostics(node_id, stale_after_seconds=stale_sec)
    if not diag:
        return jsonify({"error": f"Node #{node_id} not registered"}), 404
    return jsonify(diag)


@app.route("/api/telemetry/latest", methods=["GET"])
def get_latest():
    node_id = request.args.get("node_id", default=1, type=int)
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
    node_id = request.args.get("node_id", default=1, type=int)
    limit = request.args.get("limit", default=50, type=int)
    history = database.get_historical_readings(node_id, limit)
    return jsonify(history)


@app.route("/api/telemetry/summary", methods=["GET"])
def get_summary():
    node_id = request.args.get("node_id", default=1, type=int)
    hours = request.args.get("hours", default=24, type=int)
    return jsonify(database.get_telemetry_summary(node_id=node_id, hours=hours))


@app.route("/api/advisory", methods=["GET"])
def get_advisory():
    node_id = request.args.get("node_id", default=1, type=int)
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
    node_id = request.args.get("node_id", default=1, type=int)
    hours = request.args.get("hours", default=24, type=int)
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
            r["timestamp"],
            r["node_id"],
            r["message_id"],
            r["water_temp"],
            r["ph"],
            r["turbidity"],
            r["dissolved_oxygen"],
            r["battery_voltage"],
            r["rssi"],
            r["snr"],
            r["status"],
        ])

    filename = f"pondsense_node_{node_id}_{hours}h.csv"
    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.route("/api/alerts", methods=["GET"])
def get_alerts():
    node_id = request.args.get("node_id", default=None, type=int)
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
    conn = database.get_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE alerts SET acknowledged = 1 WHERE id = ?", (alert_id,))
    conn.commit()
    conn.close()
    return jsonify({"success": True, "alert_id": alert_id})


if __name__ == "__main__":
    print("[API] Starting PondSense Web Server on http://0.0.0.0:5000")
    app.run(host="0.0.0.0", port=5000, debug=True)
