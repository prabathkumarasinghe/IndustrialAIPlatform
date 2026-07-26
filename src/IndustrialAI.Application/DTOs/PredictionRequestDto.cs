namespace IndustrialAI.Application.DTOs;

public class PredictionRequestDto
{
    public double Temperature { get; set; }

    public double Vibration { get; set; }

    public double Pressure { get; set; }

    public double RuntimeHours { get; set; }
}