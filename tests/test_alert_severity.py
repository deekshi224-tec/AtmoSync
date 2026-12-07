
import pandas as pd

from environment_checks import (
    add_environmental_alerts,
    add_environmental_excess,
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


def test_environmental_excess_calculations():
    df = pd.DataFrame({
        "temperature_c": [30, 20],
        "threshold_temp_c": [25, 25],
        "humidity_pct": [95, 60],
        "humidity_threshold_pct": [90, 70],
    })

    result = add_environmental_excess(df)

    assert result["temperature_excess_c"].tolist() == [5.0, 0.0]
    assert result["humidity_excess_pct"].tolist() == [5.0, 0.0]

    assert "temperature_excess_c" not in df.columns
    assert "humidity_excess_pct" not in df.columns
