namespace IndustrialAI.Application.DTOs;

public class ForecastRequestDto
{
    public List<double> Values { get; set; } = [];

    public int Periods { get; set; }
}