
import numpy as np
import pandas as pd

from app.schemas.prediction_request import PredictionRequest


# ==========================================================
# EXISTING API PREDICTION FEATURES
# Preserved for backward compatibility.
# ==========================================================

FEATURE_NAMES = [
    "temperature",
    "vibration",
    "pressure",
    "rpm",
]


# ==========================================================
# ORIGINAL SENSOR FEATURES
# ==========================================================

SENSOR_COLUMNS = [
    "bearing_temperature",
    "motor_temperature",
    "vibration",
    "pressure",
    "flow",
    "rpm",
    "humidity",
    "motor_current",
    "energy_consumption",
    "ambient_temperature",
    "suction_pressure",
]


# ==========================================================
# ROLLING WINDOW DEFINITIONS
# Five-minute sampling interval.
# ==========================================================

ONE_HOUR_WINDOW = 12
THREE_HOUR_WINDOW = 36

# Experiment B: require at least 75% of each window.
PARTIAL_ONE_HOUR_MIN_PERIODS = 9
PARTIAL_THREE_HOUR_MIN_PERIODS = 27


# ==========================================================
# EXISTING API FEATURE BUILDER
# ==========================================================

def build_prediction_features(
    request: PredictionRequest,
) -> np.ndarray:
    """
    Existing API feature builder.

    Preserved to avoid breaking existing prediction endpoints.
    """

    return np.asarray(
        [[
            request.temperature,
            request.vibration,
            request.pressure,
            request.rpm,
        ]],
        dtype=float,
    )


# ==========================================================
# FEATURE ENGINEERING
# ==========================================================

