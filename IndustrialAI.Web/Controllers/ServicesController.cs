using IndustrialAI.Web.Services;
using Microsoft.AspNetCore.Mvc;

namespace IndustrialAI.Web.Controllers;

public sealed class ServicesController : Controller
{
    private readonly IIndustrialApiClient _apiClient;

    public ServicesController(
        IIndustrialApiClient apiClient)
    {
        _apiClient = apiClient;
    }

    public async Task<IActionResult> Index(
        CancellationToken cancellationToken)
    {
        ViewBag.ApiOnline =
            await _apiClient.CheckApiHealthAsync(
                cancellationToken);

        return View();
    }
}