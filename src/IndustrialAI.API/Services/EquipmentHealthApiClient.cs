
using System.Net.Http.Json;
using System.Text.Json;
using IndustrialAI.API.Models.Requests;
using IndustrialAI.API.Models.Responses;
using IndustrialAI.API.Services.Interfaces;

namespace IndustrialAI.API.Services;

public class EquipmentHealthApiClient : IEquipmentHealthApiClient
{
    private readonly HttpClient _httpClient;
    private readonly ILogger<EquipmentHealthApiClient> _logger;

    public EquipmentHealthApiClient(
        HttpClient httpClient,
        ILogger<EquipmentHealthApiClient> logger)
    {
        _httpClient = httpClient;
        _logger = logger;
    }

    public async Task<EquipmentHealthResponse> AssessAsync(
        EquipmentHealthRequest request,
        CancellationToken cancellationToken = default)
    {
        ArgumentNullException.ThrowIfNull(request);

        if (string.IsNullOrWhiteSpace(request.MachineId))
        {
            throw new ArgumentException(
                "Machine ID cannot be empty.",
                nameof(request));
        }

        if (request.Readings == null || request.Readings.Count == 0)
        {
            throw new ArgumentException(
                "Sensor readings cannot be empty.",
                nameof(request));
        }

        try
        {
            _logger.LogInformation(
                "Calling Python equipment-health endpoint. Machine: {MachineId}, URL: {Url}",
                request.MachineId,
                _httpClient.BaseAddress);

            using var response = await _httpClient.PostAsJsonAsync(
                "equipment-health",
                request,
                cancellationToken);

            var responseBody = await response.Content.ReadAsStringAsync(
                cancellationToken);

            if (!response.IsSuccessStatusCode)
            {
                _logger.LogError(
                    "Python AI service returned HTTP {StatusCode}. Machine: {MachineId}. Response: {ResponseBody}",
                    (int)response.StatusCode,
                    request.MachineId,
                    responseBody);

                throw new HttpRequestException(
                    $"Python AI service returned HTTP {(int)response.StatusCode}: {responseBody}",
                    null,
                    response.StatusCode);
            }

            var result = JsonSerializer.Deserialize<EquipmentHealthResponse>(
                responseBody,
                new JsonSerializerOptions(
                    JsonSerializerDefaults.Web));

            if (result == null)
            {
                throw new InvalidOperationException(
                    "Python AI service returned an empty response.");
            }

            _logger.LogInformation(
                "Equipment health assessment completed. Machine: {MachineId}, Score: {HealthScore}",
                result.MachineId,
                result.HealthScore);

            return result;
        }
        catch (HttpRequestException exception)
        {
            _logger.LogError(
                exception,
                "HTTP communication failed for machine {MachineId}",
                request.MachineId);

            throw;
        }
        catch (TaskCanceledException exception)
            when (!cancellationToken.IsCancellationRequested)
        {
            _logger.LogError(
                exception,
                "Python AI service timed out for machine {MachineId}",
                request.MachineId);

            throw;
        }
    }
}
