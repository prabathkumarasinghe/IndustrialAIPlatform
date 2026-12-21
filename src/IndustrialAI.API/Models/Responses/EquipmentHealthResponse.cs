
using System.Text.Json.Serialization;

namespace IndustrialAI.API.Models.Responses;

public class EquipmentHealthResponse
{
    [JsonPropertyName("machine_id")]
    public string MachineId { get; set; } = string.Empty;

    [JsonPropertyName("health_score")]
    public double HealthScore { get; set; }

    [JsonPropertyName("status")]
    public string Status { get; set; } = string.Empty;

    [JsonPropertyName("issues")]
    public List<string> Issues { get; set; } = new();

    [JsonPropertyName("shutdown_required")]
    public bool ShutdownRequired { get; set; }

    [JsonPropertyName("recommendation")]
    public string Recommendation { get; set; } = string.Empty;

    [JsonPropertyName("maintenance_status")]
    public MaintenanceStatusResponse MaintenanceStatus { get; set; } = new();

    [JsonPropertyName("alert_status")]
    public AlertStatusResponse AlertStatus { get; set; } = new();
}

public class MaintenanceStatusResponse
{
    [JsonPropertyName("overdue")]
    public bool? Overdue { get; set; }

    [JsonPropertyName("verified")]
    public bool Verified { get; set; }
}

public class AlertStatusResponse
{
    [JsonPropertyName("open_critical")]
    public bool? OpenCritical { get; set; }

    [JsonPropertyName("verified")]
    public bool Verified { get; set; }
}
