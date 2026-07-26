namespace IndustrialAI.API.Models.Requests;

public class PredictionRequest
{
    public double Temperature { get; set; }

    public double Vibration { get; set; }

    public double Pressure { get; set; }

    public double RuntimeHours { get; set; }
}