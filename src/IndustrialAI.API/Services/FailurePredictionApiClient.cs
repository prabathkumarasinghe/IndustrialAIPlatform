
using System.Net.Http.Json;
using IndustrialAI.API.Models.Requests;
using IndustrialAI.API.Models.Responses;
using IndustrialAI.API.Services.Interfaces;

namespace IndustrialAI.API.Services;

public class FailurePredictionApiClient : IFailurePredictionApiClient
{
    private readonly HttpClient _httpClient;
    private readonly ILogger<FailurePredictionApiClient> _logger;

    public FailurePredictionApiClient(
        HttpClient httpClient,
        ILogger<FailurePredictionApiClient> logger)
    {
        _httpClient = httpClient;
        _logger = logger;
    }

    public async Task<PredictiveMaintenanceResponse> PredictAsync(
        PredictiveMaintenanceRequest request,
        CancellationToken cancellationToken = default)
    {
        ArgumentNullException.ThrowIfNull(request);

        if (string.IsNullOrWhiteSpace(request.MachineId))
        {
            throw new ArgumentException(
                "Machine ID is required.",
                nameof(request));
        }

        _logger.LogInformation(
            "Requesting failure prediction for machine {MachineId}",
            request.MachineId);

        using var response = await _httpClient.PostAsJsonAsync(
            "api/prediction/predictive-maintenance",
            request,
            cancellationToken);

        if (!response.IsSuccessStatusCode)
        {
            var errorContent = await response.Content.ReadAsStringAsync(
                cancellationToken);

            _logger.LogError(
                "Failure prediction API returned {StatusCode} for {MachineId}. Error: {Error}",
                (int)response.StatusCode,
                request.MachineId,
                errorContent);

            throw new HttpRequestException(
                $"Failure prediction API returned HTTP " +
                $"{(int)response.StatusCode}: {errorContent}",
                null,
                response.StatusCode);
        }

        var result =
            await response.Content.ReadFromJsonAsync<PredictiveMaintenanceResponse>(
                cancellationToken: cancellationToken);

        if (result is null)
        {
            throw new HttpRequestException(
                "Failure prediction API returned an empty response.");
        }

        _logger.LogInformation(
            "Failure prediction completed for {MachineId}. " +
            "Probability: {Probability}, Failure: {EquipmentFailure}",
            result.MachineId,
            result.FailureProbability,
            result.EquipmentFailure);

        return result;
    }
}
