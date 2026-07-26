using System.Net.Http.Json;

using IndustrialAI.API.Models.Requests;
using IndustrialAI.API.Models.Responses;
using IndustrialAI.API.Services.Interfaces;

namespace IndustrialAI.API.Services;

public class AIService : IAIService
{
    private readonly HttpClient _httpClient;

    public AIService(HttpClient httpClient)
    {
        _httpClient = httpClient;
    }

    public async Task<PredictionResponse?> PredictAsync(
        PredictionRequest request)
    {
        var response = await _httpClient.PostAsJsonAsync(
            "/prediction/predict",
            request);

        response.EnsureSuccessStatusCode();

        return await response.Content
            .ReadFromJsonAsync<PredictionResponse>();
    }

    public async Task<string> AskAsync(string question)
    {
        var response = await _httpClient.PostAsJsonAsync(
            "/chat",
            new
            {
                question
            });

        response.EnsureSuccessStatusCode();

        var result = await response.Content.ReadFromJsonAsync<ChatResponse>();

        return result?.Answer ?? "";
    }

    private class ChatResponse
    {
        public string Answer { get; set; } = string.Empty;
    }
}