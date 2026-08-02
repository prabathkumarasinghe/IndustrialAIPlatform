using System.Net;
using System.Net.Http.Json;
using IndustrialAI.Application.Interfaces;
using IndustrialAI.Contracts.AI;

namespace IndustrialAI.Infrastructure.AI;

public sealed class AgentService : IAgentService
{
    private readonly HttpClient _httpClient;

    public AgentService(HttpClient httpClient)
    {
        _httpClient = httpClient;
    }

    public async Task<AgentChatResponse> ChatAsync(
        AgentChatRequest request,
        CancellationToken cancellationToken = default)
    {
        using var response = await _httpClient.PostAsJsonAsync(
            "/api/agent/chat",
            request,
            cancellationToken);

        if (response.StatusCode == HttpStatusCode.BadRequest)
        {
            var error = await response.Content.ReadAsStringAsync(cancellationToken);

            throw new InvalidOperationException(
                $"Invalid AI request: {error}");
        }

        if (response.StatusCode == HttpStatusCode.InternalServerError)
        {
            var error = await response.Content.ReadAsStringAsync(cancellationToken);

            throw new InvalidOperationException(
                $"AI Agent failed: {error}");
        }

        response.EnsureSuccessStatusCode();

        var result =
            await response.Content.ReadFromJsonAsync<AgentChatResponse>(
                cancellationToken: cancellationToken);

        return result
               ?? throw new InvalidOperationException(
                   "The AI agent returned an empty response.");
    }
}