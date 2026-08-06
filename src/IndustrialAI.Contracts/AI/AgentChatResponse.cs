using System.Text.Json;
using System.Text.Json.Serialization;

namespace IndustrialAI.Contracts.AI;

public sealed record AgentChatResponse(
    [property: JsonPropertyName("conversationId")]
    string? ConversationId,

    [property: JsonPropertyName("answer")]
    string? Answer,

    [property: JsonPropertyName("machineId")]
    string? MachineId,

    [property: JsonPropertyName("agentsUsed")]
    IReadOnlyCollection<string>? AgentsUsed,

    [property: JsonPropertyName("toolsUsed")]
    IReadOnlyCollection<string>? ToolsUsed,

    [property: JsonPropertyName("agentExecutions")]
    IReadOnlyCollection<SpecializedAgentExecutionResponse>?
        AgentExecutions,

    [property: JsonPropertyName("executions")]
    IReadOnlyCollection<ToolExecutionResponse>? Executions
);

public sealed record SpecializedAgentExecutionResponse(
    [property: JsonPropertyName("agentName")]
    string? AgentName,

    [property: JsonPropertyName("status")]
    string? Status,

    [property: JsonPropertyName("summary")]
    string? Summary,

    [property: JsonPropertyName("toolsUsed")]
    IReadOnlyCollection<string>? ToolsUsed,

    [property: JsonPropertyName("toolExecutions")]
    IReadOnlyCollection<ToolExecutionResponse>?
        ToolExecutions,

    [property: JsonPropertyName("output")]
    JsonElement? Output,

    [property: JsonPropertyName("error")]
    string? Error
);