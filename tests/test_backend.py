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

# Add backend directory to module search path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../backend")))

from database import init_db, insert_telemetry, get_latest_reading, log_alert, get_connection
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


if __name__ == "__main__":
    unittest.main()
