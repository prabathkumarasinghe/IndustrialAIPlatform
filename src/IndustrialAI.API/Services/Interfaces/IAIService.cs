namespace IndustrialAI.API.Services.Interfaces;

using IndustrialAI.API.Models.Requests;
using IndustrialAI.API.Models.Responses;

public interface IAIService
{
    Task<PredictionResponse?> PredictAsync(PredictionRequest request);

    Task<string> AskAsync(string question);
}