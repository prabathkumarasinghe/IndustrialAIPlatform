using System.Text.Json;
using System.Text.Json.Serialization;

namespace IndustrialAI.Contracts.AI;

public sealed record ToolExecutionResponse(
    [property: JsonPropertyName("toolName")]
    string? ToolName,

    [property: JsonPropertyName("status")]
    string? Status,

    [property: JsonPropertyName("output")]
    JsonElement? Output,

    [property: JsonPropertyName("error")]
    string? Error
);