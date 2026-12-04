
import pandas as pd

from environment_checks import (
    add_environmental_alerts,
    classify_alert_severity
)


def test_no_alerts():
    df = pd.DataFrame({
        "temperature": [20],
        "humidity": [50],
        "vibration": [1]
    })

    result = classify_alert_severity(add_environmental_alerts(df))

    assert result.iloc[0]["alert_count"] == 0
    assert result.iloc[0]["alert_severity"] == "Low"


def test_single_alert():
    df = pd.DataFrame({
        "temperature": [30],
        "humidity": [50],
        "vibration": [1]
    })

    result = classify_alert_severity(add_environmental_alerts(df))

    assert result.iloc[0]["alert_count"] == 1
    assert result.iloc[0]["alert_severity"] == "Medium"


def test_multiple_alerts():
    df = pd.DataFrame({
        "temperature": [30],
        "humidity": [95],
        "vibration": [1]
    })

    result = classify_alert_severity(add_environmental_alerts(df))

    assert result.iloc[0]["alert_count"] == 2
    assert result.iloc[0]["alert_severity"] == "High"

