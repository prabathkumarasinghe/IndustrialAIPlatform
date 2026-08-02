using IndustrialAI.Web.Models;
using Microsoft.AspNetCore.Mvc;

namespace IndustrialAI.Web.Controllers;

public sealed class MachinesController : Controller
{
    public IActionResult Index()
    {
        var machines = new List<MachineViewModel>
        {
            new()
            {
                MachineId = "M-101",
                Name = "Cooling Water Pump",
                EquipmentType = "Centrifugal Process Pump",
                Status = "Critical",
                Location = "Plant Area A - Pump Bay 1",
                HealthScore = 40
            }
        };

        return View(machines);
    }
}