using System.ComponentModel.DataAnnotations;

namespace IndustrialAI.API.Models.Requests;

public class UnifiedMachineAssessmentRequest
{
    [Required]
    [StringLength(100)]
    public string MachineName { get; set; } = string.Empty;
}