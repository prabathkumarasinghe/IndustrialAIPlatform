
using System.Text.Json;
using System.Text.Json.Serialization;

namespace IndustrialAI.API.Models.Responses;

public class PredictiveMaintenanceResponse
{
    [JsonPropertyName("machine_id")]
    public string MachineId { get; set; } = string.Empty;

    [JsonPropertyName("anomaly")]
    public AnomalyPredictionResponse Anomaly { get; set; } = new();

    [JsonPropertyName("equipment_failure")]
    public bool EquipmentFailure { get; set; }

    [JsonPropertyName("failure_probability")]
    public double FailureProbability { get; set; }

    [JsonPropertyName("prediction_confidence")]
    public double PredictionConfidence { get; set; }

    [JsonPropertyName("failure_mode")]
    public string? FailureMode { get; set; }

    [JsonPropertyName("remaining_useful_life")]
    public RemainingUsefulLifeResponse RemainingUsefulLife { get; set; } = new();

    [JsonPropertyName("maintenance_priority")]
    public string MaintenancePriority { get; set; } = string.Empty;

    [JsonPropertyName("recommendations")]
    public List<string> Recommendations { get; set; } = new();

    [JsonPropertyName("required_spare_parts")]
    public List<string> RequiredSpareParts { get; set; } = new();

    [JsonPropertyName("estimated_downtime_hours")]
    public double? EstimatedDowntimeHours { get; set; }

    [JsonPropertyName("maintenance_decision")]
    public Dictionary<string, JsonElement> MaintenanceDecision { get; set; } = new();
}
