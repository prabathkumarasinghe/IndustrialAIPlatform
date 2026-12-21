
using IndustrialAI.API.Models.Responses;

namespace IndustrialAI.API.Services.Interfaces;

public interface ITrustAwareRiskFusionService
{
    OverallRiskResponse Fuse(
        EquipmentHealthResponse equipmentHealth,
        PredictiveMaintenanceResponse prediction,
        bool equipmentHealthExecutedSuccessfully,
        bool predictiveMaintenanceExecutedSuccessfully);
}
