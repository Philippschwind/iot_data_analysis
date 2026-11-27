import os
from pathlib import Path

from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parents[1]

load_dotenv(BASE_DIR / ".env", override=False)


# API configuration
API_BASE_URL = os.getenv(
    "API_BASE_URL",
    "http://localhost:8000"
)

API_TIMEOUT = float(
    os.getenv("API_TIMEOUT", "5")
)


# Live monitoring settings
DEFAULT_TIME_WINDOW = 60
DEFAULT_REFRESH_INTERVAL = 2

# Data retrieval settings
MAX_READINGS = 10000
FETCH_OVERLAP_SECONDS = 5

# Device status
DEVICE_TIMEOUT_SECONDS = 10