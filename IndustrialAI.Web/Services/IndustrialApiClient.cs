using System.Net.Http.Json;
using System.Text.Json;
using IndustrialAI.Contracts.AI;

namespace IndustrialAI.Web.Services;

public sealed class IndustrialApiClient : IIndustrialApiClient
{
    private readonly HttpClient _httpClient;
    private readonly ILogger<IndustrialApiClient> _logger;

    private static readonly JsonSerializerOptions JsonOptions = new()
    {
        PropertyNameCaseInsensitive = true
    };

    public IndustrialApiClient(
        HttpClient httpClient,
        ILogger<IndustrialApiClient> logger)
    {
        _httpClient = httpClient;
        _logger = logger;
    }

    public async Task<AgentChatResponse> SendAgentMessageAsync(
        AgentChatRequest request,
        CancellationToken cancellationToken = default)
    {
        using var response = await _httpClient.PostAsJsonAsync(
            "/api/agent/chat",
            request,
            JsonOptions,
            cancellationToken);

        var rawResponse = await response.Content.ReadAsStringAsync(
            cancellationToken);

        _logger.LogInformation(
            "IndustrialAI API response status: {StatusCode}",
            response.StatusCode);

        if (!response.IsSuccessStatusCode)
        {
            _logger.LogError(
                "IndustrialAI API request failed. Response: {Response}",
                rawResponse);

            throw new InvalidOperationException(
                $"IndustrialAI API returned {(int)response.StatusCode}: " +
                rawResponse);
        }

        var result = JsonSerializer.Deserialize<AgentChatResponse>(
            rawResponse,
            JsonOptions);

        return result
            ?? throw new InvalidOperationException(
                "IndustrialAI API returned an empty response.");
    }

    public async Task<bool> CheckApiHealthAsync(
        CancellationToken cancellationToken = default)
    {
        try
        {
            using var response = await _httpClient.GetAsync(
                "/health",
                cancellationToken);

            return response.IsSuccessStatusCode;
        }
        catch (HttpRequestException exception)
        {
            _logger.LogWarning(
                exception,
                "IndustrialAI API health check failed.");

            return false;
        }
    }
}