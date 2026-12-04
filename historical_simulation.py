
import zipfile
import pandas as pd
import numpy as np
from math import isfinite

from config import (
    CITIES,
    WEATHER_ZIP,
    SOLAR_SYSTEM_SIZES,
    PERFORMANCE_FACTOR,
    REFERENCE_IRRADIANCE
)

from consumption_profiles import create_consumption_profile
from data_processing import process_weather
from financial_calculations import calculate_finances


def simulate_household(
    city,
    monthly_consumption,
    usage_pattern,
    electricity_rate,
    system_size
):

    # Validate user inputs
    if city not in CITIES:
        raise ValueError("Unsupported city.")

    if not isfinite(monthly_consumption) or monthly_consumption <= 0:
        raise ValueError("Monthly consumption must be positive.")

    if not isfinite(electricity_rate) or electricity_rate <= 0:
        raise ValueError("Electricity rate must be positive.")

    if system_size not in SOLAR_SYSTEM_SIZES:
        raise ValueError("Unsupported solar system size.")

    # Create household consumption profile
    profile = create_consumption_profile(
        city,
        usage_pattern
    )

    # Load historical weather data
    with zipfile.ZipFile(WEATHER_ZIP) as archive:
        df = process_weather(city, archive)

    # Select a common 12-month simulation period
    start = pd.Timestamp("2023-11-01")
    end = pd.Timestamp("2024-11-01")

    df = df[
        (df["datetime"] >= start)
        & (df["datetime"] < end)
    ].copy()

    expected_hours = pd.date_range(
        start=start,
        end=end,
        freq="h",
        inclusive="left"
    )

    # Ensure the complete weather period is available
    if not pd.DatetimeIndex(
        df["datetime"]
    ).equals(expected_hours):
        raise ValueError(
            f"Incomplete weather data for {city}"
        )

    # Extract month and hour information
    df["hour"] = df["datetime"].dt.hour

    df["month"] = (
        df["datetime"].dt.to_period("M")
    )

    df["days_in_month"] = (
        df["datetime"].dt.days_in_month
    )

    # Distribute monthly consumption across days
    # and then across individual hours
    df["consumption_kwh"] = (
        monthly_consumption
        / df["days_in_month"]
        * df["hour"].map(profile)
    )

    # Estimate hourly solar generation
    df["solar_generation"] = (
        system_size
        * df["solar_radiation"]
        / REFERENCE_IRRADIANCE
        * PERFORMANCE_FACTOR
    )

    # Calculate hourly energy balance
    df["direct_solar_use"] = np.minimum(
        df["consumption_kwh"],
        df["solar_generation"]
    )

    df["grid_imports"] = np.maximum(
        0,
        df["consumption_kwh"]
        - df["solar_generation"]
    )

    df["excess_solar"] = np.maximum(
        0,
        df["solar_generation"]
        - df["consumption_kwh"]
    )

    # Aggregate monthly energy results
    energy_columns = [
        "consumption_kwh",
        "solar_generation",
        "direct_solar_use",
        "grid_imports",
        "excess_solar"
    ]

    monthly = (
        df.groupby("month")[energy_columns]
        .sum()
        .reset_index()
    )

    monthly["month"] = monthly["month"].astype(str)

    # Calculate monthly electricity costs
    monthly["cost_without_solar"] = (
        monthly["consumption_kwh"]
        * electricity_rate
    )

    monthly["cost_with_solar"] = (
        monthly["grid_imports"]
        * electricity_rate
    )

    monthly["monthly_savings"] = (
        monthly["cost_without_solar"]
        - monthly["cost_with_solar"]
    )

    # Calculate annual and average monthly results
    annual = monthly[energy_columns].sum()
    average_monthly = monthly[energy_columns].mean()

    # Connect to the financial calculation module
    finances = calculate_finances(
        consumption=float(
            average_monthly["consumption_kwh"]
        ),
        grid_imports=float(
            average_monthly["grid_imports"]
        ),
        electricity_rate=electricity_rate,
        system_size=system_size
    )

    # Prepare typical hourly chart data
    hourly = (
        df.groupby("hour")[energy_columns]
        .mean()
        .reset_index()
    )

    return {
        "city": city,
        "usage_pattern": usage_pattern,
        "system_size": system_size,
        "monthly_energy": average_monthly.to_dict(),
        "annual_energy": annual.to_dict(),
        "finances": finances,
        "monthly_data": monthly,
        "hourly_data": hourly
    }


def compare_system_sizes(
    city,
    monthly_consumption,
    usage_pattern,
    electricity_rate
):

    comparisons = []

    for size in SOLAR_SYSTEM_SIZES:

        result = simulate_household(
            city,
            monthly_consumption,
            usage_pattern,
            electricity_rate,
            size
        )

        comparisons.append({
            "system_size_kw": size,
            "monthly_generation_kwh": round(
                result["monthly_energy"]["solar_generation"],
                2
            ),
            "monthly_grid_imports_kwh": round(
                result["monthly_energy"]["grid_imports"],
                2
            ),
            "monthly_savings": result["finances"][
                "monthly_savings"
            ],
            "annual_savings": result["finances"][
                "annual_savings"
            ],
            "installation_cost": result["finances"][
                "installation_cost"
            ],
            "payback_period": result["finances"][
                "payback_period"
            ]
        })

    return pd.DataFrame(comparisons)


if __name__ == "__main__":

    results = simulate_household(
        city="Islamabad",
        monthly_consumption=500,
        usage_pattern="Balanced",
        electricity_rate=40,
        system_size=5
    )

    print("\nMONTHLY ENERGY ESTIMATES")

    for key, value in results["monthly_energy"].items():
        print(key, ":", round(value, 2))

    print("\nFINANCIAL ESTIMATES")

    for key, value in results["finances"].items():
        print(key, ":", value)

    print("\nSOLAR SYSTEM COMPARISON")

    comparison = compare_system_sizes(
        "Islamabad",
        500,
        "Balanced",
        40
    )

    print(comparison.to_string(index=False))
