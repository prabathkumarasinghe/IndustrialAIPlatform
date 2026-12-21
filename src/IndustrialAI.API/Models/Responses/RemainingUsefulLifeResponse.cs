
using System.Text.Json.Serialization;

namespace IndustrialAI.API.Models.Responses;

public class RemainingUsefulLifeResponse
{
    [JsonPropertyName("estimated_hours")]
    public double? EstimatedHours { get; set; }

    [JsonPropertyName("range_text")]
    public string RangeText { get; set; } = string.Empty;

    [JsonPropertyName("confidence")]
    public double? Confidence { get; set; }

    [JsonPropertyName("estimation_method")]
    public string EstimationMethod { get; set; } = string.Empty;

    [JsonPropertyName("validation_status")]
    public string ValidationStatus { get; set; } = string.Empty;

    [JsonPropertyName("estimation_rule")]
    public string EstimationRule { get; set; } = string.Empty;
}
