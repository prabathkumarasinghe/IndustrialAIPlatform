
import asyncio

from app.services.sensor_service import SensorService


async def main():

    service = SensorService()

    # 1. Check available machines
    machines = service.get_all_machines()

    print("\nAVAILABLE MACHINES:")
    print(machines)

    # 2. Get latest M-101 readings
    latest = await service.get_latest_readings("M-101")

    print("\nLATEST SENSOR READINGS:")
    print(latest)

    # 3. Get historical readings
    history = await service.get_historical_readings(
        "M-101",
        limit=5
    )

    print("\nLAST 5 HISTORICAL RECORDS:")
    for record in history:
        print(record)

    # 4. Check number of historical records returned
    print("\nHISTORY COUNT:", len(history))


if __name__ == "__main__":
    asyncio.run(main())
