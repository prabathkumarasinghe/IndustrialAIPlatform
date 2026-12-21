using System;
using Microsoft.EntityFrameworkCore.Migrations;

#nullable disable

namespace IndustrialAI.Infrastructure.Migrations
{
    /// <inheritdoc />
    public partial class AddMaintenanceDueDateAndStatus : Migration
    {
        /// <inheritdoc />
        protected override void Up(MigrationBuilder migrationBuilder)
        {
            migrationBuilder.DropIndex(
                name: "IX_SensorReadings_SensorId",
                table: "SensorReadings");

            migrationBuilder.AlterColumn<string>(
                name: "Name",
                table: "Sensors",
                type: "nvarchar(100)",
                maxLength: 100,
                nullable: false,
                oldClrType: typeof(string),
                oldType: "nvarchar(max)");

            migrationBuilder.AlterColumn<string>(
                name: "Description",
                table: "MaintenanceRecords",
                type: "nvarchar(1000)",
                maxLength: 1000,
                nullable: false,
                oldClrType: typeof(string),
                oldType: "nvarchar(max)");

            migrationBuilder.AddColumn<DateTime>(
                name: "CompletedAt",
                table: "MaintenanceRecords",
                type: "datetime2",
                nullable: true);

            migrationBuilder.AddColumn<DateOnly>(
                name: "DueDate",
                table: "MaintenanceRecords",
                type: "date",
                nullable: true);

            migrationBuilder.AddColumn<int>(
                name: "Status",
                table: "MaintenanceRecords",
                type: "int",
                nullable: false,
                defaultValue: 0);

            migrationBuilder.AlterColumn<string>(
                name: "Message",
                table: "Alerts",
                type: "nvarchar(1000)",
                maxLength: 1000,
                nullable: false,
                oldClrType: typeof(string),
                oldType: "nvarchar(max)");

            migrationBuilder.CreateIndex(
                name: "IX_SensorReadings_SensorId_Timestamp",
                table: "SensorReadings",
                columns: new[] { "SensorId", "Timestamp" });

            migrationBuilder.CreateIndex(
                name: "IX_MaintenanceRecords_MachineId_DueDate_Status",
                table: "MaintenanceRecords",
                columns: new[] { "MachineId", "DueDate", "Status" });

            migrationBuilder.CreateIndex(
                name: "IX_Alerts_IsResolved_Severity",
                table: "Alerts",
                columns: new[] { "IsResolved", "Severity" });

            migrationBuilder.AddForeignKey(
                name: "FK_MaintenanceRecords_Machines_MachineId",
                table: "MaintenanceRecords",
                column: "MachineId",
                principalTable: "Machines",
                principalColumn: "Id",
                onDelete: ReferentialAction.Restrict);
        }

        /// <inheritdoc />
        protected override void Down(MigrationBuilder migrationBuilder)
        {
            migrationBuilder.DropForeignKey(
                name: "FK_MaintenanceRecords_Machines_MachineId",
                table: "MaintenanceRecords");

            migrationBuilder.DropIndex(
                name: "IX_SensorReadings_SensorId_Timestamp",
                table: "SensorReadings");

            migrationBuilder.DropIndex(
                name: "IX_MaintenanceRecords_MachineId_DueDate_Status",
                table: "MaintenanceRecords");

            migrationBuilder.DropIndex(
                name: "IX_Alerts_IsResolved_Severity",
                table: "Alerts");

            migrationBuilder.DropColumn(
                name: "CompletedAt",
                table: "MaintenanceRecords");

            migrationBuilder.DropColumn(
                name: "DueDate",
                table: "MaintenanceRecords");

            migrationBuilder.DropColumn(
                name: "Status",
                table: "MaintenanceRecords");

            migrationBuilder.AlterColumn<string>(
                name: "Name",
                table: "Sensors",
                type: "nvarchar(max)",
                nullable: false,
                oldClrType: typeof(string),
                oldType: "nvarchar(100)",
                oldMaxLength: 100);

            migrationBuilder.AlterColumn<string>(
                name: "Description",
                table: "MaintenanceRecords",
                type: "nvarchar(max)",
                nullable: false,
                oldClrType: typeof(string),
                oldType: "nvarchar(1000)",
                oldMaxLength: 1000);

            migrationBuilder.AlterColumn<string>(
                name: "Message",
                table: "Alerts",
                type: "nvarchar(max)",
                nullable: false,
                oldClrType: typeof(string),
                oldType: "nvarchar(1000)",
                oldMaxLength: 1000);

            migrationBuilder.CreateIndex(
                name: "IX_SensorReadings_SensorId",
                table: "SensorReadings",
                column: "SensorId");
        }
    }
}
