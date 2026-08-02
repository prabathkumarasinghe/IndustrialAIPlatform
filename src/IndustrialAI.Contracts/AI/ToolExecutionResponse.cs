using System.Text.Json.Serialization;

namespace IndustrialAI.Contracts.AI;

public sealed record ToolExecutionResponse(
    [property: JsonPropertyName("tool_name")]
    string? ToolName,

    [property: JsonPropertyName("status")]
    string Status,

    [property: JsonPropertyName("output")]
    object? Output,

    [property: JsonPropertyName("error")]
    string? Error
);