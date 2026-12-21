
using IndustrialAI.Domain.Common;
using IndustrialAI.Domain.Enums;

namespace IndustrialAI.Domain.Entities;

public class MaintenanceRecord : BaseEntity
{
    // Required by EF Core
    private MaintenanceRecord()
    {
        Description = string.Empty;
    }

    public Guid MachineId { get; private set; }

    public DateTime MaintenanceDate { get; private set; }

    public string Description { get; private set; }

    public DateOnly? DueDate { get; private set; }

    public DateTime? CompletedAt { get; private set; }

    public MaintenanceStatus Status { get; private set; }
        = MaintenanceStatus.Pending;

    // Existing constructor retained for compatibility
    public MaintenanceRecord(
        DateTime maintenanceDate,
        string description)
    {
        MaintenanceDate = maintenanceDate;
        Description = description;
        Status = MaintenanceStatus.Pending;
    }

    // New constructor for scheduled maintenance
    public MaintenanceRecord(
        Guid machineId,
        DateTime maintenanceDate,
        DateOnly? dueDate,
        string description)
    {
        if (machineId == Guid.Empty)
            throw new ArgumentException(
                "Machine ID cannot be empty.", nameof(machineId));

        if (string.IsNullOrWhiteSpace(description))
            throw new ArgumentException(
                "Description cannot be empty.", nameof(description));

        MachineId = machineId;
        MaintenanceDate = maintenanceDate;
        DueDate = dueDate;
        Description = description;
        Status = MaintenanceStatus.Pending;
    }

    // Calculate overdue status
    public bool IsOverdue(DateOnly today)
    {
        return DueDate.HasValue
            && DueDate.Value < today
            && Status != MaintenanceStatus.Completed
            && Status != MaintenanceStatus.Cancelled;
    }

    public void StartMaintenance()
    {
        if (Status == MaintenanceStatus.Completed ||
            Status == MaintenanceStatus.Cancelled)
        {
            throw new InvalidOperationException(
                "This maintenance record cannot be started.");
        }

        Status = MaintenanceStatus.InProgress;
        UpdateTimestamp();
    }

    public void CompleteMaintenance(DateTime completedAt)
    {
        if (Status == MaintenanceStatus.Cancelled)
        {
            throw new InvalidOperationException(
                "A cancelled maintenance record cannot be completed.");
        }

        Status = MaintenanceStatus.Completed;
        CompletedAt = completedAt;
        UpdateTimestamp();
    }

    public void CancelMaintenance()
    {
        if (Status == MaintenanceStatus.Completed)
        {
            throw new InvalidOperationException(
                "Completed maintenance cannot be cancelled.");
        }

        Status = MaintenanceStatus.Cancelled;
        UpdateTimestamp();
    }

    public void UpdateDueDate(DateOnly dueDate)
    {
        if (Status == MaintenanceStatus.Completed ||
            Status == MaintenanceStatus.Cancelled)
        {
            throw new InvalidOperationException(
                "The due date cannot be changed for a closed record.");
        }

        DueDate = dueDate;
        UpdateTimestamp();
    }
}
