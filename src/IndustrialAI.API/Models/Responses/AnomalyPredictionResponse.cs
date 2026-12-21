
using System.Text.Json.Serialization;

namespace IndustrialAI.API.Models.Responses;

public class AnomalyPredictionResponse
{
    [JsonPropertyName("detected")]
    public bool Detected { get; set; }

    [JsonPropertyName("score")]
    public double? Score { get; set; }

    [JsonPropertyName("severity")]
    public string Severity { get; set; } = string.Empty;
}
