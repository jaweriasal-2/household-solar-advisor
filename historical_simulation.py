
from functools import lru_cache
from math import isfinite

import pandas as pd

from config import (
    CITIES,
    PROCESSED_DIR,
    SOLAR_SYSTEM_SIZES,
    REFERENCE_START,
    REFERENCE_END
)

from consumption_profiles import (
    create_consumption_profile,
    create_seasonal_shares
)
from simulation import (
    calculate_solar_generation,
    calculate_energy_balance
)
from financial_calculations import calculate_finances


def weather_file(city):
    return PROCESSED_DIR / f"{city.lower()}_weather.csv"


@lru_cache(maxsize=None)
def _read_weather(city):

    df = pd.read_csv(weather_file(city))

    df["datetime"] = pd.to_datetime(
        df["datetime"],
        format="mixed"
    )

    return df


def load_weather(city):
    """
    Cleaned hourly solar radiation for the common
    12-month reference period.
    """

    if city not in CITIES:
        raise ValueError("Unsupported city.")

    df = _read_weather(city)

    start = pd.Timestamp(REFERENCE_START)
    end = pd.Timestamp(REFERENCE_END)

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

    return df.reset_index(drop=True)


def simulate_household(
    city,
    monthly_consumption,
    usage_pattern,
    electricity_rate,
    system_size,
    export_rate=0.0,
    seasonal=True
):

    # Validate user inputs
    if city not in CITIES:
        raise ValueError("Unsupported city.")

    if not isfinite(monthly_consumption) or monthly_consumption <= 0:
        raise ValueError("Monthly consumption must be positive.")

    if not isfinite(electricity_rate) or electricity_rate <= 0:
        raise ValueError("Electricity rate must be positive.")

    if not isfinite(export_rate) or export_rate < 0:
        raise ValueError("Export rate cannot be negative.")

    if system_size not in SOLAR_SYSTEM_SIZES:
        raise ValueError("Unsupported solar system size.")

    # Create household consumption profile
    profile = create_consumption_profile(
        city,
        usage_pattern
    )

    # Load historical weather data
    df = load_weather(city)

    # Extract month and hour information
    df["hour"] = df["datetime"].dt.hour

    df["month"] = (
        df["datetime"].dt.to_period("M")
    )

    df["days_in_month"] = (
        df["datetime"].dt.days_in_month
    )

    # Energy used in each month. The user's figure is the
    # average month, so the annual total stays the same.
    if seasonal:
        shares = create_seasonal_shares(city)
        month_energy = (
            df["month"].map(shares)
            * monthly_consumption
            * 12
        )
    else:
        month_energy = monthly_consumption

    # Distribute monthly consumption across days
    # and then across individual hours
    df["consumption_kwh"] = (
        month_energy
        / df["days_in_month"]
        * df["hour"].map(profile)
    )

    # Estimate hourly solar generation
    df["solar_generation"] = calculate_solar_generation(
        df["solar_radiation"].to_numpy(),
        system_size
    )

    # Calculate hourly energy balance
    balance = calculate_energy_balance(
        df["consumption_kwh"].to_numpy(),
        df["solar_generation"].to_numpy()
    )

    df["direct_solar_use"] = balance["direct_solar_use"]
    df["grid_imports"] = balance["grid_imports"]
    df["excess_solar"] = balance["excess_solar"]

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

    monthly["export_income"] = (
        monthly["excess_solar"]
        * export_rate
    )

    monthly["cost_with_solar"] = (
        monthly["grid_imports"]
        * electricity_rate
        - monthly["export_income"]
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
        system_size=system_size,
        excess_solar=float(
            average_monthly["excess_solar"]
        ),
        export_rate=export_rate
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
    electricity_rate,
    export_rate=0.0,
    seasonal=True
):

    comparisons = []

    for size in SOLAR_SYSTEM_SIZES:

        result = simulate_household(
            city,
            monthly_consumption,
            usage_pattern,
            electricity_rate,
            size,
            export_rate=export_rate,
            seasonal=seasonal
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
            "monthly_excess_kwh": round(
                result["monthly_energy"]["excess_solar"],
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
        usage_pattern="Typical",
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
        "Typical",
        40
    )

    print(comparison.to_string(index=False))
