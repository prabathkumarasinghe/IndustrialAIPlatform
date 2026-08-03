namespace IndustrialAI.Application.DTOs;

public sealed class SensorDto
{
    public string MachineId { get; init; } = string.Empty;

    public DateTimeOffset Timestamp { get; init; }

    public double Temperature { get; init; }

    public double? MotorTemperature { get; init; }

    public double Vibration { get; init; }

    public double Pressure { get; init; }

    public double? FlowRate { get; init; }

    public double Rpm { get; init; }

    public double? Humidity { get; init; }

    public double? MotorCurrent { get; init; }

    public double? EnergyConsumption { get; init; }
}