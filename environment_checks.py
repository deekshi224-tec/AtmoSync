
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


def classify_alert_severity(df):
    df = df.copy()

    alert_columns = [
        "temperature_alert",
        "humidity_alert",
        "vibration_alert"
    ]

    df["alert_count"] = df[alert_columns].sum(axis=1)

    df["alert_severity"] = "Low"

    df.loc[df["alert_count"] >= 1, "alert_severity"] = "Medium"
    df.loc[df["alert_count"] >= 2, "alert_severity"] = "High"

    return df

