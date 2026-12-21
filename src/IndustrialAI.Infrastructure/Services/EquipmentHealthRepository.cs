
using IndustrialAI.Application.Interfaces;
using IndustrialAI.Domain.Enums;
using IndustrialAI.Infrastructure.Persistence;
using Microsoft.EntityFrameworkCore;

namespace IndustrialAI.Infrastructure.Services;

public class EquipmentHealthRepository : IEquipmentHealthRepository
{
    private readonly IndustrialDbContext _context;

    public EquipmentHealthRepository(IndustrialDbContext context)
    {
        _context = context;
    }

    public async Task<EquipmentHealthData?> GetLatestReadingsAsync(
        string machineName,
        CancellationToken cancellationToken = default)
    {
        if (string.IsNullOrWhiteSpace(machineName))
        {
            throw new ArgumentException(
                "Machine name cannot be empty.",
                nameof(machineName));
        }

        var normalizedMachineName = machineName.Trim();

        // 1. Find the machine
        var machine = await _context.Machines
            .AsNoTracking()
            .FirstOrDefaultAsync(
                m => m.Name == normalizedMachineName,
                cancellationToken);

        if (machine == null)
        {
            return null;
        }

        // 2. Retrieve the latest reading for each sensor
        var sensorReadings = await _context.Sensors
            .AsNoTracking()
            .Where(s => s.MachineId == machine.Id)
            .Select(s => new
            {
                s.Type,

                LatestValue = _context.SensorReadings
                    .Where(r => r.SensorId == s.Id)
                    .OrderByDescending(r => r.Timestamp)
                    .ThenByDescending(r => r.Id)
                    .Select(r => (double?)r.Value)
                    .FirstOrDefault()
            })
            .ToListAsync(cancellationToken);

        // 3. Map SensorType enum values to Python reading keys
        var readings = new Dictionary<string, double>();

        foreach (var sensor in sensorReadings)
        {
            if (!sensor.LatestValue.HasValue)
            {
                continue;
            }

            var readingKey = GetReadingKey(sensor.Type);

            if (readingKey != null)
            {
                readings[readingKey] = sensor.LatestValue.Value;
            }
        }

        // 4. Get today's date for overdue calculation
        var today = DateOnly.FromDateTime(DateTime.UtcNow);

        // 5. Retrieve scheduled maintenance records
        var maintenanceRecords = await _context.MaintenanceRecords
            .AsNoTracking()
            .Where(x => x.MachineId == machine.Id)
            .Where(x => x.DueDate.HasValue)
            .Select(x => new
            {
                x.DueDate,
                x.Status
            })
            .ToListAsync(cancellationToken);

        // Null means maintenance status cannot be verified
        bool? overdueMaintenance = null;

        if (maintenanceRecords.Count > 0)
        {
            overdueMaintenance = maintenanceRecords.Any(x =>
                x.DueDate!.Value < today &&
                x.Status != MaintenanceStatus.Completed &&
                x.Status != MaintenanceStatus.Cancelled);
        }

        // 6. Check for unresolved critical alerts without machine assignment
        var unassignedCriticalAlertExists =
            await _context.Alerts
                .AsNoTracking()
                .AnyAsync(x =>
                    x.MachineId == null &&
                    x.Severity == AlertSeverity.Critical &&
                    !x.IsResolved,
                    cancellationToken);

        // 7. Check unresolved critical alerts for this machine
        bool? openCriticalAlert = null;

        if (!unassignedCriticalAlertExists)
        {
            openCriticalAlert = await _context.Alerts
                .AsNoTracking()
                .AnyAsync(x =>
                    x.MachineId == machine.Id &&
                    x.Severity == AlertSeverity.Critical &&
                    !x.IsResolved,
                    cancellationToken);
        }

        // 8. Return complete equipment health data
        return new EquipmentHealthData
        {
            MachineId = machine.Id,
            MachineName = machine.Name,
            Readings = readings,
            OverdueMaintenance = overdueMaintenance,
            OpenCriticalAlert = openCriticalAlert
        };
    }

    private static string? GetReadingKey(SensorType sensorType)
    {
        return sensorType switch
        {
            SensorType.Temperature => "temperature",
            SensorType.Vibration => "vibration",
            SensorType.Pressure => "pressure",
            SensorType.Humidity => "humidity",
            SensorType.Current => "motor_current",
            SensorType.Voltage => "voltage",
            SensorType.RPM => "rpm",
            _ => null
        };
    }
}
