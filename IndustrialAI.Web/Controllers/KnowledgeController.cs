using Microsoft.AspNetCore.Mvc;

namespace IndustrialAI.Web.Controllers;

public sealed class KnowledgeController : Controller
{
    public IActionResult Index()
    {
        return View();
    }
}