using IndustrialAI.Application.Interfaces;
using IndustrialAI.Contracts.AI;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;

namespace IndustrialAI.API.Controllers;

[ApiController]
[Route("api/agent")]
//[Authorize]
public sealed class AgentController : ControllerBase
{
    private readonly IAgentService _agentService;

    public AgentController(
        IAgentService agentService)
    {
        _agentService = agentService;
    }

    [HttpPost("chat")]
    [ProducesResponseType(typeof(AgentChatResponse), StatusCodes.Status200OK)]
    [ProducesResponseType(StatusCodes.Status400BadRequest)]
    [ProducesResponseType(StatusCodes.Status401Unauthorized)]
    [ProducesResponseType(StatusCodes.Status500InternalServerError)]
    public async Task<ActionResult<AgentChatResponse>> Chat(
        [FromBody] AgentChatRequest request,
        CancellationToken cancellationToken)
    {
        if (string.IsNullOrWhiteSpace(request.Message))
        {
            return BadRequest("Message is required.");
        }

        var response = await _agentService.ChatAsync(
            request,
            cancellationToken);

        return Ok(response);
    }
}