namespace IndustrialAI.API.Models.Responses;

public class PredictionResponse
{
    public bool EquipmentFailure { get; set; }

    public double Probability { get; set; }

    public double Confidence { get; set; }
}