class FeatureEngineering:

    @staticmethod
    def create_features(values):
        """
        Calculate basic statistical features from sensor values.

        Existing functionality preserved.
        """

        if values is None:
            return {}

        values_array = np.asarray(
            values,
            dtype=float,
        ).reshape(-1)

        values_array = values_array[
            np.isfinite(values_array)
        ]

        if values_array.size == 0:
            return {}

        return {
            "mean": round(
                float(values_array.mean()),
                4,
            ),
            "maximum": float(
                values_array.max()
            ),
            "minimum": float(
                values_array.min()
            ),
            "range": round(
                float(
                    values_array.max()
                    - values_array.min()
                ),
                4,
            ),
            "standard_deviation": round(
                float(values_array.std()),
                4,
            ),
        }

    
    @staticmethod
    def add_missingness_indicators(
        df: pd.DataFrame,
    ) -> pd.DataFrame:
        """
        Add one missingness indicator for every original
        sensor and engineered feature.

        0 = available
        1 = missing
        """

        df = df.copy()

        original_features = (
            SENSOR_COLUMNS
            + [
                f"{column}_{feature}"
                for column in SENSOR_COLUMNS
                for feature in [
                    "rolling_mean_1h",
                    "rolling_std_1h",
                    "rolling_mean_3h",
                    "change_1h",
                    "trend_3h",
                ]
            ]
        )

        missing_columns = [
            column
            for column in original_features
            if column not in df.columns
        ]

        if missing_columns:
            raise ValueError(
                "Cannot create missingness indicators. "
                f"Missing columns: {missing_columns}"
            )

        # Capture missingness before model imputation.
        df[original_features] = df[
            original_features
        ].replace([np.inf, -np.inf], np.nan)

        indicators = (
            df[original_features]
            .isna()
            .astype("int8")
            .rename(
                columns=lambda column:
                    f"{column}_is_missing"
            )
        )

        return pd.concat(
            [df, indicators],
            axis=1,
        )


    # ======================================================
    # HISTORICAL TIME-SERIES FEATURE ENGINEERING
    # ======================================================

    @staticmethod
    def create_time_series_features(
        df: pd.DataFrame,
        partial_windows: bool = False,
    ) -> pd.DataFrame:
        """
        Generate historical sensor features independently
        for each machine.

        Assumes telemetry is sampled every five minutes.

        Features generated for each sensor:

        1. rolling_mean_1h
        2. rolling_std_1h
        3. rolling_mean_3h
        4. change_1h
        5. trend_3h

        Experiment A:
            partial_windows=False
            Requires complete rolling windows:
                1 hour  = 12 observations
                3 hours = 36 observations

        Experiment B:
            partial_windows=True
            Requires at least 75% of observations:
                1 hour  = 9 observations
                3 hours = 27 observations

        All features use current and past observations only.
        No future observations are used.
        """

        # --------------------------------------------------
        # 1. Validate input columns
        # --------------------------------------------------

        if not isinstance(df, pd.DataFrame):
            raise TypeError(
                "Input must be a pandas DataFrame."
            )

        required_columns = [
            "machine_id",
            "timestamp",
            *SENSOR_COLUMNS,
        ]

        missing = [
            column
            for column in required_columns
            if column not in df.columns
        ]

        if missing:
            raise ValueError(
                "Missing columns for feature engineering: "
                f"{missing}"
            )

        # --------------------------------------------------
        # 2. Copy input data
        # --------------------------------------------------

        result = df.copy()

        # --------------------------------------------------
        # 3. Validate and convert timestamps
        # --------------------------------------------------

        result["timestamp"] = pd.to_datetime(
            result["timestamp"],
            errors="coerce",
        )

        if result["timestamp"].isna().any():
            raise ValueError(
                "Invalid timestamps found in telemetry data."
            )

        if result["machine_id"].isna().any():
            raise ValueError(
                "Missing machine_id values found in telemetry data."
            )

        # --------------------------------------------------
        # 4. Sort records chronologically per machine
        # --------------------------------------------------

        result = (
            result
            .sort_values(
                ["machine_id", "timestamp"]
            )
            .reset_index(drop=True)
        )

        # --------------------------------------------------
        # 5. Convert sensor columns to numeric
        # --------------------------------------------------

        for column in SENSOR_COLUMNS:
            result[column] = pd.to_numeric(
                result[column],
                errors="coerce",
            )

        # --------------------------------------------------
        # 6. Select rolling window requirements
        # --------------------------------------------------

        if partial_windows:

            one_hour_min_periods = (
                PARTIAL_ONE_HOUR_MIN_PERIODS
            )

            three_hour_min_periods = (
                PARTIAL_THREE_HOUR_MIN_PERIODS
            )

        else:

            one_hour_min_periods = (
                ONE_HOUR_WINDOW
            )

            three_hour_min_periods = (
                THREE_HOUR_WINDOW
            )

        # --------------------------------------------------
        # 7. Group telemetry by machine
        # --------------------------------------------------

        grouped = result.groupby(
            "machine_id",
            sort=False,
        )

        # --------------------------------------------------
        # 8. Generate features for each sensor
        # --------------------------------------------------

        for column in SENSOR_COLUMNS:

            sensor_group = grouped[column]

            # ----------------------------------------------
            # 8.1 One-hour rolling mean
            # ----------------------------------------------

            result[
                f"{column}_rolling_mean_1h"
            ] = sensor_group.transform(
                lambda series: series.rolling(
                    window=ONE_HOUR_WINDOW,
                    min_periods=one_hour_min_periods,
                ).mean()
            )

            # ----------------------------------------------
            # 8.2 One-hour rolling standard deviation
            # ----------------------------------------------

            result[
                f"{column}_rolling_std_1h"
            ] = sensor_group.transform(
                lambda series: series.rolling(
                    window=ONE_HOUR_WINDOW,
                    min_periods=one_hour_min_periods,
                ).std()
            )

            # ----------------------------------------------
            # 8.3 Three-hour rolling mean
            # ----------------------------------------------

            result[
                f"{column}_rolling_mean_3h"
            ] = sensor_group.transform(
                lambda series: series.rolling(
                    window=THREE_HOUR_WINDOW,
                    min_periods=three_hour_min_periods,
                ).mean()
            )

            # ----------------------------------------------
            # 8.4 Change compared with one hour earlier
            # ----------------------------------------------

            result[
                f"{column}_change_1h"
            ] = sensor_group.transform(
                lambda series: series.diff(
                    ONE_HOUR_WINDOW
                )
            )

            # ----------------------------------------------
            # 8.5 Average change over three hours
            # ----------------------------------------------

            result[
                f"{column}_trend_3h"
            ] = sensor_group.transform(
                lambda series: (
                    series.diff(
                        THREE_HOUR_WINDOW
                    ) / 3.0
                )
            )

        # --------------------------------------------------
        # 9. Return engineered dataset
        # --------------------------------------------------

        return result
