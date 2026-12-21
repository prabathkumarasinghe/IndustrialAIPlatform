
using System.Text.Json.Serialization;

namespace IndustrialAI.API.Models.Responses;

public class UnifiedMachineAssessmentResponse
{
    [JsonPropertyName("machineId")]
    public Guid MachineId { get; set; }

    [JsonPropertyName("machineName")]
    public string MachineName { get; set; } = string.Empty;

    [JsonPropertyName("assessedAt")]
    public DateTime AssessedAt { get; set; }

    [JsonPropertyName("sensorReadings")]
    public Dictionary<string, double> SensorReadings { get; set; } = new();

    [JsonPropertyName("overallRisk")]
    public OverallRiskResponse OverallRisk { get; set; } = new();

    [JsonPropertyName("equipmentHealth")]
    public EquipmentHealthResponse? EquipmentHealth { get; set; }

    [JsonPropertyName("failurePrediction")]
    public AIComponentResultResponse FailurePrediction { get; set; } = new();

    [JsonPropertyName("anomalyDetection")]
    public AIComponentResultResponse AnomalyDetection { get; set; } = new();

    [JsonPropertyName("remainingUsefulLife")]
    public AIComponentResultResponse RemainingUsefulLife { get; set; } = new();

    [JsonPropertyName("maintenanceStatus")]
    public MaintenanceStatusResponse MaintenanceStatus { get; set; } = new();

    [JsonPropertyName("alertStatus")]
    public AlertStatusResponse AlertStatus { get; set; } = new();

    [JsonPropertyName("recommendations")]
    public List<string> Recommendations { get; set; } = new();
}
