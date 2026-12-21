
using System.ComponentModel.DataAnnotations;
using System.Text.Json.Serialization;

namespace IndustrialAI.API.Models.Requests;

public class PredictiveMaintenanceRequest
{
    [Required]
    [JsonPropertyName("machine_id")]
    public string MachineId { get; set; } = string.Empty;

    [JsonPropertyName("temperature")]
    public double Temperature { get; set; }

    [JsonPropertyName("vibration")]
    public double Vibration { get; set; }

    [JsonPropertyName("pressure")]
    public double Pressure { get; set; }

    [JsonPropertyName("rpm")]
    public double Rpm { get; set; }

    [JsonPropertyName("humidity")]
    public double? Humidity { get; set; }

    [JsonPropertyName("flow_rate")]
    public double? FlowRate { get; set; }

    [JsonPropertyName("motor_temperature")]
    public double? MotorTemperature { get; set; }
}
