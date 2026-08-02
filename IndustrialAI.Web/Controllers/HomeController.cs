using IndustrialAI.Web.Models;
using IndustrialAI.Web.Services;
using Microsoft.AspNetCore.Mvc;

namespace IndustrialAI.Web.Controllers;

public sealed class HomeController : Controller
{
    private readonly IIndustrialApiClient _apiClient;

    public HomeController(
        IIndustrialApiClient apiClient)
    {
        _apiClient = apiClient;
    }

    public async Task<IActionResult> Index(
        CancellationToken cancellationToken)
    {
        var apiAvailable =
            await _apiClient.CheckApiHealthAsync(
                cancellationToken);

        var model = new DashboardViewModel
        {
            TotalMachines = 1,
            HealthyMachines = 0,
            CriticalMachines = 1,
            OpenAlerts = 1,
            PendingMaintenance = 1,
            ApiStatus = apiAvailable
                ? "Online"
                : "Offline"
        };

        return View(model);
    }
}