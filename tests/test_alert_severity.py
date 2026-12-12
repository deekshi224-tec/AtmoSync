
import pandas as pd

from environment_checks import (
    add_environmental_alerts,
    add_environmental_excess,
    classify_alert_severity,
)


def test_no_alerts():
    df = pd.DataFrame({
        "temperature": [20],
        "humidity": [50],
        "vibration": [1],
    })

    result = classify_alert_severity(add_environmental_alerts(df))

    assert result.iloc[0]["alert_count"] == 0
    assert result.iloc[0]["alert_severity"] == "Low"


def test_single_alert():
    df = pd.DataFrame({
        "temperature": [30],
        "humidity": [50],
        "vibration": [1],
    })

    result = classify_alert_severity(add_environmental_alerts(df))

    assert result.iloc[0]["alert_count"] == 1
    assert result.iloc[0]["alert_severity"] == "Medium"


def test_multiple_alerts():
    df = pd.DataFrame({
        "temperature": [30],
        "humidity": [95],
        "vibration": [1],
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


def test_values_at_exact_environmental_limits():
    df = pd.DataFrame({
        "temperature": [2, 25],
        "humidity": [30, 90],
        "vibration": [0, 3],
    })

    result = add_environmental_alerts(df)

    assert result["temperature_alert"].tolist() == [False, False]
    assert result["humidity_alert"].tolist() == [False, False]
    assert result["vibration_alert"].tolist() == [False, False]


def test_values_below_environmental_limits():
    df = pd.DataFrame({
        "temperature": [1],
        "humidity": [20],
        "vibration": [-1],
    })

    result = add_environmental_alerts(df)

    assert result.iloc[0]["temperature_alert"]
    assert result.iloc[0]["humidity_alert"]
    assert result.iloc[0]["vibration_alert"]


def test_severity_classification_for_multiple_rows():
    df = pd.DataFrame({
        "temperature": [20, 30, 30, 20],
        "humidity": [50, 50, 95, 50],
        "vibration": [1, 1, 1, 4],
    })

    result = classify_alert_severity(add_environmental_alerts(df))

    assert result["alert_count"].tolist() == [0, 1, 2, 1]
    assert result["alert_severity"].tolist() == [
        "Low", "Medium", "High", "Medium",
    ]


def test_environmental_alerts_preserve_original_dataframe():
    df = pd.DataFrame({
        "temperature": [30],
        "humidity": [50],
        "vibration": [1],
    })

    original_columns = df.columns.tolist()

    result = add_environmental_alerts(df)

    assert df.columns.tolist() == original_columns
    assert "temperature_alert" not in df.columns
    assert "temperature_alert" in result.columns


def test_custom_alert_columns():
    df = pd.DataFrame({
        "temperature_alert": [True, False, True],
        "humidity_alert": [False, True, True],
    })

    result = classify_alert_severity(
        df,
        alert_columns=["temperature_alert", "humidity_alert"],
    )

    assert result["alert_count"].tolist() == [1, 1, 2]
    assert result["alert_severity"].tolist() == [
        "Medium", "Medium", "High",
    ]


def test_missing_alert_columns():
    df = pd.DataFrame({
        "temperature_alert": [True],
    })

    try:
        classify_alert_severity(
            df,
            alert_columns=["temperature_alert", "humidity_alert"],
        )
        assert False, "Expected ValueError"
    except ValueError as error:
        assert "humidity_alert" in str(error)


def test_dashboard_severity_no_alerts():
    df = pd.DataFrame({
        "temperature_alert": [False],
        "humidity_alert": [False],
    })

    result = classify_alert_severity(
        df,
        alert_columns=["temperature_alert", "humidity_alert"],
    )

    assert result.iloc[0]["alert_count"] == 0
    assert result.iloc[0]["alert_severity"] == "Low"


def test_dashboard_severity_single_alert():
    df = pd.DataFrame({
        "temperature_alert": [True],
        "humidity_alert": [False],
    })

    result = classify_alert_severity(
        df,
        alert_columns=["temperature_alert", "humidity_alert"],
    )

    assert result.iloc[0]["alert_count"] == 1
    assert result.iloc[0]["alert_severity"] == "Medium"


def test_dashboard_severity_both_alerts():
    df = pd.DataFrame({
        "temperature_alert": [True],
        "humidity_alert": [True],
    })

    result = classify_alert_severity(
        df,
        alert_columns=["temperature_alert", "humidity_alert"],
    )

    assert result.iloc[0]["alert_count"] == 2
    assert result.iloc[0]["alert_severity"] == "High"
def test_missing_environmental_columns():
    df = pd.DataFrame({
        "temperature": [20],
        "humidity": [50],
    })

    try:
        add_environmental_alerts(df)
        assert False, "Expected KeyError"
    except KeyError as error:
        assert "vibration" in str(error)


def test_missing_alert_values_are_handled():
    df = pd.DataFrame({
        "temperature_alert": [True, False],
        "humidity_alert": [None, None],
    })

    result = classify_alert_severity(
        df,
        alert_columns=["temperature_alert", "humidity_alert"],
    )

    assert result["alert_count"].tolist() == [1, 0]
    assert result["alert_severity"].tolist() == ["Medium", "Low"]


def test_empty_dataframe():
    df = pd.DataFrame({
        "temperature_alert": pd.Series(dtype=bool),
        "humidity_alert": pd.Series(dtype=bool),
    })

    result = classify_alert_severity(
        df,
        alert_columns=["temperature_alert", "humidity_alert"],
    )

    assert result.empty
    assert "alert_count" in result.columns
    assert "alert_severity" in result.columns