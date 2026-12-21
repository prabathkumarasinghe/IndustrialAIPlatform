using System.Text.Json;

namespace IndustrialAI.API.Models.Responses;

public class AIComponentResultResponse
{
    public bool Available { get; set; }

    public JsonElement? Result { get; set; }

    public string? Error { get; set; }
}