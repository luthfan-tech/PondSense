"""
Integration and safety rule tests for PondSense backend:
- SQLite persistence
- Rule engine threshold evaluations
- Hypoxia alert dispatch (Telegram + SMS/Webhook fallback)
- MQTT & Home Assistant Auto-Discovery payloads
"""

import unittest
import os
import sys
import json

# Add backend and scripts directories to module search path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../backend")))
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../scripts")))

from database import (
    init_db,
    insert_telemetry,
    get_latest_reading,
    get_historical_readings,
    log_alert,
    get_connection,
    upsert_node,
    touch_node_last_seen,
    get_nodes_with_health,
    get_node_diagnostics,
    estimate_battery_pct,
    classify_rf_link,
    get_telemetry_summary,
)
from demo_runner import seed_demo_ponds_and_history
from app import app as flask_app
from advisory import compute_pond_advisory
from telegram_alerts import send_telegram_alert
from mqtt_publisher import build_ha_discovery_payloads, publish_telemetry_mqtt
from sms_webhook_alerts import build_fallback_payload, send_fallback_alert
from serial_bridge import process_telemetry_line


class TestBackendPipeline(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        init_db()

    def test_database_insert_and_retrieve(self):
        sample = {
            "node_id": 99,
            "msg_id": 1001,
            "water_temp": 28.5,
            "ph": 7.35,
            "turbidity": 12.0,
            "do": 6.2,
            "battery": 4.12,
            "rssi": -82,
            "snr": 8.5,
            "status": "NORMAL"
        }
        rec_id = insert_telemetry(sample)
        self.assertGreater(rec_id, 0)

        latest = get_latest_reading(99)
        self.assertIsNotNone(latest)
        self.assertEqual(latest["message_id"], 1001)
        self.assertAlmostEqual(latest["water_temp"], 28.5)
        self.assertAlmostEqual(latest["ph"], 7.35)
        self.assertAlmostEqual(latest["dissolved_oxygen"], 6.2)

    def test_hypoxia_alert_logging(self):
        log_alert(
            node_id=1,
            parameter="Dissolved Oxygen",
            value=2.40,
            threshold=3.0,
            severity="CRITICAL",
            message="Test critical hypoxia alert"
        )
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM alerts WHERE node_id = 1 AND severity = 'CRITICAL' ORDER BY id DESC LIMIT 1")
        row = cursor.fetchone()
        conn.close()
        self.assertIsNotNone(row)
        self.assertEqual(row["parameter"], "Dissolved Oxygen")
        self.assertAlmostEqual(row["value"], 2.40)

    def test_telegram_dispatcher_mock(self):
        """Verifies dispatcher completes without exception under test mode."""
        success = send_telegram_alert(
            node_id=1,
            hazard_type="Test Hypoxia",
            current_value=2.5,
            unit="mg/L",
            action_message="Test action",
            severity="CRITICAL"
        )
        self.assertTrue(success)

    def test_ha_mqtt_discovery_payloads(self):
        """Home Assistant auto-discovery must expose 6 sensor entities for a node."""
        configs = build_ha_discovery_payloads(node_id=2, prefix="pondsense")
        self.assertEqual(len(configs), 6)

        topics = [t for t, _ in configs]
        self.assertIn("homeassistant/sensor/pondsense_2_dissolved_oxygen/config", topics)
        self.assertIn("homeassistant/sensor/pondsense_2_water_temp/config", topics)

        do_payload = dict(configs)["homeassistant/sensor/pondsense_2_dissolved_oxygen/config"]
        self.assertEqual(do_payload["state_topic"], "pondsense/node/2/telemetry")
        self.assertEqual(do_payload["unit_of_measurement"], "mg/L")

    def test_mqtt_publisher_offline_fallback(self):
        """MQTT publisher must succeed cleanly in simulation mode when no broker is set."""
        ok = publish_telemetry_mqtt({
            "node_id": 1, "msg_id": 50, "water_temp": 27.9,
            "ph": 7.2, "turbidity": 10.5, "do": 5.9, "battery": 4.05
        })
        self.assertTrue(ok)

    def test_sms_webhook_fallback_payload_and_mock(self):
        """SMS/Webhook payload formats compact emergency text and simulates safely offline."""
        payload = build_fallback_payload(
            node_id=1,
            hazard_type="DO Crash",
            current_value=2.35,
            unit="mg/L",
            action_message="Start aerator",
            severity="CRITICAL",
        )
        self.assertIn("2.35 mg/L", payload["sms_text"])
        self.assertTrue(send_fallback_alert(1, "UnitTest DO Crash", 2.35, "mg/L", "Start aerator"))

    def test_serial_bridge_end_to_end_pipeline(self):
        """Validates JSON packet ingestion through SQLite, MQTT sim, and hypoxia alerting."""
        sample_json = json.dumps({
            "node_id": 88,
            "msg_id": 777,
            "water_temp": 29.1,
            "ph": 7.4,
            "turbidity": 18.0,
            "do": 2.6,
            "battery": 3.95,
            "rssi": -87,
            "snr": 7.2,
            "status": "CRITICAL_HYPOXIA"
        })
        process_telemetry_line(sample_json)
        latest = get_latest_reading(88)
        self.assertIsNotNone(latest)
        self.assertEqual(latest["message_id"], 777)
        self.assertAlmostEqual(latest["dissolved_oxygen"], 2.6)

    def test_multi_node_registry_and_health_diagnostics(self):
        """Validates node registration, battery SoC estimation, RF quality, and stale detection."""
        self.assertEqual(estimate_battery_pct(4.2), 100)
        self.assertEqual(estimate_battery_pct(3.0), 0)
        self.assertEqual(classify_rf_link(-80), "STRONG")
        self.assertEqual(classify_rf_link(-95), "FAIR")
        self.assertEqual(classify_rf_link(-112), "WEAK")

        upsert_node(2, "Pond #2 (Grow-Out)", "Brackish", salinity_ppt=18.0, altitude_m=5.0)
        touch_node_last_seen(2, seen_at="2020-01-01 00:00:00")

        diag_stale = get_node_diagnostics(2, stale_after_seconds=300)
        self.assertIsNotNone(diag_stale)
        self.assertEqual(diag_stale["connectivity"], "STALE")
        self.assertEqual(diag_stale["pond_type"], "Brackish")

        all_nodes = get_nodes_with_health()
        self.assertTrue(any(n["node_id"] == 2 for n in all_nodes))

    def test_flask_api_nodes_and_diagnostics_endpoints(self):
        """Exercises /api/nodes and /api/diagnostics/<id> via Flask test client."""
        client = flask_app.test_client()
        post_res = client.post("/api/nodes", json={"node_id": 3, "name": "Pond #3 (Broodstock)"})
        self.assertEqual(post_res.status_code, 201)

        list_res = client.get("/api/nodes")
        self.assertEqual(list_res.status_code, 200)
        nodes = list_res.get_json()
        self.assertTrue(any(n["node_id"] == 3 and n["name"] == "Pond #3 (Broodstock)" for n in nodes))

        diag_res = client.get("/api/diagnostics/3")
        self.assertEqual(diag_res.status_code, 200)
        self.assertEqual(diag_res.get_json()["name"], "Pond #3 (Broodstock)")

        missing_res = client.get("/api/diagnostics/250")
        self.assertEqual(missing_res.status_code, 404)
        out_of_range_res = client.get("/api/diagnostics/99999")
        self.assertEqual(out_of_range_res.status_code, 400)

    def test_24h_summary_and_csv_export_endpoints(self):
        """Verifies 24h summary aggregation and downloadable CSV export output."""
        insert_telemetry({
            "node_id": 44, "msg_id": 1, "water_temp": 26.0, "ph": 7.1,
            "turbidity": 12.0, "do": 6.0, "battery": 4.10
        })
        insert_telemetry({
            "node_id": 44, "msg_id": 2, "water_temp": 28.0, "ph": 7.5,
            "turbidity": 18.0, "do": 2.4, "battery": 4.00, "status": "CRITICAL_HYPOXIA"
        })

        summary = get_telemetry_summary(node_id=44, hours=24)
        self.assertGreaterEqual(summary["sample_count"], 2)
        self.assertAlmostEqual(summary["min_do"], 2.4)
        self.assertAlmostEqual(summary["max_do"], 6.0)
        self.assertGreaterEqual(summary["hypoxia_events"], 1)

        client = flask_app.test_client()
        sum_res = client.get("/api/telemetry/summary?node_id=44&hours=24")
        self.assertEqual(sum_res.status_code, 200)
        self.assertEqual(sum_res.get_json()["node_id"], 44)

        csv_res = client.get("/api/telemetry/export?node_id=44&hours=24")
        self.assertEqual(csv_res.status_code, 200)
        self.assertIn("text/csv", csv_res.content_type)
        self.assertIn('filename="pondsense_node_44_24h.csv"', csv_res.headers.get("Content-Disposition", ""))
        csv_text = csv_res.get_data(as_text=True)
        self.assertIn("timestamp_utc,node_id,message_id,water_temp_c,ph", csv_text)
        self.assertIn("2.4", csv_text)

    def test_aquaculture_advisory_engine_and_endpoint(self):
        """Verifies feeding ration scaling, aerator recommendations, and /api/advisory."""
        optimal = compute_pond_advisory({
            "node_id": 1, "dissolved_oxygen": 6.2, "water_temp": 28.0, "ph": 7.4, "turbidity": 18.0
        })
        self.assertEqual(optimal["feeding_ration_pct"], 100)
        self.assertEqual(optimal["aeration_action"], "AERATION_STANDBY")
        self.assertEqual(optimal["overall_risk"], "OPTIMAL")

        hypoxia = compute_pond_advisory({
            "node_id": 1, "dissolved_oxygen": 2.4, "water_temp": 29.0, "ph": 7.3, "turbidity": 20.0
        })
        self.assertEqual(hypoxia["feeding_ration_pct"], 0)
        self.assertEqual(hypoxia["aeration_action"], "RUN_EMERGENCY_AERATORS")
        self.assertEqual(hypoxia["overall_risk"], "CRITICAL")

        acidic_cool = compute_pond_advisory({
            "node_id": 1, "dissolved_oxygen": 5.0, "water_temp": 22.0, "ph": 6.1, "turbidity": 30.0
        })
        self.assertEqual(acidic_cool["feeding_ration_pct"], 50)
        self.assertIn("lime", acidic_cool["water_tip"].lower())

        client = flask_app.test_client()
        adv_res = client.get("/api/advisory?node_id=1")
        self.assertEqual(adv_res.status_code, 200)
        payload = adv_res.get_json()
        self.assertIn("feeding_ration_pct", payload)
        self.assertIn("aeration_action", payload)

    def test_demo_seeder_populates_diurnal_history(self):
        """Verifies one-command demo seeder populates two ponds and chartable history."""
        seed_demo_ponds_and_history(points_per_pond=10)
        hist_1 = get_historical_readings(node_id=1, limit=25)
        hist_2 = get_historical_readings(node_id=2, limit=25)
        self.assertGreaterEqual(len(hist_1), 10)
        self.assertGreaterEqual(len(hist_2), 10)
        nodes = get_nodes_with_health()
        self.assertTrue(any(n["node_id"] == 1 for n in nodes))
        self.assertTrue(any(n["node_id"] == 2 for n in nodes))

    def test_api_input_validation_and_security_headers(self):
        """Verifies strict bounds validation (HTTP 400/404), CSV formula escaping, and security headers."""
        client = flask_app.test_client()

        # 1. Invalid POST /api/nodes payloads -> 400
        bad_id = client.post("/api/nodes", json={"node_id": 999, "name": "Bad Node"})
        self.assertEqual(bad_id.status_code, 400)

        bad_type = client.post("/api/nodes", json={"node_id": 5, "name": "Pond 5", "pond_type": "Lava"})
        self.assertEqual(bad_type.status_code, 400)

        empty_name = client.post("/api/nodes", json={"node_id": 5, "name": "   "})
        self.assertEqual(empty_name.status_code, 400)

        # 2. Invalid query parameters -> 400
        bad_limit = client.get("/api/telemetry/history?node_id=1&limit=9999")
        self.assertEqual(bad_limit.status_code, 400)

        bad_hours = client.get("/api/telemetry/summary?node_id=1&hours=0")
        self.assertEqual(bad_hours.status_code, 400)

        # 3. Nonexistent alert ack -> 404
        missing_ack = client.post("/api/alerts/999999/ack")
        self.assertEqual(missing_ack.status_code, 404)

        # 4. Security headers present
        health_res = client.get("/api/health")
        self.assertEqual(health_res.headers.get("X-Content-Type-Options"), "nosniff")
        self.assertEqual(health_res.headers.get("X-Frame-Options"), "SAMEORIGIN")

        # 5. CSV formula neutralization
        insert_telemetry({
            "node_id": 77, "msg_id": 1, "water_temp": 27.0, "ph": 7.0,
            "turbidity": 10.0, "do": 5.5, "battery": 4.0, "status": "=CMD|'/C calc'!A0"
        })
        csv_res = client.get("/api/telemetry/export?node_id=77&hours=24")
        self.assertEqual(csv_res.status_code, 200)
        self.assertIn("'=CMD|'/C calc'!A0", csv_res.get_data(as_text=True))


if __name__ == "__main__":
    unittest.main()
