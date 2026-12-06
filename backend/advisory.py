"""
PondSense Aquaculture Feeding & Aeration Advisory Engine
Translates real-time water quality telemetry into actionable farm operations:
- Aerator dispatch guidance (hypoxia prevention)
- Metabolic feeding ration scaling (0% / 50% / 100%)
- Water chemistry / lime / exchange management advice
"""


def compute_pond_advisory(reading: dict) -> dict:
    """
    Evaluates a telemetry snapshot and produces structured feeding, aeration,
    and water-care recommendations for smallholder fish farmers.
    """
    if not reading:
        return {
            "aeration_action": "AWAITING_DATA",
            "aeration_message": "Waiting for telemetry packet from pond buoy.",
            "feeding_ration_pct": 0,
            "feeding_status": "HOLD",
            "feeding_message": "Wait for live telemetry before feeding.",
            "water_tip": "Check buoy gateway power and LoRa link.",
            "overall_risk": "UNKNOWN",
        }

    do_val = float(reading.get("dissolved_oxygen", 5.5))
    temp_c = float(reading.get("water_temp", 28.0))
    ph_val = float(reading.get("ph", 7.4))
    turb_ntu = float(reading.get("turbidity", 15.0))

    # 1. Aeration guidance
    if do_val < 3.0:
        aeration_action = "RUN_EMERGENCY_AERATORS"
        aeration_message = "Turn on ALL paddlewheel aerators immediately!"
        overall_risk = "CRITICAL"
    elif do_val < 4.5:
        aeration_action = "RUN_PREVENTIVE_AERATION"
        aeration_message = "Run 1 aerator to build oxygen buffer before nightfall."
        overall_risk = "CAUTION"
    else:
        aeration_action = "AERATION_STANDBY"
        aeration_message = "Dissolved oxygen safe; aerators can remain on standby."
        overall_risk = "OPTIMAL"

    # 2. Feeding ration evaluation
    stop_reasons = []
    reduce_reasons = []

    if do_val < 3.5:
        stop_reasons.append(f"low DO ({do_val:.2f} mg/L)")
    elif do_val < 4.5:
        reduce_reasons.append(f"moderate DO ({do_val:.2f} mg/L)")

    if temp_c < 18.0 or temp_c > 34.0:
        stop_reasons.append(f"extreme temp ({temp_c:.1f}°C)")
    elif temp_c < 24.0 or temp_c > 32.0:
        reduce_reasons.append(f"sub-optimal temp ({temp_c:.1f}°C)")

    if ph_val < 6.0 or ph_val > 9.0:
        stop_reasons.append(f"extreme pH ({ph_val:.2f})")

    if turb_ntu > 100.0:
        reduce_reasons.append(f"heavy turbidity ({turb_ntu:.0f} NTU)")

    if stop_reasons:
        feeding_ration_pct = 0
        feeding_status = "STOP FEEDING"
        feeding_message = "Halt feeding immediately due to " + ", ".join(stop_reasons) + "."
        if overall_risk == "OPTIMAL":
            overall_risk = "CAUTION"
    elif reduce_reasons:
        feeding_ration_pct = 50
        feeding_status = "REDUCE (50%)"
        feeding_message = "Feed half ration due to " + ", ".join(reduce_reasons) + "."
        if overall_risk == "OPTIMAL":
            overall_risk = "CAUTION"
    else:
        feeding_ration_pct = 100
        feeding_status = "FULL RATION (100%)"
        feeding_message = "Optimal metabolic window for normal scheduled feeding."

    # 3. Pond water chemistry & management tips
    tips = []
    if ph_val < 6.5:
        tips.append("Low pH: apply agricultural lime (CaCO3) to restore alkalinity buffer.")
    elif ph_val > 8.5:
        if temp_c > 28.0:
            tips.append("High pH + warm water: elevated toxic NH3 risk; perform partial water exchange.")
        else:
            tips.append("High pH: monitor algae photosynthesis swing and avoid over-liming.")

    if turb_ntu > 100.0:
        tips.append("High turbidity (>100 NTU): check bund runoff and pause pond fertilization.")

    if not tips:
        tips.append("Water chemistry balanced; continue routine twice-daily pond checks.")

    return {
        "node_id": reading.get("node_id", 1),
        "aeration_action": aeration_action,
        "aeration_message": aeration_message,
        "feeding_ration_pct": feeding_ration_pct,
        "feeding_status": feeding_status,
        "feeding_message": feeding_message,
        "water_tip": " ".join(tips),
        "overall_risk": overall_risk,
    }
