
from pathlib import Path

# Project directories
BASE_DIR = Path(__file__).resolve().parent
RAW_DIR = BASE_DIR / "data" / "raw"
PROCESSED_DIR = BASE_DIR / "data" / "processed"

# Dataset paths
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

# Electricity providers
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

# Simplified modelling assumptions
PERFORMANCE_FACTOR = 0.80
DEFAULT_ELECTRICITY_RATE = 40.0

# Standard reference irradiance (W/m²)
REFERENCE_IRRADIANCE = 1000

# Dataset modelling assumptions
TIMEZONE = "Asia/Karachi"
SOLAR_RADIATION_UNIT = "W/m2"

# Recording intervals
HOUSEHOLD_INTERVAL_MINUTES = 1
WEATHER_INTERVAL_HOURS = 1

# Minimum required readings for a complete hour
MIN_READINGS_PER_HOUR = 60