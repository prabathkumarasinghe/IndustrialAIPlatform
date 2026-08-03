namespace IndustrialAI.Web.Models;

public sealed class MachineViewModel
{
    public string MachineId { get; init; } = string.Empty;

    public string Name { get; init; } = string.Empty;

    public string EquipmentType { get; init; } = string.Empty;

    public string Status { get; init; } = string.Empty;

    public string Location { get; init; } = string.Empty;

    public double HealthScore { get; init; }

    public double Temperature { get; init; }

    public double Vibration { get; init; }

    public double Pressure { get; init; }

    public double? FlowRate { get; init; }

    public double Rpm { get; init; }

    public double? Humidity { get; init; }

    public double? MotorCurrent { get; init; }

    public double? EnergyConsumption { get; init; }
}