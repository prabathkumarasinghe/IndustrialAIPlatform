using IndustrialAI.Contracts.AI;
using Markdig;
using System.ComponentModel.DataAnnotations;

namespace IndustrialAI.Web.Models;

public sealed class AgentChatViewModel
{
    [Display(Name = "Machine ID")]
    public string? MachineId { get; set; } = "M-101";

    [Required(ErrorMessage = "Enter an investigation request.")]
    [Display(Name = "Investigation Request")]
    public string Message { get; set; } =
        "Machine M-101 is overheating. Is it safe to continue operating?";

    public string? ConversationId { get; set; }

    public AgentChatResponse? Response { get; set; }

    public string? ErrorMessage { get; set; }

    public bool IsSuccessful =>
        Response is not null &&
        string.IsNullOrWhiteSpace(ErrorMessage);

    public IReadOnlyCollection<string> SampleQueries { get; } =
    [
        "Machine M-101 is overheating. Is it safe to continue operating?",
        "What is the current health of Machine M-101?",
        "Which failure is most likely for Machine M-101?",
        "Show the maintenance history for Machine M-101.",
        "What does the manual say about Machine M-101 overheating?",
        "Forecast the bearing temperature of Machine M-101 for the next 6 hours.",
        "Machine M-101 is overheating and vibrating excessively. Retrieve the current sensor readings, calculate the equipment health, predict the most likely failure, review the maintenance history, search the manual for troubleshooting guidance, determine whether it is safe to continue operating, and generate a complete maintenance report."
    ];

    public string AnswerHtml
    {
        get
        {
            if (Response is null ||
                string.IsNullOrWhiteSpace(Response.Answer))
            {
                return string.Empty;
            }

            var pipeline = new MarkdownPipelineBuilder()
                .UseAdvancedExtensions()
                .Build();

            return Markdown.ToHtml(
                Response.Answer,
                pipeline);
        }
    }
}