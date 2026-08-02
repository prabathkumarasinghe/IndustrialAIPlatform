using IndustrialAI.Contracts.AI;

namespace IndustrialAI.Web.Services;

public interface IIndustrialApiClient
{
    Task<AgentChatResponse> SendAgentMessageAsync(
        AgentChatRequest request,
        CancellationToken cancellationToken = default);

    Task<bool> CheckApiHealthAsync(
        CancellationToken cancellationToken = default);
}