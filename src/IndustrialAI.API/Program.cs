using IndustrialAI.API.Extensions;
using IndustrialAI.API.Services;
using IndustrialAI.API.Services.Interfaces;
using IndustrialAI.Application;
using IndustrialAI.Infrastructure;
using IndustrialAI.Infrastructure.Persistence;
using Microsoft.EntityFrameworkCore;
using IndustrialAI.API.Services;
using IndustrialAI.API.Services.Interfaces;
var builder = WebApplication.CreateBuilder(args);

builder.Services.AddApiServices();

builder.Services.AddSwaggerDocumentation();

builder.Services.AddApplication();

builder.Services.AddInfrastructure(builder.Configuration);

builder.Services.AddDbContext<IndustrialDbContext>(options =>
    options.UseSqlServer(
        builder.Configuration.GetConnectionString("DefaultConnection")));

builder.Services.AddJwtAuthentication(builder.Configuration);

//builder.Services.AddHttpClient<IAIService, AIService>(client =>
//{
//    client.BaseAddress = new Uri("http://localhost:8001");
//});\
builder.Services.AddScoped<
    IUnifiedMachineAssessmentService,
    UnifiedMachineAssessmentService>();

builder.Services.AddScoped<
    ITrustAwareRiskFusionService,
    TrustAwareRiskFusionService>();

builder.Services.AddHttpClient<
    IEquipmentHealthApiClient,
    EquipmentHealthApiClient>(client =>
    {
        var baseUrl = builder.Configuration["AIService:BaseUrl"]
            ?? throw new InvalidOperationException(
                "AIService:BaseUrl is not configured.");

        client.BaseAddress = new Uri(baseUrl.TrimEnd('/') + "/");
        client.Timeout = TimeSpan.FromSeconds(120);
    });

builder.Services.AddHttpClient<
    IFailurePredictionApiClient,
    FailurePredictionApiClient>(client =>
    {
        var baseUrl = builder.Configuration["AIService:BaseUrl"]
            ?? throw new InvalidOperationException(
                "AIService:BaseUrl is not configured.");

        client.BaseAddress = new Uri(
            baseUrl.TrimEnd('/') + "/");

        client.Timeout = TimeSpan.FromSeconds(120);
    });




var app = builder.Build();

if (app.Environment.IsDevelopment())
{
    app.UseSwagger();
    app.UseSwaggerUI();
}

app.UseApplicationMiddleware();

app.MapControllers();

app.Run();