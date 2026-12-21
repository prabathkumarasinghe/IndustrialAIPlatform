
namespace IndustrialAI.Application.Models;

public class UnifiedMachineAssessmentResult
{
    public Guid MachineId { get; set; }

    public string MachineName { get; set; } = string.Empty;

    public DateTime AssessedAt { get; set; } = DateTime.UtcNow;

    public Dictionary<string, double> SensorReadings { get; set; } = new();

    public object? EquipmentHealth { get; set; }

    public object? FailurePrediction { get; set; }

    public object? AnomalyDetection { get; set; }

    public object? RemainingUsefulLife { get; set; }

    public object? OverallRisk { get; set; }

    public List<string> Recommendations { get; set; } = new();
}
