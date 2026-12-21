
namespace IndustrialAI.API.Models.Responses;

public class OverallRiskResponse
{
    // Overall risk classification.
    public string Level { get; set; } = "NotEvaluated";

    // Numerical operational risk score (0-100).
    public double? Score { get; set; }

    // Trust score for the evidence included in numerical fusion (0-100).
    public double? TrustScore { get; set; }

    // Component availability and coverage.
    public int AvailableComponents { get; set; }

    public int TotalComponents { get; set; } = 6;

    public double ComponentCoverage { get; set; }

    // Components contributing to the numerical risk calculation.
    public int ComponentsIncludedInFusion { get; set; }

    public double FusionInclusionRate { get; set; }

    // Assessment completeness.
    public string AssessmentStatus { get; set; } = "NotEvaluated";

    // Indicates whether the emergency shutdown override was applied.
    public bool SafetyOverrideApplied { get; set; }

    // Factors contributing to the risk assessment.
    public List<string> ContributingFactors { get; set; } = new();

    // Individual risk contributions.
    public List<RiskContributionResponse> ComponentContributions
    {
        get;
        set;
    } = new();

    // Trust classification for each component.
    public ComponentTrustResponse ComponentTrust { get; set; } = new();

    // Human-readable explanation of the assessment.
    public string Explanation { get; set; } = string.Empty;

    // Component-level evidence quality information.
    public List<ComponentEvidenceResponse> EvidenceQuality
    {
        get;
        set;
    } = new();

    // Execution metrics.
    public int SuccessfullyExecutedComponents { get; set; }

    public double ExecutionSuccessRate { get; set; }

    // Independent validation metrics.
    public int ValidatedComponents { get; set; }

    public double ValidationRate { get; set; }
}
