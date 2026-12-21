
using System.Text.Json;
using IndustrialAI.API.Models.Requests;
using IndustrialAI.API.Models.Responses;
using IndustrialAI.API.Services.Interfaces;
using IndustrialAI.Application.Interfaces;

namespace IndustrialAI.API.Services;

public class UnifiedMachineAssessmentService
    : IUnifiedMachineAssessmentService
{
    private readonly IEquipmentHealthRepository _repository;
    private readonly IEquipmentHealthApiClient _equipmentHealthClient;
    private readonly IFailurePredictionApiClient _failurePredictionClient;
    private readonly ILogger<UnifiedMachineAssessmentService> _logger;
    private readonly ITrustAwareRiskFusionService _riskFusionService;

    public UnifiedMachineAssessmentService(
        IEquipmentHealthRepository repository,
        IEquipmentHealthApiClient equipmentHealthClient,
        IFailurePredictionApiClient failurePredictionClient,
        ITrustAwareRiskFusionService riskFusionService,
        ILogger<UnifiedMachineAssessmentService> logger)
    {
        _repository = repository;
        _equipmentHealthClient = equipmentHealthClient;
        _failurePredictionClient = failurePredictionClient;
        _riskFusionService = riskFusionService;
        _logger = logger;
    }

    public async Task<UnifiedMachineAssessmentResponse> AssessAsync(
        UnifiedMachineAssessmentRequest request,
        CancellationToken cancellationToken = default)
    {
        ArgumentNullException.ThrowIfNull(request);

        if (string.IsNullOrWhiteSpace(request.MachineName))
        {
            throw new ArgumentException(
                "Machine name cannot be empty.",
                nameof(request));
        }

        // 1. Retrieve machine data from SQL Server.
        var equipmentData = await _repository.GetLatestReadingsAsync(
            request.MachineName,
            cancellationToken);

        if (equipmentData == null)
        {
            throw new KeyNotFoundException(
                $"Machine '{request.MachineName}' was not found.");
        }

        if (equipmentData.Readings.Count == 0)
        {
            throw new InvalidOperationException(
                $"No sensor readings found for '{request.MachineName}'.");
        }

        // 2. Validate required sensor readings.
        var requiredReadings = new[]
        {
            "temperature",
            "vibration",
            "pressure",
            "rpm"
        };

        var missingReadings = requiredReadings
            .Where(key => !equipmentData.Readings.ContainsKey(key))
            .ToList();

        if (missingReadings.Count > 0)
        {
            throw new InvalidOperationException(
                $"Required sensor readings are missing: " +
                $"{string.Join(", ", missingReadings)}.");
        }

        _logger.LogInformation(
            "Starting unified machine assessment for {MachineName}.",
            equipmentData.MachineName);

        // Track successful execution of the aggregate service calls.
        var equipmentHealthExecutedSuccessfully = false;
        var predictiveMaintenanceExecutedSuccessfully = false;

        // 3. Execute equipment health assessment.
        var healthRequest = new EquipmentHealthRequest
        {
            MachineId = equipmentData.MachineName,
            Readings = equipmentData.Readings,
            OverdueMaintenance = equipmentData.OverdueMaintenance,
            OpenCriticalAlert = equipmentData.OpenCriticalAlert
        };

        var healthAssessment =
            await _equipmentHealthClient.AssessAsync(
                healthRequest,
                cancellationToken);

        // Set true only after the call returns successfully.
        equipmentHealthExecutedSuccessfully =
            healthAssessment != null;

        // 4. Execute predictive maintenance assessment.
        // This endpoint returns failure prediction, anomaly and RUL results.
        var predictionRequest = new PredictiveMaintenanceRequest
        {
            MachineId = equipmentData.MachineName,
            Temperature = equipmentData.Readings["temperature"],
            Vibration = equipmentData.Readings["vibration"],
            Pressure = equipmentData.Readings["pressure"],
            Rpm = equipmentData.Readings["rpm"],

            Humidity = equipmentData.Readings.TryGetValue(
                "humidity", out var humidity)
                    ? humidity
                    : null,

            FlowRate = equipmentData.Readings.TryGetValue(
                "flow_rate", out var flowRate)
                    ? flowRate
                    : null,

            MotorTemperature = equipmentData.Readings.TryGetValue(
                "motor_temperature", out var motorTemperature)
                    ? motorTemperature
                    : null
        };

        var predictionResult =
            await _failurePredictionClient.PredictAsync(
                predictionRequest,
                cancellationToken);

        // This confirms successful execution of the aggregate endpoint.
        predictiveMaintenanceExecutedSuccessfully =
            predictionResult != null;

        // 5. Calculate trust-aware unified risk.
        var overallRisk = _riskFusionService.Fuse(
    healthAssessment,
    predictionResult,
    equipmentHealthExecutedSuccessfully,
    predictiveMaintenanceExecutedSuccessfully);

        // 6. Prepare combined maintenance recommendations.
        var recommendations = new List<string>();

        if (!string.IsNullOrWhiteSpace(
            healthAssessment.Recommendation))
        {
            recommendations.Add(healthAssessment.Recommendation);
        }

        if (predictionResult.Recommendations != null)
        {
            recommendations.AddRange(
                predictionResult.Recommendations
                    .Where(recommendation =>
                        !string.IsNullOrWhiteSpace(recommendation)));
        }

        recommendations = recommendations
            .Distinct(StringComparer.OrdinalIgnoreCase)
            .ToList();

        // 7. Build the unified assessment response.
        var result = new UnifiedMachineAssessmentResponse
        {
            MachineId = equipmentData.MachineId,
            MachineName = equipmentData.MachineName,
            AssessedAt = DateTime.UtcNow,
            SensorReadings = equipmentData.Readings,

            EquipmentHealth = healthAssessment,

            FailurePrediction = new AIComponentResultResponse
            {
                Available = predictiveMaintenanceExecutedSuccessfully,
                Result = predictiveMaintenanceExecutedSuccessfully
                    ? JsonSerializer.SerializeToElement(predictionResult)
                    : null
            },

            AnomalyDetection = new AIComponentResultResponse
            {
                Available = predictiveMaintenanceExecutedSuccessfully
                    && predictionResult.Anomaly != null,

                Result = predictionResult.Anomaly != null
                    ? JsonSerializer.SerializeToElement(
                        predictionResult.Anomaly)
                    : null
            },

            RemainingUsefulLife = new AIComponentResultResponse
            {
                Available = predictiveMaintenanceExecutedSuccessfully
                    && predictionResult.RemainingUsefulLife != null,

                Result = predictionResult.RemainingUsefulLife != null
                    ? JsonSerializer.SerializeToElement(
                        predictionResult.RemainingUsefulLife)
                    : null
            },

            MaintenanceStatus = new MaintenanceStatusResponse
            {
                Overdue = equipmentData.OverdueMaintenance,
                Verified = equipmentData.OverdueMaintenance.HasValue
            },

            AlertStatus = new AlertStatusResponse
            {
                OpenCritical = equipmentData.OpenCriticalAlert,
                Verified = equipmentData.OpenCriticalAlert.HasValue
            },

            OverallRisk = overallRisk,

            Recommendations = recommendations
        };

        _logger.LogInformation(
            "Unified assessment completed for {MachineName}. " +
            "Health score: {HealthScore}, Health status: {HealthStatus}, " +
            "Overall risk: {OverallRisk}, Risk score: {RiskScore}, " +
            "Trust score: {TrustScore}, Safety override: {SafetyOverride}, " +
            "Health API executed: {HealthExecuted}, " +
            "Predictive maintenance API executed: {PredictionExecuted}.",
            equipmentData.MachineName,
            healthAssessment.HealthScore,
            healthAssessment.Status,
            result.OverallRisk.Level,
            result.OverallRisk.Score,
            result.OverallRisk.TrustScore,
            result.OverallRisk.SafetyOverrideApplied,
            equipmentHealthExecutedSuccessfully,
            predictiveMaintenanceExecutedSuccessfully);

        return result;
    }
}
