
import pytest

from app.maintenance.health_score import (
    calculate_health_score,
    requires_emergency_shutdown,
)

from app.services.equipment_health_service import (
    EquipmentHealthService,
)


def test_m101_health():
    service = EquipmentHealthService()

    result = service.calculate(
        machine_id="M-101",
        readings={
            "temperature": 92.5,
            "vibration": 8.4,
            "motor_current": 85,
            "pressure": 125,
        },
        overdue_maintenance=True,
        open_critical_alert=True,
    )

    assert result["health_score"] == 20
    assert result["status"] == "Critical"
    assert result["shutdown_required"] is True


def test_m102_health():
    service = EquipmentHealthService()

    result = service.calculate(
        machine_id="M-102",
        readings={
            "temperature": 70,
            "vibration": 2,
            "motor_current": 40,
            "pressure": 6,
        },
        overdue_maintenance=True,
        open_critical_alert=False,
    )

    assert result["health_score"] == 90
    assert result["status"] == "Healthy"
    assert result["shutdown_required"] is False


def test_m103_health():
    service = EquipmentHealthService()

    result = service.calculate(
        machine_id="M-103",
        readings={
            "temperature": 80,
            "vibration": 8,
            "motor_current": 65,
            "pressure": 6,
        },
        overdue_maintenance=False,
        open_critical_alert=False,
    )

    assert result["health_score"] == 65
    assert result["status"] == "Degraded"
    assert result["shutdown_required"] is False


def test_emergency_temperature_threshold():
    assert requires_emergency_shutdown({
        "temperature": 91,
        "vibration": 2,
    }) is True


def test_emergency_vibration_threshold():
    assert requires_emergency_shutdown({
        "temperature": 70,
        "vibration": 10.5,
    }) is True


def test_no_emergency_shutdown():
    assert requires_emergency_shutdown({
        "temperature": 85,
        "vibration": 7,
    }) is False


def test_missing_required_reading():
    with pytest.raises(ValueError):
        calculate_health_score({
            "temperature": 80,
        })


def test_invalid_sensor_reading():
    with pytest.raises(ValueError):
        calculate_health_score({
            "temperature": float("nan"),
            "vibration": 5,
        })
