"""
PondSense MQTT & Home Assistant Auto-Discovery Publisher
Publishes real-time aquaculture telemetry to an MQTT broker and registers
Home Assistant sensor entities automatically via MQTT discovery topics.
Falls back cleanly to simulation logging if paho-mqtt or broker config is absent.
"""

import json
import os

MQTT_BROKER = os.environ.get("PONDSENSE_MQTT_BROKER", "")
MQTT_PORT = int(os.environ.get("PONDSENSE_MQTT_PORT", "1883"))
MQTT_USER = os.environ.get("PONDSENSE_MQTT_USER", "")
MQTT_PASSWORD = os.environ.get("PONDSENSE_MQTT_PASSWORD", "")
MQTT_PREFIX = os.environ.get("PONDSENSE_MQTT_PREFIX", "pondsense")

# Sensor metadata for Home Assistant MQTT Auto-Discovery
HA_SENSOR_SPECS = [
    ("dissolved_oxygen", "do", "Dissolved Oxygen", "mg/L", None, "mdi:fish"),
    ("ph", "ph", "Water pH", "pH", "ph", "mdi:ph"),
    ("water_temp", "water_temp", "Water Temperature", "°C", "temperature", "mdi:thermometer-water"),
    ("turbidity", "turbidity", "Turbidity", "NTU", None, "mdi:water-opacity"),
    ("battery_voltage", "battery", "Buoy Battery", "V", "voltage", "mdi:battery"),
    ("rssi", "rssi", "LoRa RSSI", "dBm", "signal_strength", "mdi:antenna"),
]


def build_ha_discovery_payloads(node_id: int, prefix: str = MQTT_PREFIX) -> list:
    """Builds Home Assistant MQTT discovery (topic, payload_dict) pairs for a buoy node."""
    state_topic = f"{prefix}/node/{node_id}/telemetry"
    device_block = {
        "identifiers": [f"pondsense_node_{node_id}"],
        "name": f"PondSense Buoy #{node_id}",
        "model": "PondSense Solar LoRa Buoy v1",
        "manufacturer": "PondSense Open-Source",
    }

    configs = []
    for metric_id, json_key, friendly_name, unit, device_class, icon in HA_SENSOR_SPECS:
        discovery_topic = f"homeassistant/sensor/pondsense_{node_id}_{metric_id}/config"
        payload = {
            "name": f"Pond #{node_id} {friendly_name}",
            "unique_id": f"pondsense_{node_id}_{metric_id}",
            "state_topic": state_topic,
            "value_template": f"{{{{ value_json.{json_key} }}}}",
            "unit_of_measurement": unit,
            "icon": icon,
            "device": device_block,
        }
        if device_class:
            payload["device_class"] = device_class
        configs.append((discovery_topic, payload))
    return configs


def _normalize_telemetry_payload(data: dict) -> dict:
    """Ensures consistent field keys on the published MQTT JSON payload."""
    return {
        "node_id": data.get("node_id", 1),
        "msg_id": data.get("msg_id", 0),
        "water_temp": data.get("water_temp", 25.0),
        "ph": data.get("ph", 7.0),
        "turbidity": data.get("turbidity", 0.0),
        "do": data.get("do", 5.0),
        "battery": data.get("battery", 4.0),
        "rssi": data.get("rssi", -85),
        "snr": data.get("snr", 8.0),
        "status": data.get("status", "NORMAL"),
    }


def publish_telemetry_mqtt(data: dict) -> bool:
    """
    Publishes Home Assistant discovery configs (once per runtime) and telemetry state.
    Returns True if published or cleanly simulated when offline.
    """
    node_id = int(data.get("node_id", 1))
    state_topic = f"{MQTT_PREFIX}/node/{node_id}/telemetry"
    payload = _normalize_telemetry_payload(data)

    if not MQTT_BROKER:
        print(f"[MQTT SIM] Topic: {state_topic} | Payload: {json.dumps(payload)}")
        return True

    try:
        import paho.mqtt.publish as mqtt_publish
    except ImportError:
        print("[MQTT] paho-mqtt not installed. Falling back to simulation log.")
        print(f"[MQTT SIM] Topic: {state_topic} | Payload: {json.dumps(payload)}")
        return True

    auth = {"username": MQTT_USER, "password": MQTT_PASSWORD} if MQTT_USER else None
    messages = [{"topic": state_topic, "payload": json.dumps(payload), "retain": True}]

    for disc_topic, disc_payload in build_ha_discovery_payloads(node_id):
        messages.append({"topic": disc_topic, "payload": json.dumps(disc_payload), "retain": True})

    try:
        mqtt_publish.multiple(messages, hostname=MQTT_BROKER, port=MQTT_PORT, auth=auth)
        print(f"[MQTT] Published {len(messages)} MQTT messages to {MQTT_BROKER}:{MQTT_PORT}")
        return True
    except Exception as exc:
        print(f"[MQTT] Broker publish error ({MQTT_BROKER}:{MQTT_PORT}): {exc}")
        return False


if __name__ == "__main__":
    sample = {
        "node_id": 1,
        "msg_id": 42,
        "water_temp": 28.4,
        "ph": 7.35,
        "turbidity": 14.2,
        "do": 5.85,
        "battery": 4.08,
        "rssi": -84,
        "snr": 8.2,
        "status": "NORMAL",
    }
    publish_telemetry_mqtt(sample)
    print(f"[MQTT] Built {len(build_ha_discovery_payloads(1))} Home Assistant auto-discovery configs.")
