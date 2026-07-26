using IndustrialAI.Application.DTOs;

namespace IndustrialAI.Application.Interfaces;

public interface IAIService
{
    Task<PredictionDto> PredictAsync(PredictionRequestDto request);

    Task<ForecastDto> ForecastAsync(ForecastRequestDto request);

    Task<AnomalyDto> DetectAnomalyAsync(AnomalyRequestDto request);

    Task<ChatDto> ChatAsync(ChatRequestDto request);

    Task<EmbeddingDto> GenerateEmbeddingAsync(EmbeddingRequestDto request);

    Task<EquipmentHealthDto> GetHealthScoreAsync(MaintenanceRequestDto request);

    Task<RemainingLifeDto> GetRemainingLifeAsync(MaintenanceRequestDto request);

    Task<MaintenanceAdviceDto> GetMaintenanceAdviceAsync(MaintenanceRequestDto request);
}