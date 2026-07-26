namespace IndustrialAI.Application.DTOs;

public class PredictionDto
{
    public bool EquipmentFailure { get; set; }

    public double Probability { get; set; }

    public double Confidence { get; set; }

    public string Recommendation { get; set; } = string.Empty;
}