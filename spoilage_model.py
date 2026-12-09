
import pandas as pd
from pathlib import Path

from environment_checks import (
    ENVIRONMENT_LIMITS,
    add_environmental_alerts
)

BASE_DIR = Path(__file__).resolve().parent
CSV_FILE = BASE_DIR / "sensor_data.csv"

REQUIRED_COLUMNS = [
    "container_id",
    "commodity",
    "timestamp",
    "temperature",
    "humidity",
    "vibration"
]

NUMERIC_COLUMNS = ["temperature", "humidity", "vibration"]


def analyze_sensor_data():
    if not CSV_FILE.exists():
        print("Sensor data not found. Run the simulator first.")
        return

    try:
        df = pd.read_csv(CSV_FILE)
    except (pd.errors.ParserError, OSError) as error:
        print("Unable to read sensor data:", error)
        return

    if df.empty:
        print("The sensor data file is empty.")
        return

    missing_columns = [
        col for col in REQUIRED_COLUMNS if col not in df.columns
    ]

    if missing_columns:
        print("Missing required columns:", missing_columns)
        return

    print("\n--- Sensor Data Validation ---")

    df["timestamp"] = pd.to_datetime(
        df["timestamp"], errors="coerce", utc=True
    )

    for column in NUMERIC_COLUMNS:
        df[column] = pd.to_numeric(df[column], errors="coerce")

    print("\n--- Missing Values Before Handling ---")
    print(df[REQUIRED_COLUMNS].isnull().sum())

    initial_rows = len(df)

    df = df.dropna(
        subset=["container_id", "commodity", "timestamp"]
    )

    removed_records = initial_rows - len(df)

    
