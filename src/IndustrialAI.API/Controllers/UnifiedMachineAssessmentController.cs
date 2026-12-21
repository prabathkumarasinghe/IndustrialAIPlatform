
using IndustrialAI.API.Models.Requests;
using IndustrialAI.API.Services.Interfaces;
using Microsoft.AspNetCore.Mvc;

namespace IndustrialAI.API.Controllers;

[ApiController]
[Route("api/unified-assessment")]
public class UnifiedMachineAssessmentController : ControllerBase
{
    private readonly IUnifiedMachineAssessmentService _assessmentService;
    private readonly ILogger<UnifiedMachineAssessmentController> _logger;

    public UnifiedMachineAssessmentController(
        IUnifiedMachineAssessmentService assessmentService,
        ILogger<UnifiedMachineAssessmentController> logger)
    {
        _assessmentService = assessmentService;
        _logger = logger;
    }

    /// <summary>
    /// Performs a unified predictive maintenance assessment
    /// for the specified machine.
    /// </summary>
    /// <remarks>
    /// Example request:
    /// {
    ///     "machineName": "M-101"
    /// }
    /// </remarks>
    [HttpPost]
    [ProducesResponseType(StatusCodes.Status200OK)]
    [ProducesResponseType(StatusCodes.Status400BadRequest)]
    [ProducesResponseType(StatusCodes.Status404NotFound)]
    [ProducesResponseType(StatusCodes.Status500InternalServerError)]
    [ProducesResponseType(StatusCodes.Status502BadGateway)]
    [ProducesResponseType(StatusCodes.Status504GatewayTimeout)]
    public async Task<IActionResult> AssessMachine(
        [FromBody] UnifiedMachineAssessmentRequest request,
        CancellationToken cancellationToken)
    {
        try
        {
            if (request == null ||
                string.IsNullOrWhiteSpace(request.MachineName))
            {
                return BadRequest(new
                {
                    message = "Machine name is required."
                });
            }

            _logger.LogInformation(
                "Unified assessment requested for machine {MachineName}.",
                request.MachineName);

            var result = await _assessmentService.AssessAsync(
                request,
                cancellationToken);

            _logger.LogInformation(
                "Unified assessment completed for machine {MachineName}.",
                request.MachineName);

            return Ok(result);
        }
        catch (KeyNotFoundException exception)
        {
            _logger.LogWarning(
                exception,
                "Machine not found: {MachineName}",
                request.MachineName);

            return NotFound(new
            {
                message = exception.Message
            });
        }
        catch (HttpRequestException exception)
        {
            _logger.LogError(
                exception,
                "AI service communication failed for {MachineName}.",
                request.MachineName);

            return StatusCode(
                StatusCodes.Status502BadGateway,
                new
                {
                    message = "Unable to communicate with the Python AI service."
                });
        }
        catch (TaskCanceledException exception)
            when (!cancellationToken.IsCancellationRequested)
        {
            _logger.LogError(
                exception,
                "AI service timed out for {MachineName}.",
                request.MachineName);

            return StatusCode(
                StatusCodes.Status504GatewayTimeout,
                new
                {
                    message = "The AI service request timed out."
                });
        }
        catch (InvalidOperationException exception)
        {
            _logger.LogWarning(
                exception,
                "Assessment could not be completed for {MachineName}.",
                request.MachineName);

            return BadRequest(new
            {
                message = exception.Message
            });
        }
        catch (Exception exception)
        {
            _logger.LogError(
                exception,
                "Unified assessment failed for {MachineName}.",
                request.MachineName);

            return StatusCode(
                StatusCodes.Status500InternalServerError,
                new
                {
                    message = "Unified machine assessment failed."
                });
        }
    }
}
