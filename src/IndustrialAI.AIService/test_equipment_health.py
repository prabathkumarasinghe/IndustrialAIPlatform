
import asyncio
from pprint import pprint

from app.services.sensor_service import SensorService

from app.services.equipment_health_service import (
    EquipmentHealthService,
)


async def main():

    sensor_service = SensorService()
    health_service = EquipmentHealthService()

    machine_ids = [
        "M-101",
        "M-102",
        "M-103",
    ]

    for machine_id in machine_ids:

        print("\n" + "=" * 60)
        print("MACHINE:", machine_id)
        print("=" * 60)

        try:

            # 1. Read latest sensor data.
            sensor_output = (
                await sensor_service.get_latest_readings(
                    machine_id
                )
            )

            readings = sensor_output["readings"]

            # 2. Calculate equipment health.
            result = health_service.calculate(
                machine_id=machine_id,
                readings=readings,
                overdue_maintenance=None,
                open_critical_alert=None,
            )

            # 3. Display results.
            print("\nLATEST READINGS:")
            pprint(readings)

            print("\nHEALTH RESULT:")
            pprint(result)

        except (ValueError, KeyError) as exc:

            print("TEST ERROR:", exc)


if __name__ == "__main__":
    asyncio.run(main())
