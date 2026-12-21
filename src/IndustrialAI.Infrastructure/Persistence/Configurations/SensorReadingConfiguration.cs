using IndustrialAI.Domain.Entities;
using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.Metadata.Builders;

namespace IndustrialAI.Infrastructure.Persistence.Configurations;

public class SensorReadingConfiguration
    : IEntityTypeConfiguration<SensorReading>
{
    public void Configure(EntityTypeBuilder<SensorReading> builder)
    {
        builder.HasKey(x => x.Id);

        builder.Property(x => x.Value)
            .IsRequired();

        builder.Property(x => x.Timestamp)
            .IsRequired();

        builder.HasOne(x => x.Sensor)
            .WithMany()
            .HasForeignKey(x => x.SensorId)
            .IsRequired();

        builder.HasIndex(x => new { x.SensorId, x.Timestamp });
    }
}