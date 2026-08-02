using Microsoft.AspNetCore.Mvc;

namespace IndustrialAI.Web.Controllers;

public sealed class MaintenanceController : Controller
{
    public IActionResult Index()
    {
        return View();
    }
}