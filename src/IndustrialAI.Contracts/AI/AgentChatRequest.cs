namespace IndustrialAI.Contracts.AI;

public sealed record AgentChatRequest(
    string Message,
    string? ConversationId = null,
    string? MachineId = null);