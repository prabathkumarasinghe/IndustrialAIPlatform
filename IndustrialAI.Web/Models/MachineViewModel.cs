namespace IndustrialAI.Web.Models;

public sealed class MachineViewModel
{
    public string MachineId { get; init; } = string.Empty;

    public string Name { get; init; } = string.Empty;

    public string EquipmentType { get; init; } = string.Empty;

    public string Status { get; init; } = string.Empty;

    public string Location { get; init; } = string.Empty;

    public double HealthScore { get; init; }
}