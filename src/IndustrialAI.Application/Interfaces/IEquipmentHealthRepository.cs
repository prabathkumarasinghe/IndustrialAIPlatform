
using IndustrialAI.Application.DTOs;

namespace IndustrialAI.Application.Interfaces;

public interface IEquipmentHealthRepository
{
    Task<EquipmentHealthData?> GetLatestReadingsAsync(
        string machineName,
        CancellationToken cancellationToken = default);
}
