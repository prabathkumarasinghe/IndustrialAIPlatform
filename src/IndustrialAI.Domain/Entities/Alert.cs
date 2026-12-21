
using IndustrialAI.Domain.Common;
using IndustrialAI.Domain.Enums;

namespace IndustrialAI.Domain.Entities;

public class Alert : BaseEntity
{
    // Required by EF Core
    private Alert()
    {
        Message = string.Empty;
    }

    // Nullable to preserve existing alerts that have no machine association.
    public Guid? MachineId { get; private set; }

    public string Message { get; private set; }

    public AlertSeverity Severity { get; private set; }

    public bool IsResolved { get; private set; }

    // Existing constructor retained for compatibility.
    public Alert(string message, AlertSeverity severity)
    {
        Message = message;
        Severity = severity;
        IsResolved = false;
    }

    // New constructor for machine-specific alerts.
    public Alert(
        Guid machineId,
        string message,
        AlertSeverity severity)
    {
        if (machineId == Guid.Empty)
            throw new ArgumentException(
                "Machine ID cannot be empty.", nameof(machineId));

        if (string.IsNullOrWhiteSpace(message))
            throw new ArgumentException(
                "Alert message cannot be empty.", nameof(message));

        MachineId = machineId;
        Message = message;
        Severity = severity;
        IsResolved = false;
    }

    public void Resolve()
    {
        if (IsResolved)
            return;

        IsResolved = true;
        UpdateTimestamp();
    }

    public void AssignToMachine(Guid machineId)
    {
        if (machineId == Guid.Empty)
            throw new ArgumentException(
                "Machine ID cannot be empty.", nameof(machineId));

        MachineId = machineId;
        UpdateTimestamp();
    }
}
