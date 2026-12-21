using Azure;
using Azure.AI.OpenAI;
using Azure.Identity;
using Azure.Messaging.ServiceBus;
using Azure.Search.Documents;
using Azure.Storage.Blobs;

using IndustrialAI.Application.Interfaces;
using IndustrialAI.Infrastructure.AI;
using IndustrialAI.Infrastructure.Persistence;

using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;

using IndustrialAI.Infrastructure.Services;


namespace IndustrialAI.Infrastructure;

public static class DependencyInjection
{
    public static IServiceCollection AddInfrastructure(
        this IServiceCollection services,
        IConfiguration configuration)
    {
        // Database
        services.AddDbContext<IndustrialDbContext>(options =>
            options.UseSqlServer(
                configuration.GetConnectionString("DefaultConnection")));

        // Repositories
        // services.AddScoped<IMachineRepository, MachineRepository>();
        // services.AddScoped<ISensorRepository, SensorRepository>();
        // services.AddScoped<IAlertRepository, AlertRepository>();
        // services.AddScoped<IPredictionRepository, PredictionRepository>();
        // services.AddScoped<IUnitOfWork, UnitOfWork>();

        // Azure Blob Storage
        services.AddSingleton(_ =>
            new BlobServiceClient(
                configuration["AzureStorage:ConnectionString"]));

        // Azure AI Search
        services.AddSingleton(_ =>
            new SearchClient(
                new Uri(configuration["AzureSearch:Endpoint"]!),
                configuration["AzureSearch:IndexName"]!,
                new AzureKeyCredential(
                    configuration["AzureSearch:ApiKey"]!)));

        // Azure OpenAI
        services.AddSingleton(_ =>
            new AzureOpenAIClient(
                new Uri(configuration["AzureOpenAI:Endpoint"]!),
                new AzureKeyCredential(
                    configuration["AzureOpenAI:ApiKey"]!)));

        // Azure Service Bus
        services.AddSingleton(_ =>
            new ServiceBusClient(
                configuration["ServiceBus:ConnectionString"]!));

        // Infrastructure Services
        services.AddScoped<AzureOpenAIService>();
        services.AddScoped<AzureSearchService>();

        // Equipment Health Repository
        services.AddScoped<
            IEquipmentHealthRepository,
            EquipmentHealthRepository>();

        //Agent service
        services.AddHttpClient<IAgentService, AgentService>(client =>
        {
            client.BaseAddress = new Uri(
                configuration["AIService:BaseUrl"]
                ?? throw new InvalidOperationException(
                    "AIService:BaseUrl is not configured."));

            client.Timeout = TimeSpan.FromSeconds(90);
        });

        // FastAPI AI Service
        services.AddHttpClient<IAIService, AIService>(client =>
        {
            client.BaseAddress = new Uri(
                configuration["AIService:BaseUrl"]!);

            client.Timeout = TimeSpan.FromSeconds(
                configuration.GetValue<int>("AIService:Timeout", 120));

            client.DefaultRequestHeaders.Add(
                "Accept",
                "application/json");
        });



        return services;
    }
}