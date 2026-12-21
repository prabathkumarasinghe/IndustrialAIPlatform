
import pytest

from app.services.equipment_health_service import EquipmentHealthService


@pytest.fixture
def service():
    return EquipmentHealthService()


def get_readings(
    temperature,
    vibration,
    pressure=6.0,
    flow_rate=120.0,
    motor_temperature=85.0,
    motor_current=60.0,
):
    return {
        "temperature": temperature,
        "vibration": vibration,
        "pressure": pressure,
        "flow_rate": flow_rate,
        "motor_temperature": motor_temperature,
        "motor_current": motor_current,
    }


def test_m101_critical_condition(service):
    result = service.calculate(
        machine_id="M-101",
        readings=get_readings(92.5, 8.4),
        overdue_maintenance=False,
        open_critical_alert=False,
    )

    assert result["machine_id"] == "M-101"
    assert result["health_score"] == 50
    assert result["status"] == "Critical"
    assert result["shutdown_required"] is True
    assert "shutdown" in result["recommendation"].lower()


def test_m102_healthy_condition(service):
    result = service.calculate(
        machine_id="M-102",
        readings=get_readings(70.0, 2.0),
        overdue_maintenance=False,
        open_critical_alert=False,
    )

    assert result["health_score"] == 100
    assert result["status"] == "Healthy"
    assert result["shutdown_required"] is False


def test_m103_degraded_condition(service):
    result = service.calculate(
        machine_id="M-103",
        readings=get_readings(80.0, 8.0),
        overdue_maintenance=False,
        open_critical_alert=False,
    )

    assert result["health_score"] == 65
    assert result["status"] == "Degraded"
    assert result["shutdown_required"] is False


def test_unverified_maintenance_status(service):
    result = service.calculate(
        machine_id="M-102",
        readings=get_readings(70.0, 2.0),
    )

    assert result["maintenance_status"]["verified"] is False
    assert result["alert_status"]["verified"] is False


def test_invalid_machine_id(service):
    with pytest.raises(ValueError):
        service.calculate(
            machine_id="",
            readings=get_readings(70.0, 2.0),
        )


def test_missing_sensor_readings(service):
    with pytest.raises(ValueError):
        service.calculate(
            machine_id="M-101",
            readings=None,
            sensor_readings=None,
        )
