from app.schemas.prediction_request import PredictionRequest


def determine_failure_mode(
    request: PredictionRequest,
) -> str | None:
    if (
        request.temperature > 90
        and request.vibration > 10
    ):
        return "Severe bearing degradation indicators"

    if (
        request.temperature > 85
        and request.vibration > 7.1
    ):
        return "Bearing degradation"

    if (
        request.pressure < 4.5
        and request.flow_rate is not None
        and request.flow_rate < 95
    ):
        return "Cavitation or suction blockage"

    if (
        request.motor_temperature is not None
        and request.motor_temperature > 105
    ):
        return "Motor electrical overheating"

    if request.vibration > 7.1:
        return "Bearing wear, imbalance, or misalignment"

    if request.temperature > 85:
        return "Cooling or lubrication degradation"

    return None


def determine_maintenance_priority(
    request: PredictionRequest,
    anomaly_detected: bool,
    failure_probability: float,
) -> str:
    immediate_shutdown = (
        request.temperature > 90
        or request.vibration > 10
        or (
            request.temperature > 85
            and request.vibration > 7.1
        )
    )

    if immediate_shutdown:
        return "P1 - Immediate"

    if failure_probability >= 0.75:
        return "P2 - Urgent"

    if anomaly_detected or failure_probability >= 0.50:
        return "P3 - Planned"

    return "P4 - Routine"


def build_recommendations(
    request: PredictionRequest,
    failure_mode: str | None,
    maintenance_priority: str,
) -> list[str]:
    recommendations: list[str] = []

    if maintenance_priority.startswith("P1"):
        recommendations.extend([
            "Stop the machine using the approved shutdown procedure.",
            "Apply lockout/tagout before physical inspection.",
        ])

    if request.temperature > 85:
        recommendations.extend([
            "Confirm the temperature using a calibrated device.",
            "Inspect bearing lubrication for contamination or degradation.",
            "Inspect the cooling system and cooling-water circulation.",
        ])

    if request.vibration > 7.1:
        recommendations.extend([
            "Inspect the drive-end bearing for wear and excessive play.",
            "Inspect coupling and shaft alignment.",
            "Check the rotating assembly for imbalance or loose components.",
        ])

    if request.pressure < 5.0:
        recommendations.append(
            "Inspect the suction line for blockage or cavitation."
        )

    if failure_mode in {
        "Advanced bearing failure",
        "Severe bearing degradation indicators",
    }:
        recommendations.append(
            "Replace the bearing if inspection confirms degradation."
        )

    if not recommendations:
        recommendations.append(
            "Continue monitoring and follow the routine maintenance schedule."
        )

    return list(dict.fromkeys(recommendations))


def identify_root_causes(
    readings: dict,
    maintenance_records: list[dict],
) -> list[dict]:
    causes: list[dict] = []

    temperature = float(readings.get("temperature", 0))
    vibration = float(readings.get("vibration", 0))
    pressure = float(readings.get("pressure", 0))
    flow_rate = float(readings.get("flow_rate", 0))

    history_text = " ".join(
        record.get("description", "").lower()
        for record in maintenance_records
    )

    if temperature > 90 and vibration > 10:
        confidence = 0.80

        if "bearing" in history_text:
            confidence += 0.10

        if "grease" in history_text or "lubrication" in history_text:
            confidence += 0.05

        causes.append({
            "cause": "Drive-end bearing degradation",
            "confidence": min(confidence, 0.95),
            "evidence": [
                "Critical bearing temperature",
                "Severe vibration",
                "Previous bearing or lubrication findings",
            ],
        })

    if pressure < 4.5 and flow_rate < 95:
        causes.append({
            "cause": "Cavitation or suction blockage",
            "confidence": 0.82,
            "evidence": [
                "Low discharge pressure",
                "Low flow rate",
            ],
        })

    if vibration > 7.1 and "alignment" in history_text:
        causes.append({
            "cause": "Coupling or shaft misalignment",
            "confidence": 0.72,
            "evidence": [
                "Critical vibration",
                "Previous alignment maintenance",
            ],
        })

    if not causes:
        causes.append({
            "cause": "Cause not confirmed",
            "confidence": 0.30,
            "evidence": [
                "Insufficient evidence for a reliable root cause",
            ],
        })

    return sorted(
        causes,
        key=lambda item: item["confidence"],
        reverse=True,
    )




def determine_action(
    health_status: str,
    failure_probability: float,
    anomaly_detected: bool,
    shutdown_condition: bool,
    maintenance_priority: str | None = None,
) -> dict:
    """
    Determine maintenance action using safety conditions
    and the final calculated maintenance priority.

    P1 always takes precedence over lower-priority decisions.
    """

    final_priority = (
        maintenance_priority.split(" - ")[0].strip()
        if maintenance_priority
        else None
    )

    # Safety-critical shutdown takes precedence.
    if shutdown_condition or final_priority == "P1":
        return {
            "decision": "Immediate shutdown",
            "priority": "P1",
            "human_approval_required": True,
            "required_reviewer": (
                "Authorised maintenance engineer or supervisor"
            ),
            "restart_approval_required": True,
        }

    if final_priority == "P2" or failure_probability >= 0.75:
        return {
            "decision": "Urgent maintenance",
            "priority": "P2",
            "human_approval_required": True,
            "required_reviewer": (
                "Authorised maintenance engineer or supervisor"
            ),
            "restart_approval_required": True,
        }

    if (
        final_priority == "P3"
        or health_status in {"Poor", "Critical"}
        or anomaly_detected
        or failure_probability >= 0.50
    ):
        return {
            "decision": "Plan maintenance",
            "priority": "P3",
            "human_approval_required": False,
            "required_reviewer": None,
            "restart_approval_required": False,
        }

    return {
        "decision": "Continue with monitoring",
        "priority": "P4",
        "human_approval_required": False,
        "required_reviewer": None,
        "restart_approval_required": False,
    }



def build_required_spare_parts(
    failure_mode: str | None,
    maintenance_priority: str,
) -> list[str]:
    if (
        maintenance_priority.startswith("P1")
        or failure_mode in {
            "Advanced bearing failure",
            "Bearing degradation",
            "Severe bearing degradation indicators",
            "Bearing wear, imbalance, or misalignment",
        }
    ):
        return [
            "Drive-end bearing",
            "Approved bearing lubricant",
            "Bearing seals",
        ]

    return []


def estimate_downtime_hours(
    required_spare_parts: list[str],
    maintenance_priority: str,
) -> float | None:
    if (
        required_spare_parts
        and maintenance_priority.startswith("P1")
    ):
        return 3

    if (
        required_spare_parts
        and maintenance_priority.startswith("P2")
    ):
        return 6

    return None


class MaintenanceAdvisor:
    def recommend(self, request):
        failure_mode = determine_failure_mode(request)
        priority = determine_maintenance_priority(
            request=request,
            anomaly_detected=False,
            failure_probability=0.0,
        )
        recommendations = build_recommendations(
            request=request,
            failure_mode=failure_mode,
            maintenance_priority=priority,
        )

        return {
            "recommendation": recommendations[0],
            "priority": priority,
            "maintenance_priority": priority,
            "inspection_recommendation": recommendations[0],
            "replacement_recommendation": (
                "Replace the bearing if inspection confirms degradation."
                if failure_mode in {
                    "Advanced bearing failure",
                    "Severe bearing degradation indicators",
                }
                else "No replacement is recommended from the current readings."
            ),
            "recommendations": recommendations,
            "required_spare_parts": build_required_spare_parts(
                failure_mode=failure_mode,
                maintenance_priority=priority,
            ),
        }
