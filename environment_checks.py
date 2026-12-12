
import pandas as pd

ENVIRONMENT_LIMITS = {
    "temperature": {"min": 2, "max": 25},
    "humidity": {"min": 30, "max": 90},
    "vibration": {"min": 0, "max": 3}
}


def add_environmental_alerts(df):
    df = df.copy()

    for column, limits in ENVIRONMENT_LIMITS.items():
        below_limit = df[column] < limits["min"]
        above_limit = df[column] > limits["max"]

        df[f"{column}_alert"] = below_limit | above_limit

    return df


def classify_alert_severity(df, alert_columns=None):
    df = df.copy()

    if alert_columns is None:
        alert_columns = [
            "temperature_alert",
            "humidity_alert",
            "vibration_alert"
        ]

    missing_columns = [
        column for column in alert_columns
        if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing alert columns: {missing_columns}"
        )

    df["alert_count"] = (
    df[alert_columns]
    .astype("boolean")
    .fillna(False)
    .astype(bool)
    .sum(axis=1)
)

    df["alert_severity"] = "Low"

    df.loc[df["alert_count"] >= 1, "alert_severity"] = "Medium"
    df.loc[df["alert_count"] >= 2, "alert_severity"] = "High"

    return df


def add_environmental_excess(df):
    df = df.copy()

    df["temperature_excess_c"] = (
        df["temperature_c"] - df["threshold_temp_c"]
    ).clip(lower=0).round(1)

    df["humidity_excess_pct"] = (
        df["humidity_pct"] - df["humidity_threshold_pct"]
    ).clip(lower=0).round(1)

    return df
