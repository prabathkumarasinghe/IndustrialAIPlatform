using System;
using Microsoft.EntityFrameworkCore.Migrations;

#nullable disable

namespace IndustrialAI.Infrastructure.Migrations
{
    /// <inheritdoc />
    public partial class AddMachineRelationshipToAlert : Migration
    {
        /// <inheritdoc />
        protected override void Up(MigrationBuilder migrationBuilder)
        {
            migrationBuilder.DropIndex(
                name: "IX_Alerts_IsResolved_Severity",
                table: "Alerts");

            migrationBuilder.AddColumn<Guid>(
                name: "MachineId",
                table: "Alerts",
                type: "uniqueidentifier",
                nullable: true);

            migrationBuilder.CreateIndex(
                name: "IX_Alerts_MachineId_Severity_IsResolved",
                table: "Alerts",
                columns: new[] { "MachineId", "Severity", "IsResolved" });

            migrationBuilder.AddForeignKey(
                name: "FK_Alerts_Machines_MachineId",
                table: "Alerts",
                column: "MachineId",
                principalTable: "Machines",
                principalColumn: "Id",
                onDelete: ReferentialAction.Restrict);
        }

        /// <inheritdoc />
        protected override void Down(MigrationBuilder migrationBuilder)
        {
            migrationBuilder.DropForeignKey(
                name: "FK_Alerts_Machines_MachineId",
                table: "Alerts");

            migrationBuilder.DropIndex(
                name: "IX_Alerts_MachineId_Severity_IsResolved",
                table: "Alerts");

            migrationBuilder.DropColumn(
                name: "MachineId",
                table: "Alerts");

            migrationBuilder.CreateIndex(
                name: "IX_Alerts_IsResolved_Severity",
                table: "Alerts",
                columns: new[] { "IsResolved", "Severity" });
        }
    }
}
