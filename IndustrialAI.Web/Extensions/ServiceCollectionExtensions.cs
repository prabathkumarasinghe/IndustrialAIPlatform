using IndustrialAI.Web.Services;

namespace IndustrialAI.Web.Extensions;

public static class ServiceCollectionExtensions
{
    public static IServiceCollection AddIndustrialApiClient(
        this IServiceCollection services,
        IConfiguration configuration)
    {
        var baseUrl = configuration["IndustrialApi:BaseUrl"]
            ?? throw new InvalidOperationException(
                "IndustrialApi:BaseUrl is not configured.");

        if (!Uri.TryCreate(baseUrl, UriKind.Absolute, out var apiUri))
        {
            throw new InvalidOperationException(
                "IndustrialApi:BaseUrl must be a valid absolute URL.");
        }

        services.AddHttpClient<IIndustrialApiClient, IndustrialApiClient>(
            client =>
            {
                client.BaseAddress = apiUri;
                client.Timeout = TimeSpan.FromSeconds(120);
            });

        return services;
    }
}