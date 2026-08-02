namespace IndustrialAI.Web.Models;

public sealed class DashboardViewModel
{
    public int TotalMachines { get; init; }

    public int HealthyMachines { get; init; }

    public int CriticalMachines { get; init; }

    public int OpenAlerts { get; init; }

    public int PendingMaintenance { get; init; }

    public string ApiStatus { get; init; } = "Unknown";
}