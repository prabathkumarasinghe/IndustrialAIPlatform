
using IndustrialAI.Domain.Entities;
using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.Metadata.Builders;

namespace IndustrialAI.Infrastructure.Persistence.Configurations;

public class MaintenanceRecordConfiguration
    : IEntityTypeConfiguration<MaintenanceRecord>
{
    public void Configure(EntityTypeBuilder<MaintenanceRecord> builder)
    {
        builder.HasKey(x => x.Id);

        builder.Property(x => x.MachineId)
            .IsRequired();

        builder.Property(x => x.MaintenanceDate)
            .IsRequired();

        builder.Property(x => x.DueDate)
            .HasColumnType("date")
            .IsRequired(false);

        builder.Property(x => x.CompletedAt)
            .IsRequired(false);

        builder.Property(x => x.Description)
            .HasMaxLength(1000)
            .IsRequired();

        builder.Property(x => x.Status)
            .HasConversion<int>()
            .IsRequired();

        // Existing Machine relationship retained
        builder.HasOne<Machine>()
            .WithMany()
            .HasForeignKey(x => x.MachineId)
            .IsRequired()
            .OnDelete(DeleteBehavior.Restrict);

        // Index for maintenance overdue queries
        builder.HasIndex(x => new
        {
            x.MachineId,
            x.DueDate,
            x.Status
        });
    }
}
