using System.Net.Http.Json;

using IndustrialAI.Application.DTOs;
using IndustrialAI.Application.Interfaces;

using Microsoft.Extensions.Logging;

namespace IndustrialAI.Infrastructure.AI;

public class AIService : IAIService
{
    private readonly HttpClient _httpClient;
    private readonly ILogger<AIService> _logger;

    public AIService(
        HttpClient httpClient,
        ILogger<AIService> logger)
    {
        _httpClient = httpClient;
        _logger = logger;
    }

    #region Prediction

    public async Task<PredictionDto> PredictAsync(
        PredictionRequestDto request)
    {
        return await PostAsync<
            PredictionRequestDto,
            PredictionDto>(
            "/prediction/predict",
            request);
    }

    #endregion

    #region Forecast

    public async Task<ForecastDto> ForecastAsync(
        ForecastRequestDto request)
    {
        return await PostAsync<
            ForecastRequestDto,
            ForecastDto>(
            "/forecast",
            request);
    }

    #endregion

    #region Anomaly

    public async Task<AnomalyDto> DetectAnomalyAsync(
        AnomalyRequestDto request)
    {
        return await PostAsync<
            AnomalyRequestDto,
            AnomalyDto>(
            "/anomaly",
            request);
    }

    #endregion

    #region Chat

    public async Task<ChatDto> ChatAsync(
        ChatRequestDto request)
    {
        return await PostAsync<
            ChatRequestDto,
            ChatDto>(
            "/chat",
            request);
    }

    #endregion

    #region Embeddings

    public async Task<EmbeddingDto> GenerateEmbeddingAsync(
        EmbeddingRequestDto request)
    {
        return await PostAsync<
            EmbeddingRequestDto,
            EmbeddingDto>(
            "/embeddings",
            request);
    }

    #endregion

    #region Maintenance

    public async Task<EquipmentHealthDto> GetHealthScoreAsync(
        MaintenanceRequestDto request)
    {
        return await PostAsync<
            MaintenanceRequestDto,
            EquipmentHealthDto>(
            "/health-score",
            request);
    }

    public async Task<RemainingLifeDto> GetRemainingLifeAsync(
        MaintenanceRequestDto request)
    {
        return await PostAsync<
            MaintenanceRequestDto,
            RemainingLifeDto>(
            "/remaining-life",
            request);
    }

    public async Task<MaintenanceAdviceDto> GetMaintenanceAdviceAsync(
        MaintenanceRequestDto request)
    {
        return await PostAsync<
            MaintenanceRequestDto,
            MaintenanceAdviceDto>(
            "/maintenance-advice",
            request);
    }

    #endregion

    #region Generic POST

    private async Task<TResponse> PostAsync<TRequest, TResponse>(
        string endpoint,
        TRequest request)
    {
        try
        {
            _logger.LogInformation(
                "Calling AI Service endpoint {Endpoint}",
                endpoint);

            var response = await _httpClient.PostAsJsonAsync(
                endpoint,
                request);

            response.EnsureSuccessStatusCode();

            var result =
                await response.Content.ReadFromJsonAsync<TResponse>();

            if (result is null)
            {
                throw new InvalidOperationException(
                    $"Empty response received from {endpoint}");
            }

            _logger.LogInformation(
                "AI Service call completed successfully.");

            return result;
        }
        catch (HttpRequestException ex)
        {
            _logger.LogError(
                ex,
                "HTTP error calling AI Service.");

            throw;
        }
        catch (TaskCanceledException ex)
        {
            _logger.LogError(
                ex,
                "AI Service request timed out.");

            throw;
        }
        catch (Exception ex)
        {
            _logger.LogError(
                ex,
                "Unexpected AI Service error.");

            throw;
        }
    }

    #endregion
}