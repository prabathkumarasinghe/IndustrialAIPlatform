
namespace IndustrialAI.API.Models.Responses;

public class ComponentEvidenceResponse
{
    public string Component { get; set; } = string.Empty;

    public bool Available { get; set; }

    public bool ExecutedSuccessfully { get; set; }

    public bool Validated { get; set; }

    public string TrustLevel { get; set; } = "Untrusted";

    public bool IncludedInFusion { get; set; }

    public string Explanation { get; set; } = string.Empty;
}
