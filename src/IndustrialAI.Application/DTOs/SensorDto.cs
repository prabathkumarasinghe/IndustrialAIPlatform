namespace IndustrialAI.Application.DTOs;

public class SensorDto
{
    public Guid Id { get; set; }

    public Guid MachineId { get; set; }

    public double Temperature { get; set; }

    public double Vibration { get; set; }

    public double Pressure { get; set; }

    public double RuntimeHours { get; set; }

    public DateTime Timestamp { get; set; }
}