
using IndustrialAI.API.Models.Requests;
using IndustrialAI.API.Models.Responses;

namespace IndustrialAI.API.Services.Interfaces;

public interface IEquipmentHealthApiClient
{
    Task<EquipmentHealthResponse> AssessAsync(
        EquipmentHealthRequest request,
        CancellationToken cancellationToken = default);
}
