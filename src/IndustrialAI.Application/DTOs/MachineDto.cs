namespace IndustrialAI.Application.DTOs;

public class MachineDto
{
    public Guid Id { get; set; }

    public string MachineCode { get; set; } = string.Empty;

    public string Name { get; set; } = string.Empty;

    public string Model { get; set; } = string.Empty;

    public string Location { get; set; } = string.Empty;

    public bool IsActive { get; set; }
}