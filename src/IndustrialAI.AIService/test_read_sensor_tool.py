
import asyncio
import json

from app.agents.models import AgentContext
from app.services.sensor_service import SensorService
from app.tools.read_sensor_tool import ReadSensorTool


async def main():

    # 1. Create sensor service
    sensor_service = SensorService()

    # 2. Create existing ReadSensorTool
    tool = ReadSensorTool(
        sensor_service=sensor_service,
        history_limit=5,
    )

    # 3. Create agent context
    context = AgentContext(
        conversation_id="test-conversation-001",
        user_message="Read the latest sensor readings for M-101",
        machine_id="M-101",
    )

    # 4. Execute the tool
    result = await tool.execute(
        arguments={
            "machine_id": "M-101"
        },
        context=context,
    )

    # 5. Display the result
    print("\nREAD SENSOR TOOL RESULT:")
    print(json.dumps(result, indent=4, default=str))

    # 6. Validate the result
    assert result["machine_id"] == "M-101" or (
        result.get("machine_id") is None
        and result["readings"].get("machine_id") == "M-101"
    )

    assert "readings" in result
    assert "history" in result

    print("\nLATEST READINGS:")
    print(result["readings"])

    print("\nHISTORICAL RECORD COUNT:")
    print(len(result["history"]))

    assert len(result["history"]) <= 5

    print("\nSUCCESS: ReadSensorTool is working!")


if __name__ == "__main__":
    asyncio.run(main())
