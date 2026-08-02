using IndustrialAI.Contracts.AI;

namespace IndustrialAI.Application.Interfaces;

public interface IAgentService
{
    Task<AgentChatResponse> ChatAsync(
        AgentChatRequest request,
        CancellationToken cancellationToken = default);
}