namespace IndustrialAI.Application.DTOs;

public class AlertDto
{
    public Guid Id { get; set; }

    public Guid MachineId { get; set; }

    public string AlertType { get; set; } = string.Empty;

    public string Message { get; set; } = string.Empty;

    public string Severity { get; set; } = string.Empty;

    public DateTime CreatedAt { get; set; }

    public bool IsAcknowledged { get; set; }
}