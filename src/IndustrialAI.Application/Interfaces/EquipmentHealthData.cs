
namespace IndustrialAI.Application.Interfaces;

public class EquipmentHealthData
{
    public Guid MachineId { get; set; }

    public string MachineName { get; set; } = string.Empty;

    public Dictionary<string, double> Readings { get; set; } = new();

    // Null means that maintenance status cannot be verified.
    public bool? OverdueMaintenance { get; set; }

    // Null means that critical alert status cannot be verified.
    public bool? OpenCriticalAlert { get; set; }
}
