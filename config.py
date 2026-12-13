
from pathlib import Path

# Project directories
BASE_DIR = Path(__file__).resolve().parent
RAW_DIR = BASE_DIR / "data" / "raw"
PROCESSED_DIR = BASE_DIR / "data" / "processed"
SURVEY_FILE = BASE_DIR / "data" / "survey" / "survey_responses.csv"

# Raw dataset archives (only needed to rebuild the processed data)
HOUSEHOLD_ZIP = RAW_DIR / "rewdp_dataset.zip"
WEATHER_ZIP = RAW_DIR / "weather_dataset.zip"

# Supported cities
CITIES = [
    "Islamabad",
    "Lahore",
    "Karachi",
    "Multan",
    "Peshawar"
]

# Electricity distribution companies
PROVIDERS = {
    "Islamabad": "IESCO",
    "Lahore": "LESCO",
    "Karachi": "K-Electric",
    "Multan": "MEPCO",
    "Peshawar": "PESCO"
}

# Supported solar system capacities (kW)
SOLAR_SYSTEM_SIZES = [3, 5, 10]

# Estimated installation costs (PKR)
INSTALLATION_COSTS = {
    3: 425000,
    5: 750000,
    10: 1125000
}

# Household usage patterns
USAGE_PATTERNS = ["Typical", "Daytime", "Nighttime"]

# Hours counted as daytime (06:00 to 17:59)
DAYTIME_HOURS = range(6, 18)

# Simplified modelling assumptions
PERFORMANCE_FACTOR = 0.80
DEFAULT_ELECTRICITY_RATE = 40.0
DEFAULT_EXPORT_RATE = 0.0

# Standard reference irradiance (W/m²)
REFERENCE_IRRADIANCE = 1000

# Common 12-month reference period for all cities
REFERENCE_START = "2023-11-01"
REFERENCE_END = "2024-11-01"

# A household must have at least this share of hourly
# readings in every month to be used in the profiles
MIN_MONTHLY_COVERAGE = 0.90

# Minimum required readings for a complete hour
MIN_READINGS_PER_HOUR = 60
