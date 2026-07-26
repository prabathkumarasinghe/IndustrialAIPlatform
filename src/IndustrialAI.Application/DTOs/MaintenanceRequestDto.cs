namespace IndustrialAI.Application.DTOs;

public class MaintenanceRequestDto
{
    public double Temperature { get; set; }

    public double Vibration { get; set; }

    public double Pressure { get; set; }

    public double RuntimeHours { get; set; }
}