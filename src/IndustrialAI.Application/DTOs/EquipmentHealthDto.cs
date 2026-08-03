
namespace IndustrialAI.Application.DTOs;

public sealed class EquipmentHealthDto
{
    public string MachineId { get; init; } = string.Empty;

    public int HealthScore { get; init; }

    public string Status { get; init; } = string.Empty;

    public IReadOnlyCollection<string> Issues { get; init; } =
        Array.Empty<string>();

    public string Recommendation { get; init; } = string.Empty;

    public bool IsCritical { get; init; }

    public bool RequiresShutdown { get; init; }

    public SensorDto? Readings { get; init; }

    public DateTime LastUpdated { get; set; }
}