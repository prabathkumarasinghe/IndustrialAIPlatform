
using IndustrialAI.API.Models.Requests;
using IndustrialAI.API.Models.Responses;

namespace IndustrialAI.API.Services.Interfaces;

public interface IFailurePredictionApiClient
{
    Task<PredictiveMaintenanceResponse> PredictAsync(
        PredictiveMaintenanceRequest request,
        CancellationToken cancellationToken = default);
}
