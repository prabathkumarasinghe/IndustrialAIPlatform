
using IndustrialAI.API.Models.Responses;
using IndustrialAI.API.Services.Interfaces;

namespace IndustrialAI.API.Services;

public class TrustAwareRiskFusionService
    : ITrustAwareRiskFusionService
{
    // Provisional weights. These require validation using
    // historical failure data and maintenance expert feedback.
    private const double EquipmentHealthWeight = 0.60;
    private const double MaintenanceWeight = 0.20;
    private const double CriticalAlertWeight = 0.20;

    // Equipment health scoring is not yet calibrated against
    // validated industrial engineering thresholds.
    private const double EquipmentHealthTrustFactor = 0.60;

    private const int TotalComponents = 6;

    public OverallRiskResponse Fuse(
        EquipmentHealthResponse equipmentHealth,
        PredictiveMaintenanceResponse prediction,
        bool equipmentHealthExecutedSuccessfully,
        bool predictiveMaintenanceExecutedSuccessfully)
    {
        ArgumentNullException.ThrowIfNull(equipmentHealth);
        ArgumentNullException.ThrowIfNull(prediction);

        if (equipmentHealthExecutedSuccessfully)
        {
            ValidateHealthScore(equipmentHealth.HealthScore);
        }

        var contributions = new List<RiskContributionResponse>();
        var factors = new List<string>();

        // 1. Determine component availability.

        var equipmentHealthAvailable =
            equipmentHealthExecutedSuccessfully;

        var failurePredictionAvailable =
            predictiveMaintenanceExecutedSuccessfully &&
            IsValidProbability(prediction.FailureProbability);

        var anomalyDetectionAvailable =
            predictiveMaintenanceExecutedSuccessfully &&
            IsAnomalyDetectionAvailable(prediction.Anomaly);

        var remainingUsefulLifeAvailable =
            predictiveMaintenanceExecutedSuccessfully &&
            IsRemainingUsefulLifeAvailable(
                prediction.RemainingUsefulLife);

        var maintenanceVerified =
            equipmentHealth.MaintenanceStatus != null &&
            equipmentHealth.MaintenanceStatus.Verified &&
            equipmentHealth.MaintenanceStatus.Overdue.HasValue;

        var alertVerified =
            equipmentHealth.AlertStatus != null &&
            equipmentHealth.AlertStatus.Verified &&
            equipmentHealth.AlertStatus.OpenCritical.HasValue;

        var maintenanceAvailable = maintenanceVerified;
        var alertAvailable = alertVerified;

        var availableComponents = new[]
        {
            equipmentHealthAvailable,
            failurePredictionAvailable,
            anomalyDetectionAvailable,
            remainingUsefulLifeAvailable,
            maintenanceAvailable,
            alertAvailable
        }.Count(available => available);

        var componentTrust = new ComponentTrustResponse
        {
            EquipmentHealth = equipmentHealthAvailable
                ? "Limited"
                : "Unavailable",

            FailurePrediction = failurePredictionAvailable
                ? "Untrusted"
                : "Unavailable",

            AnomalyDetection = anomalyDetectionAvailable
                ? "Untrusted"
                : "Unavailable",

            RemainingUsefulLife = remainingUsefulLifeAvailable
                ? "Untrusted"
                : "Unavailable",

            MaintenanceStatus = maintenanceVerified
                ? "Trusted"
                : "Unavailable",

            AlertStatus = alertVerified
                ? "Trusted"
                : "Unavailable"
        };

        // 2. Equipment health contribution.

        var healthRisk = equipmentHealthAvailable
            ? 100.0 - equipmentHealth.HealthScore
            : (double?)null;

        contributions.Add(new RiskContributionResponse
        {
            Component = "EquipmentHealth",
            RiskScore = healthRisk,
            Weight = equipmentHealthAvailable
                ? EquipmentHealthWeight
                : null,
            TrustFactor = equipmentHealthAvailable
                ? EquipmentHealthTrustFactor
                : 0,
            IncludedInFusion = equipmentHealthAvailable,
            Reason = equipmentHealthAvailable
                ? "Included with limited trust because the health scoring " +
                  "thresholds have not yet been independently validated."
                : "Equipment health assessment was not successfully executed."
        });

        if (equipmentHealthAvailable && healthRisk > 0)
        {
            factors.Add(
                $"Equipment health score is {equipmentHealth.HealthScore:F1}/100.");
        }

        // 3. Failure prediction.
        // Excluded until model validation and calibration are completed.

        contributions.Add(new RiskContributionResponse
        {
            Component = "FailurePrediction",

            RiskScore = failurePredictionAvailable
                ? prediction.FailureProbability * 100.0
                : null,

            Weight = null,
            TrustFactor = 0,
            IncludedInFusion = false,

            Reason = failurePredictionAvailable
                ? "Prediction result is available but excluded because the " +
                  "failure prediction model has not yet been sufficiently " +
                  "validated and calibrated."
                : "Failure prediction result is unavailable or invalid."
        });

        // 4. Anomaly detection.
        // Avoid double-counting the anomaly result inside prediction.

        contributions.Add(new RiskContributionResponse
        {
            Component = "AnomalyDetection",
            RiskScore = null,
            Weight = null,
            TrustFactor = 0,
            IncludedInFusion = false,

            Reason = anomalyDetectionAvailable
                ? "Anomaly detection result is available through the aggregate " +
                  "predictive-maintenance endpoint but is excluded because " +
                  "anomaly thresholds and validation performance have not " +
                  "yet been established. Independent execution is not confirmed."
                : "Anomaly detection result is unavailable."
        });

        // 5. Remaining useful life.

        contributions.Add(new RiskContributionResponse
        {
            Component = "RemainingUsefulLife",
            RiskScore = null,
            Weight = null,
            TrustFactor = 0,
            IncludedInFusion = false,

            Reason = remainingUsefulLifeAvailable
                ? "RUL estimation result is available through the aggregate " +
                  "predictive-maintenance endpoint but is excluded because " +
                  "the estimation method has not yet been validated. " +
                  "Independent execution is not confirmed."
                : "RUL estimation result is unavailable."
        });

        // 6. Overdue maintenance.

        if (maintenanceVerified)
        {
            var maintenanceRisk =
                equipmentHealth.MaintenanceStatus!.Overdue!.Value
                    ? 100.0
                    : 0.0;

            contributions.Add(new RiskContributionResponse
            {
                Component = "MaintenanceStatus",
                RiskScore = maintenanceRisk,
                Weight = MaintenanceWeight,
                TrustFactor = 1.0,
                IncludedInFusion = true,

                Reason = equipmentHealth.MaintenanceStatus.Overdue.Value
                    ? "Verified overdue maintenance."
                    : "Maintenance status is verified and not overdue."
            });

            if (equipmentHealth.MaintenanceStatus.Overdue.Value)
            {
                factors.Add("Maintenance is overdue.");
            }
        }
        else
        {
            contributions.Add(new RiskContributionResponse
            {
                Component = "MaintenanceStatus",
                RiskScore = null,
                Weight = null,
                TrustFactor = 0,
                IncludedInFusion = false,
                Reason =
                    "Maintenance status is unavailable or not verified."
            });
        }

        // 7. Open critical alert.

        if (alertVerified)
        {
            var alertRisk =
                equipmentHealth.AlertStatus!.OpenCritical!.Value
                    ? 100.0
                    : 0.0;

            contributions.Add(new RiskContributionResponse
            {
                Component = "AlertStatus",
                RiskScore = alertRisk,
                Weight = CriticalAlertWeight,
                TrustFactor = 1.0,
                IncludedInFusion = true,

                Reason = equipmentHealth.AlertStatus.OpenCritical.Value
                    ? "A verified unresolved critical alert exists."
                    : "Alert status is verified and no open critical alert exists."
            });

            if (equipmentHealth.AlertStatus.OpenCritical.Value)
            {
                factors.Add("An open critical alert exists.");
            }
        }
        else
        {
            contributions.Add(new RiskContributionResponse
            {
                Component = "AlertStatus",
                RiskScore = null,
                Weight = null,
                TrustFactor = 0,
                IncludedInFusion = false,
                Reason =
                    "Alert status is unavailable or not verified."
            });
        }

        // 8. Calculate fusion coverage.

        var componentsIncludedInFusion = contributions.Count(
            item => item.IncludedInFusion &&
                    item.RiskScore.HasValue &&
                    item.Weight.HasValue &&
                    item.TrustFactor.HasValue);

        var componentCoverage = CalculateCoverage(
            availableComponents,
            TotalComponents);

        var fusionInclusionRate = CalculateCoverage(
            componentsIncludedInFusion,
            TotalComponents);

        // 9. Calculate execution and validation evidence.

        var evidenceQuality = BuildEvidenceQuality(
            equipmentHealthExecutedSuccessfully,
            predictiveMaintenanceExecutedSuccessfully,
            failurePredictionAvailable,
            anomalyDetectionAvailable,
            remainingUsefulLifeAvailable,
            maintenanceVerified,
            alertVerified,
            contributions);

        var successfullyExecutedComponents =
            evidenceQuality.Count(item => item.ExecutedSuccessfully);

        var validatedComponents =
            evidenceQuality.Count(item => item.Validated);

        var executionSuccessRate = CalculateCoverage(
            successfullyExecutedComponents,
            TotalComponents);

        var validationRate = CalculateCoverage(
            validatedComponents,
            TotalComponents);

        // 10. Calculate weighted risk using eligible evidence.

        var weightedRiskTotal = 0.0;
        var effectiveWeightTotal = 0.0;
        var availableWeightTotal = 0.0;
        var trustedWeightTotal = 0.0;

        foreach (var contribution in contributions.Where(
            item => item.IncludedInFusion))
        {
            if (!contribution.RiskScore.HasValue ||
                !contribution.Weight.HasValue ||
                !contribution.TrustFactor.HasValue)
            {
                continue;
            }

            var effectiveWeight =
                contribution.Weight.Value *
                contribution.TrustFactor.Value;

            weightedRiskTotal +=
                contribution.RiskScore.Value * effectiveWeight;

            effectiveWeightTotal += effectiveWeight;
            availableWeightTotal += contribution.Weight.Value;

            trustedWeightTotal +=
                contribution.Weight.Value *
                contribution.TrustFactor.Value;
        }

        // 11. Apply safety override before returning insufficient evidence.
        // A shutdown condition must never be averaged away.

        var safetyOverride = equipmentHealth.ShutdownRequired;

        if (effectiveWeightTotal <= 0 && !safetyOverride)
        {
            return BuildInsufficientEvidenceResponse(
                componentTrust,
                contributions,
                factors,
                availableComponents,
                componentsIncludedInFusion,
                evidenceQuality);
        }

        var calculatedRisk = effectiveWeightTotal > 0
            ? weightedRiskTotal / effectiveWeightTotal
            : 0.0;

        var trustScore = availableWeightTotal > 0
            ? (trustedWeightTotal / availableWeightTotal) * 100.0
            : 0.0;

        var finalRisk = safetyOverride
            ? 100.0
            : calculatedRisk;

        if (safetyOverride)
        {
            factors.Insert(
                0,
                "Emergency shutdown condition identified by equipment health assessment.");
        }

        // 12. Determine initial risk classification.

        var calculatedRiskLevel = safetyOverride
            ? "Critical"
            : DetermineRiskLevel(finalRisk);

        // 13. Apply equipment health classification floor.
        // This does not modify the numerical risk score.

        var minimumRiskLevel = equipmentHealthAvailable
            ? DetermineHealthRiskFloor(equipmentHealth.Status)
            : "Low";

        var riskLevel = ApplyRiskClassificationFloor(
            calculatedRiskLevel,
            minimumRiskLevel);

        var classificationFloorApplied =
            RiskLevelRank(riskLevel) >
            RiskLevelRank(calculatedRiskLevel);

        if (classificationFloorApplied)
        {
            factors.Add(
                $"Risk classification floor applied: equipment health status " +
                $"'{equipmentHealth.Status}' requires a minimum risk level of " +
                $"{minimumRiskLevel}. The numerical risk score remains unchanged.");
        }

        // 14. Determine evidence completeness.

        var allOperationalEvidenceAvailable =
            maintenanceVerified && alertVerified;

        var assessmentStatus =
            allOperationalEvidenceAvailable
                ? "Limited"
                : "InsufficientEvidence";

        var explanation = BuildExplanation(
            riskLevel,
            finalRisk,
            trustScore,
            safetyOverride,
            assessmentStatus,
            classificationFloorApplied,
            calculatedRiskLevel,
            minimumRiskLevel,
            availableComponents,
            componentCoverage,
            componentsIncludedInFusion,
            fusionInclusionRate);

        // 15. Return unified assessment.

        return new OverallRiskResponse
        {
            Level = riskLevel,
            Score = Math.Round(finalRisk, 2),
            TrustScore = Math.Round(trustScore, 2),

            AvailableComponents = availableComponents,
            TotalComponents = TotalComponents,
            ComponentCoverage = componentCoverage,

            ComponentsIncludedInFusion =
                componentsIncludedInFusion,

            FusionInclusionRate = fusionInclusionRate,

            AssessmentStatus = assessmentStatus,
            SafetyOverrideApplied = safetyOverride,
            ContributingFactors = factors,
            ComponentContributions = contributions,
            ComponentTrust = componentTrust,
            Explanation = explanation,

            EvidenceQuality = evidenceQuality,
            SuccessfullyExecutedComponents =
                successfullyExecutedComponents,
            ExecutionSuccessRate = executionSuccessRate,
            ValidatedComponents = validatedComponents,
            ValidationRate = validationRate
        };
    }

    // 16. Build component-level evidence quality.

    private static List<ComponentEvidenceResponse> BuildEvidenceQuality(
        bool equipmentHealthExecutedSuccessfully,
        bool predictiveMaintenanceExecutedSuccessfully,
        bool failurePredictionAvailable,
        bool anomalyDetectionAvailable,
        bool remainingUsefulLifeAvailable,
        bool maintenanceVerified,
        bool alertVerified,
        List<RiskContributionResponse> contributions)
    {
        bool IsIncluded(string component)
        {
            return contributions.Any(item =>
                item.Component == component &&
                item.IncludedInFusion);
        }

        return new List<ComponentEvidenceResponse>
        {
            new()
            {
                Component = "EquipmentHealth",
                Available = equipmentHealthExecutedSuccessfully,
                ExecutedSuccessfully = equipmentHealthExecutedSuccessfully,
                Validated = false,
                TrustLevel = equipmentHealthExecutedSuccessfully
                    ? "Limited"
                    : "Unavailable",
                IncludedInFusion = IsIncluded("EquipmentHealth"),
                Explanation = equipmentHealthExecutedSuccessfully
                    ? "Health assessment executed successfully. Its scoring " +
                      "thresholds have not been independently validated."
                    : "Health assessment execution was unsuccessful."
            },

            new()
            {
                Component = "FailurePrediction",
                Available = failurePredictionAvailable,
                ExecutedSuccessfully =
                    predictiveMaintenanceExecutedSuccessfully &&
                    failurePredictionAvailable,
                Validated = false,
                TrustLevel = failurePredictionAvailable
                    ? "Untrusted"
                    : "Unavailable",
                IncludedInFusion = IsIncluded("FailurePrediction"),
                Explanation = failurePredictionAvailable
                    ? "A usable prediction result was returned by the " +
                      "predictive-maintenance endpoint. Independent model " +
                      "validation and calibration are pending."
                    : "No usable failure prediction result is available."
            },

            new()
            {
                Component = "AnomalyDetection",
                Available = anomalyDetectionAvailable,

                // This indicates a usable result from the aggregate endpoint,
                // not independently confirmed execution of the anomaly model.
                ExecutedSuccessfully =
                    predictiveMaintenanceExecutedSuccessfully &&
                    anomalyDetectionAvailable,

                Validated = false,
                TrustLevel = anomalyDetectionAvailable
                    ? "Untrusted"
                    : "Unavailable",
                IncludedInFusion = IsIncluded("AnomalyDetection"),
                Explanation = anomalyDetectionAvailable
                    ? "An anomaly result was returned through the aggregate " +
                      "predictive-maintenance endpoint. Independent execution " +
                      "and validation evidence are not available."
                    : "No usable anomaly detection result is available."
            },

            new()
            {
                Component = "RemainingUsefulLife",
                Available = remainingUsefulLifeAvailable,

                // This indicates a usable result from the aggregate endpoint,
                // not independently confirmed execution of the RUL model.
                ExecutedSuccessfully =
                    predictiveMaintenanceExecutedSuccessfully &&
                    remainingUsefulLifeAvailable,

                Validated = false,
                TrustLevel = remainingUsefulLifeAvailable
                    ? "Untrusted"
                    : "Unavailable",
                IncludedInFusion = IsIncluded("RemainingUsefulLife"),
                Explanation = remainingUsefulLifeAvailable
                    ? "An RUL result was returned through the aggregate " +
                      "predictive-maintenance endpoint. Independent execution " +
                      "and validation evidence are not available."
                    : "No usable RUL result is available."
            },

            new()
            {
                Component = "MaintenanceStatus",
                Available = maintenanceVerified,
                ExecutedSuccessfully = maintenanceVerified,
                Validated = false,
                TrustLevel = maintenanceVerified
                    ? "Trusted"
                    : "Unavailable",
                IncludedInFusion = IsIncluded("MaintenanceStatus"),
                Explanation = maintenanceVerified
                    ? "Maintenance status was retrieved and marked verified " +
                      "by the data source. Independent source auditing is pending."
                    : "Maintenance status is unavailable or not verified."
            },

            new()
            {
                Component = "AlertStatus",
                Available = alertVerified,
                ExecutedSuccessfully = alertVerified,
                Validated = false,
                TrustLevel = alertVerified
                    ? "Trusted"
                    : "Unavailable",
                IncludedInFusion = IsIncluded("AlertStatus"),
                Explanation = alertVerified
                    ? "Alert status was retrieved and marked verified " +
                      "by the data source. Independent source auditing is pending."
                    : "Alert status is unavailable or not verified."
            }
        };
    }

    // 17. Availability helpers.

    private static bool IsAnomalyDetectionAvailable(
        AnomalyPredictionResponse? anomaly)
    {
        return anomaly != null &&
               (anomaly.Score.HasValue ||
                !string.IsNullOrWhiteSpace(anomaly.Severity));
    }

    // A rule-based RUL result with no triggered threshold
    // still counts as an available assessment.
    private static bool IsRemainingUsefulLifeAvailable(
        RemainingUsefulLifeResponse? rul)
    {
        return rul != null &&
               (!string.IsNullOrWhiteSpace(rul.EstimationMethod) ||
                !string.IsNullOrWhiteSpace(rul.ValidationStatus));
    }

    private static double CalculateCoverage(
        int availableComponents,
        int totalComponents)
    {
        if (totalComponents <= 0)
        {
            return 0;
        }

        return Math.Round(
            availableComponents / (double)totalComponents * 100.0,
            2);
    }

    private static void ValidateHealthScore(double score)
    {
        if (!double.IsFinite(score) || score < 0 || score > 100)
        {
            throw new ArgumentOutOfRangeException(
                nameof(score),
                "Equipment health score must be between 0 and 100.");
        }
    }

    private static bool IsValidProbability(double probability)
    {
        return double.IsFinite(probability) &&
               probability >= 0 &&
               probability <= 1;
    }

    // 18. Risk classification helpers.

    private static string DetermineRiskLevel(double score)
    {
        if (score >= 60)
            return "Critical";

        if (score >= 40)
            return "High";

        if (score >= 20)
            return "Moderate";

        return "Low";
    }

    private static string DetermineHealthRiskFloor(
        string? healthStatus)
    {
        return healthStatus?.Trim().ToLowerInvariant() switch
        {
            "critical" => "Critical",
            "degraded" => "Moderate",
            "warning" => "Moderate",
            _ => "Low"
        };
    }

    private static string ApplyRiskClassificationFloor(
        string calculatedLevel,
        string minimumLevel)
    {
        return RiskLevelRank(minimumLevel) >
               RiskLevelRank(calculatedLevel)
            ? minimumLevel
            : calculatedLevel;
    }

    private static int RiskLevelRank(string level)
    {
        return level switch
        {
            "Low" => 1,
            "Moderate" => 2,
            "High" => 3,
            "Critical" => 4,
            _ => 0
        };
    }

    // 19. Explanation builder.

    private static string BuildExplanation(
        string riskLevel,
        double riskScore,
        double trustScore,
        bool safetyOverride,
        string assessmentStatus,
        bool classificationFloorApplied,
        string calculatedRiskLevel,
        string minimumRiskLevel,
        int availableComponents,
        double componentCoverage,
        int componentsIncludedInFusion,
        double fusionInclusionRate)
    {
        if (safetyOverride)
        {
            return
                "Critical risk classification applied through a safety " +
                "override. The equipment health assessment requires " +
                "emergency shutdown. Lower-risk AI predictions cannot " +
                "override this condition. " +
                $"Component coverage: {availableComponents}/{TotalComponents} " +
                $"({componentCoverage:F2}%). Components included in fusion: " +
                $"{componentsIncludedInFusion}/{TotalComponents} " +
                $"({fusionInclusionRate:F2}%).";
        }

        var explanation =
            $"The calculated operational risk is {calculatedRiskLevel} " +
            $"({riskScore:F2}/100). The final risk classification is " +
            $"{riskLevel}. The evidence trust score is " +
            $"{trustScore:F2}/100. Assessment status: {assessmentStatus}. " +
            $"Component coverage: {availableComponents}/{TotalComponents} " +
            $"({componentCoverage:F2}%). Components included in numerical " +
            $"fusion: {componentsIncludedInFusion}/{TotalComponents} " +
            $"({fusionInclusionRate:F2}%). ";

        if (classificationFloorApplied)
        {
            explanation +=
                $"A health-based classification floor of {minimumRiskLevel} " +
                "was applied because of the equipment health status. " +
                "The numerical risk score was not changed. ";
        }

        explanation +=
            "Failure prediction, anomaly detection and RUL are excluded " +
            "from numerical fusion pending model validation. The risk " +
            "score is a provisional operational indicator, not a " +
            "calibrated probability of equipment failure.";

        return explanation;
    }

    // 20. Insufficient evidence response.

    private static OverallRiskResponse BuildInsufficientEvidenceResponse(
        ComponentTrustResponse componentTrust,
        List<RiskContributionResponse> contributions,
        List<string> factors,
        int availableComponents,
        int componentsIncludedInFusion,
        List<ComponentEvidenceResponse> evidenceQuality)
    {
        var componentCoverage = CalculateCoverage(
            availableComponents,
            TotalComponents);

        var fusionInclusionRate = CalculateCoverage(
            componentsIncludedInFusion,
            TotalComponents);

        var successfullyExecutedComponents =
            evidenceQuality.Count(item => item.ExecutedSuccessfully);

        var validatedComponents =
            evidenceQuality.Count(item => item.Validated);

        return new OverallRiskResponse
        {
            Level = "NotEvaluated",
            Score = null,
            TrustScore = null,

            AvailableComponents = availableComponents,
            TotalComponents = TotalComponents,
            ComponentCoverage = componentCoverage,

            ComponentsIncludedInFusion =
                componentsIncludedInFusion,

            FusionInclusionRate = fusionInclusionRate,

            AssessmentStatus = "InsufficientEvidence",
            SafetyOverrideApplied = false,
            ContributingFactors = factors,
            ComponentContributions = contributions,
            ComponentTrust = componentTrust,

            EvidenceQuality = evidenceQuality,
            SuccessfullyExecutedComponents =
                successfullyExecutedComponents,

            ExecutionSuccessRate = CalculateCoverage(
                successfullyExecutedComponents,
                TotalComponents),

            ValidatedComponents = validatedComponents,

            ValidationRate = CalculateCoverage(
                validatedComponents,
                TotalComponents),

            Explanation =
                "A unified risk score could not be calculated because " +
                "there is insufficient eligible evidence. " +
                $"Component coverage: {availableComponents}/{TotalComponents} " +
                $"({componentCoverage:F2}%). Components included in numerical " +
                $"fusion: {componentsIncludedInFusion}/{TotalComponents} " +
                $"({fusionInclusionRate:F2}%)."
        };
    }
}
