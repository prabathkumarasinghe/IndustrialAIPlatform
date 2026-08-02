using System.Text.Json.Serialization;

namespace IndustrialAI.Contracts.AI;

public sealed record AgentChatResponse(
    [property: JsonPropertyName("conversation_id")]
    string? ConversationId,

    [property: JsonPropertyName("answer")]
    string Answer,

    [property: JsonPropertyName("machine_id")]
    string? MachineId,

    [property: JsonPropertyName("tools_used")]
    IReadOnlyCollection<string>? ToolsUsed,

    [property: JsonPropertyName("executions")]
    IReadOnlyCollection<ToolExecutionResponse>? Executions
);