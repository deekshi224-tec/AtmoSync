
import random
import json
import time
import csv
from pathlib import Path
from datetime import datetime, timezone

CONTAINERS = ["ATMO-001", "ATMO-002", "ATMO-003"]

# Find the project's root directory
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
CSV_FILE = DATA_DIR / "sensor_data.csv"

FIELDNAMES = [
    "container_id",
    "commodity",
    "timestamp",
    "temperature",
    "humidity",
    "vibration"
]


