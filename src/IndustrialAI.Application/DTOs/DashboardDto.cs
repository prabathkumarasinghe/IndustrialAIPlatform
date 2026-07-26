namespace IndustrialAI.Application.DTOs;

public class DashboardDto
{
    public int TotalMachines { get; set; }

    public int ActiveMachines { get; set; }

    public int OfflineMachines { get; set; }

    public int ActiveAlerts { get; set; }

    public int PendingMaintenance { get; set; }

    public double AverageHealthScore { get; set; }

    public double FailureProbability { get; set; }
}