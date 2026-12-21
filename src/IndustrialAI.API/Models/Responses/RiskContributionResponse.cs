namespace IndustrialAI.API.Models.Responses;

public class RiskContributionResponse
{
    public string Component { get; set; } = string.Empty;

    public double? RiskScore { get; set; }

    public double? Weight { get; set; }

    public double? TrustFactor { get; set; }

    public bool IncludedInFusion { get; set; }

    public string Reason { get; set; } = string.Empty;
}