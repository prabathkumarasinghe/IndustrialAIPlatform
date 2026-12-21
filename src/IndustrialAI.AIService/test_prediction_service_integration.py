
import asyncio
import logging

from app.schemas.prediction_request import PredictionRequest
from app.services.prediction_service import PredictionService
from app.services.sensor_service import SensorService


logging.basicConfig(
    level=logging.INFO,
    format="%(levelname)s - %(message)s",
)

MACHINES = [
    "M-101",
    "M-102",
    "M-103",
]


async def test_machine(
    prediction_service,
    sensor_service,
    machine_id,
):

    print("\n" + "=" * 65)
    print(f"TESTING MACHINE: {machine_id}")
    print("=" * 65)

    # 1. Retrieve latest historical telemetry.
    history = await sensor_service.get_historical_telemetry(
        machine_id=machine_id,
        limit=40,
    )

    if not history:
        raise ValueError(
            f"No telemetry found for {machine_id}"
        )

    latest = history[-1]

    # 2. Build the existing PredictionRequest.
    request = PredictionRequest(
        machine_id=machine_id,
        temperature=float(
            latest["bearing_temperature"]
        ),
        vibration=float(latest["vibration"]),
        pressure=float(latest["pressure"]),
        rpm=float(latest["rpm"]),
        humidity=(
            float(latest["humidity"])
            if latest.get("humidity") is not None
            else None
        ),
        flow_rate=(
            float(latest["flow"])
            if latest.get("flow") is not None
            else None
        ),
        motor_temperature=(
            float(latest["motor_temperature"])
            if latest.get("motor_temperature") is not None
            else None
        ),
    )

    # 3. Execute PredictionService.
    response = await prediction_service.predict(request)

    # 4. Display results.
    print("\nFAILURE PREDICTION")

    print(
        "Failure probability:",
        response.failure_probability,
    )

    print(
        "Prediction confidence:",
        response.prediction_confidence,
    )

    print(
        "Equipment failure:",
        response.equipment_failure,
    )

    print("\nANOMALY DETECTION")

    print(
        "Anomaly detected:",
        response.anomaly.detected,
    )

    print(
        "Anomaly score:",
        response.anomaly.score,
    )

    print(
        "Anomaly severity:",
        response.anomaly.severity,
    )

    print("\nMAINTENANCE ANALYSIS")

    print(
        "Failure mode:",
        response.failure_mode,
    )

    print(
        "Remaining useful life:",
        response.remaining_useful_life,
    )

    print(
        "Maintenance priority:",
        response.maintenance_priority,
    )

    print(
        "Recommendations:",
        response.recommendations,
    )

    print(
        "Required spare parts:",
        response.required_spare_parts,
    )

    print(
        "Estimated downtime:",
        response.estimated_downtime_hours,
    )

    print(
        "Maintenance decision:",
        response.maintenance_decision,
    )

    print(f"\n{machine_id} TEST COMPLETED")

    return response


async def main():

    print("=" * 65)
    print("INDUSTRIAL AI - THREE MACHINE INTEGRATION TEST")
    print("=" * 65)

    # Initialize services once.
    sensor_service = SensorService()

    prediction_service = PredictionService(
        sensor_service=sensor_service
    )

    successful = 0
    failed = 0

    for machine_id in MACHINES:

        try:

            await test_machine(
                prediction_service,
                sensor_service,
                machine_id,
            )

            successful += 1

        except Exception as exc:

            failed += 1

            print(
                f"\nERROR testing {machine_id}: {exc}"
            )

            logging.exception(
                "Machine integration test failed"
            )

    print("\n" + "=" * 65)
    print("THREE MACHINE INTEGRATION TEST SUMMARY")
    print("=" * 65)

    print("Total machines:", len(MACHINES))
    print("Successful:", successful)
    print("Failed:", failed)

    if failed == 0:
        print("\nALL THREE MACHINE TESTS PASSED")
    else:
        print("\nSOME MACHINE TESTS FAILED")


if __name__ == "__main__":
    asyncio.run(main())
