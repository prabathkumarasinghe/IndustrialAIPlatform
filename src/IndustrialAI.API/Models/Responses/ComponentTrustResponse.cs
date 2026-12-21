namespace IndustrialAI.API.Models.Responses;

public class ComponentTrustResponse
{
    public string EquipmentHealth { get; set; } = "Untrusted";

    public string FailurePrediction { get; set; } = "Untrusted";

    public string AnomalyDetection { get; set; } = "Untrusted";

    public string RemainingUsefulLife { get; set; } = "Untrusted";

    public string MaintenanceStatus { get; set; } = "Untrusted";

    public string AlertStatus { get; set; } = "Untrusted";
}