
using System.Linq;
using IndustrialAI.API.Models.Requests;
using IndustrialAI.API.Services.Interfaces;
using IndustrialAI.Application.Interfaces;
using Microsoft.AspNetCore.Mvc;

namespace IndustrialAI.API.Controllers;

[ApiController]
[Route("api/equipment-health")]
public class EquipmentHealthController : ControllerBase
{
    private readonly IEquipmentHealthRepository _repository;
    private readonly IEquipmentHealthApiClient _pythonClient;
    private readonly ILogger<EquipmentHealthController> _logger;

    public EquipmentHealthController(
        IEquipmentHealthRepository repository,
        IEquipmentHealthApiClient pythonClient,
        ILogger<EquipmentHealthController> logger)
    {
        _repository = repository;
        _pythonClient = pythonClient;
        _logger = logger;
    }

    // GET: api/equipment-health/M-101
    // Retrieves sensor readings, maintenance status and alert status.
    [HttpGet("{machineName}")]
    public async Task<IActionResult> GetLatestReadings(
        string machineName,
        CancellationToken cancellationToken)
    {
        var result = await _repository.GetLatestReadingsAsync(
            machineName,
            cancellationToken);

        if (result == null)
        {
            return NotFound(new
            {
                message = $"Machine '{machineName}' was not found."
            });
        }

        if (result.Readings.Count == 0)
        {
            return NotFound(new
            {
                message = $"No sensor readings found for '{machineName}'."
            });
        }

        return Ok(result);
    }

    // POST: api/equipment-health/M-101/assess
    // Retrieves SQL data and sends the assessment request to Python.
    [HttpPost("{machineName}/assess")]
    public async Task<IActionResult> AssessEquipmentHealth(
        string machineName,
        CancellationToken cancellationToken)
    {
        try
        {
            // 1. Retrieve equipment data from SQL Server.
            var equipmentData =
                await _repository.GetLatestReadingsAsync(
                    machineName,
                    cancellationToken);

            if (equipmentData == null)
            {
                return NotFound(new
                {
                    message = $"Machine '{machineName}' was not found."
                });
            }

            if (equipmentData.Readings.Count == 0)
            {
                return NotFound(new
                {
                    message = $"No sensor readings found for '{machineName}'."
                });
            }

            // 2. Validate required sensor readings.
            var requiredReadings = new[]
            {
                "temperature",
                "vibration"
            };

            var missingReadings = requiredReadings
                .Where(key => !equipmentData.Readings.ContainsKey(key))
                .ToList();

            if (missingReadings.Count > 0)
            {
                return BadRequest(new
                {
                    message = "Required sensor readings are missing.",
                    missingReadings
                });
            }

            // 3. Prepare the Python equipment health request.
            var request = new EquipmentHealthRequest
            {
                // Python expects the machine name, e.g. M-101.
                MachineId = equipmentData.MachineName,

                Readings = equipmentData.Readings,

                // Database-backed maintenance status.
                OverdueMaintenance = equipmentData.OverdueMaintenance,

                // Database-backed critical alert status.
                OpenCriticalAlert = equipmentData.OpenCriticalAlert
            };

            // 4. Log retrieved status information.
            _logger.LogInformation(
                "Assessing {MachineName}. Overdue maintenance: {OverdueMaintenance}, Open critical alert: {OpenCriticalAlert}",
                equipmentData.MachineName,
                equipmentData.OverdueMaintenance,
                equipmentData.OpenCriticalAlert);

            // 5. Call Python FastAPI.
            var healthAssessment =
                await _pythonClient.AssessAsync(
                    request,
                    cancellationToken);

            // 6. Return the integrated result.
            return Ok(new
            {
                databaseMachineId = equipmentData.MachineId,
                machineName = equipmentData.MachineName,
                sensorReadings = equipmentData.Readings,

                maintenanceStatus = new
                {
                    overdue = equipmentData.OverdueMaintenance
                },

                alertStatus = new
                {
                    openCritical = equipmentData.OpenCriticalAlert
                },

                healthAssessment
            });
        }
        catch (HttpRequestException exception)
        {
            _logger.LogError(
                exception,
                "Python AI service communication failed for {MachineName}",
                machineName);

            return StatusCode(
                StatusCodes.Status502BadGateway,
                new
                {
                    message = "Unable to communicate with Python AI service."
                });
        }
        catch (TaskCanceledException exception)
            when (!cancellationToken.IsCancellationRequested)
        {
            _logger.LogError(
                exception,
                "Python AI service timed out for {MachineName}",
                machineName);

            return StatusCode(
                StatusCodes.Status504GatewayTimeout,
                new
                {
                    message = "Python AI service request timed out."
                });
        }
        catch (Exception exception)
        {
            _logger.LogError(
                exception,
                "Equipment health assessment failed for {MachineName}",
                machineName);

            return StatusCode(
                StatusCodes.Status500InternalServerError,
                new
                {
                    message = "Equipment health assessment failed."
                });
        }
    }
}
