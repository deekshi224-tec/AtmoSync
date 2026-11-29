
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[2])
)

from environment_checks import add_environmental_alerts


def test_normal_readings_have_no_alerts():
    df = pd.DataFrame({
        "temperature": [10],
        "humidity": [60],
        "vibration": [1]
    })

    result = add_environmental_alerts(df)

    assert not result["temperature_alert"].iloc[0]
    assert not result["humidity_alert"].iloc[0]
    assert not result["vibration_alert"].iloc[0]


def test_high_temperature_triggers_alert():
    df = pd.DataFrame({
        "temperature": [30],
        "humidity": [60],
        "vibration": [1]
    })

    result = add_environmental_alerts(df)

    assert result["temperature_alert"].iloc[0]


def test_low_humidity_triggers_alert():
    df = pd.DataFrame({
        "temperature": [10],
        "humidity": [20],
        "vibration": [1]
    })

    result = add_environmental_alerts(df)

    assert result["humidity_alert"].iloc[0]


def test_high_vibration_triggers_alert():
    df = pd.DataFrame({
        "temperature": [10],
        "humidity": [60],
        "vibration": [4]
    })

    result = add_environmental_alerts(df)

    assert result["vibration_alert"].iloc[0]


def test_original_dataframe_is_not_modified():
    df = pd.DataFrame({
        "temperature": [30],
        "humidity": [60],
        "vibration": [1]
    })

    original_columns = list(df.columns)

    add_environmental_alerts(df)

    assert list(df.columns) == original_columns
