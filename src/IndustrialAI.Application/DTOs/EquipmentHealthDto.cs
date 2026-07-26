namespace IndustrialAI.Application.DTOs;

public class EquipmentHealthDto
{
    public Guid MachineId { get; set; }

    public double HealthScore { get; set; }

    public string Status { get; set; } = string.Empty;

    public DateTime LastUpdated { get; set; }
}