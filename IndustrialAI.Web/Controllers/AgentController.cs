using IndustrialAI.Contracts.AI;
using IndustrialAI.Web.Models;
using IndustrialAI.Web.Services;
using Microsoft.AspNetCore.Mvc;

namespace IndustrialAI.Web.Controllers;

public sealed class AgentController : Controller
{
    private readonly IIndustrialApiClient _apiClient;
    private readonly ILogger<AgentController> _logger;

    public AgentController(
        IIndustrialApiClient apiClient,
        ILogger<AgentController> logger)
    {
        _apiClient = apiClient;
        _logger = logger;
    }

    [HttpGet]
    public IActionResult Index()
    {
        return View(new AgentChatViewModel());
    }

    [HttpPost]
    [ValidateAntiForgeryToken]
    public async Task<IActionResult> Index(
        AgentChatViewModel model,
        CancellationToken cancellationToken)
    {
        if (!ModelState.IsValid)
        {
            return View(model);
        }

        try
        {
            model.Response = await _apiClient.SendAgentMessageAsync(
                new AgentChatRequest(
                    Message: model.Message.Trim(),
                    ConversationId: model.ConversationId,
                    MachineId: string.IsNullOrWhiteSpace(model.MachineId)
                        ? null
                        : model.MachineId.Trim()),
                cancellationToken);

            model.ConversationId =
                model.Response.ConversationId;
        }
        catch (OperationCanceledException)
        {
            model.ErrorMessage =
                "The request was cancelled or timed out.";
        }
        catch (Exception exception)
        {
            _logger.LogError(
                exception,
                "Agent investigation failed.");

            model.ErrorMessage =
                "The agent investigation failed. " +
                "Confirm that the .NET API, FastAPI service, and RAG service are running.";
        }

        return View(model);
    }

    [HttpPost]
    [ValidateAntiForgeryToken]
    public IActionResult NewConversation()
    {
        return RedirectToAction(nameof(Index));
    }
}