
using System.ComponentModel.DataAnnotations;
using System.Text.Json.Serialization;

namespace IndustrialAI.API.Models.Requests;

public class EquipmentHealthRequest
{
    [Required]
    [JsonPropertyName("machine_id")]
    public string MachineId { get; set; } = string.Empty;

    [Required]
    [JsonPropertyName("readings")]
    public Dictionary<string, double> Readings { get; set; } = new();

    [JsonPropertyName("overdue_maintenance")]
    public bool? OverdueMaintenance { get; set; }

    [JsonPropertyName("open_critical_alert")]
    public bool? OpenCriticalAlert { get; set; }
}
