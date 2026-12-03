"""
PondSense SMS / Webhook Fallback Alert Dispatcher
Provides an independent escalation channel (JSON webhook for Fast2SMS / Twilio / ntfy / IFTTT)
when Telegram is unreachable or when farmers rely on GSM SMS alerts on feature phones.
"""

import json
import os
import time
import urllib.request
from datetime import datetime

ALERT_WEBHOOK_URL = os.environ.get("PONDSENSE_ALERT_WEBHOOK_URL", "")
FARMER_PHONE_NUMBER = os.environ.get("PONDSENSE_FARMER_PHONE", "")
COOLDOWN_PERIOD_SEC = 300
_last_fallback_time = {}


def build_fallback_payload(
    node_id: int,
    hazard_type: str,
    current_value: float,
    unit: str,
    action_message: str,
    severity: str = "CRITICAL",
) -> dict:
    """Formats a structured JSON alert payload suitable for SMS gateways or webhook relays."""
    timestamp_iso = datetime.now().isoformat(timespec="seconds")
    sms_text = (
        f"PONDSENSE {severity}: Pond #{node_id} {hazard_type} = "
        f"{current_value:.2f} {unit}. {action_message}"
    )
    return {
        "source": "PondSense",
        "node_id": node_id,
        "severity": severity,
        "hazard": hazard_type,
        "value": round(current_value, 2),
        "unit": unit,
        "action": action_message,
        "phone": FARMER_PHONE_NUMBER or "UNCONFIGURED",
        "sms_text": sms_text,
        "timestamp": timestamp_iso,
    }


def send_fallback_alert(
    node_id: int,
    hazard_type: str,
    current_value: float,
    unit: str,
    action_message: str,
    severity: str = "CRITICAL",
) -> bool:
    """
    Sends an alert to the configured SMS/webhook endpoint with 5-minute cooldown protection.
    Logs cleanly in simulation mode when PONDSENSE_ALERT_WEBHOOK_URL is unset.
    """
    now = time.time()
    key = f"{node_id}_{hazard_type}_{severity}"
    if key in _last_fallback_time and (now - _last_fallback_time[key] < COOLDOWN_PERIOD_SEC):
        print(f"[SMS/WEBHOOK] Cooldown active for {key}. Skipping duplicate fallback.")
        return False

    _last_fallback_time[key] = now
    payload = build_fallback_payload(node_id, hazard_type, current_value, unit, action_message, severity)

    if not ALERT_WEBHOOK_URL:
        print(f"[SMS/WEBHOOK SIM] {payload['sms_text']}")
        return True

    try:
        body = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            ALERT_WEBHOOK_URL,
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=5) as resp:
            if 200 <= resp.status < 300:
                print(f"[SMS/WEBHOOK] Dispatched {severity} alert (HTTP {resp.status})")
                return True
            print(f"[SMS/WEBHOOK] Unexpected HTTP status: {resp.status}")
            return False
    except Exception as exc:
        print(f"[SMS/WEBHOOK] Delivery failed: {exc}")
        return False


if __name__ == "__main__":
    send_fallback_alert(
        node_id=1,
        hazard_type="Dissolved Oxygen Crash",
        current_value=2.45,
        unit="mg/L",
        action_message="Switch on pond aerators now!",
        severity="CRITICAL",
    )
