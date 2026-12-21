using IndustrialAI.API.Models.Requests;
using IndustrialAI.API.Models.Responses;

namespace IndustrialAI.API.Services.Interfaces;

public interface IUnifiedMachineAssessmentService
{
    Task<UnifiedMachineAssessmentResponse> AssessAsync(
        UnifiedMachineAssessmentRequest request,
        CancellationToken cancellationToken = default);
}