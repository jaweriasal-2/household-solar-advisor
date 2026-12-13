
from functools import lru_cache

import pandas as pd
import numpy as np

from config import (
    CITIES,
    PROCESSED_DIR,
    REFERENCE_START,
    REFERENCE_END,
    MIN_MONTHLY_COVERAGE,
    DAYTIME_HOURS,
    USAGE_PATTERNS
)


@lru_cache(maxsize=None)
def _read_city_data(city):

    if city not in CITIES:
        raise ValueError("Unsupported city.")

    filename = (
        PROCESSED_DIR /
        f"{city.lower()}_processed.csv"
    )

    df = pd.read_csv(filename)

    df["datetime"] = pd.to_datetime(
        df["datetime"],
        format="mixed"
    )

    df["hour"] = df["datetime"].dt.hour

    return df


def load_city_data(city):

    # Return a copy so callers cannot change the cached data
    return _read_city_data(city).copy()


def load_reference_data(city):
    """
    Return household data for the common reference period,
    keeping only households with at least 90% hourly
    coverage in every month of that period.
    """

    df = load_city_data(city)

    start = pd.Timestamp(REFERENCE_START)
    end = pd.Timestamp(REFERENCE_END)

    df = df[
        (df["datetime"] >= start)
        & (df["datetime"] < end)
    ].copy()

    expected_dates = pd.date_range(
        start=start,
        end=end,
        freq="h",
        inclusive="left"
    )

    expected_monthly = (
        pd.Series(1, index=expected_dates)
        .groupby(expected_dates.to_period("M"))
        .sum()
    )

    df["month"] = df["datetime"].dt.to_period("M")

    monthly_counts = (
        df.groupby(["household", "month"])["datetime"]
        .nunique()
        .unstack(fill_value=0)
        .reindex(
            columns=expected_monthly.index,
            fill_value=0
        )
    )

    monthly_coverage = monthly_counts.div(
        expected_monthly,
        axis=1
    )

    valid_households = monthly_coverage.index[
        (monthly_coverage >= MIN_MONTHLY_COVERAGE)
        .all(axis=1)
    ]

    # Keep only the households that passed the coverage check
    df = df[df["household"].isin(valid_households)]

    if df.empty:
        raise ValueError(
            f"No households with sufficient data for {city}."
        )

    return df


def household_hourly_profiles(df):
    """
    Normalised 24-hour profile for each household
    (each row sums to one).
    """

    profiles = (
        df.groupby(["household", "hour"])
        ["consumption_kwh"]
        .mean()
        .unstack()
        .reindex(columns=range(24))
        .dropna()
    )

    # Exclude households with zero total consumption
    totals = profiles.sum(axis=1)
    profiles = profiles[totals > 0]

    if profiles.empty:
        raise ValueError("No valid household profiles.")

    return profiles.div(profiles.sum(axis=1), axis=0)


def daytime_share(profile):

    hours = list(DAYTIME_HOURS)

    if isinstance(profile, pd.DataFrame):
        return profile[hours].sum(axis=1)

    return profile.loc[hours].sum()


@lru_cache(maxsize=None)
def pattern_targets():
    """
    Daytime share of consumption for each usage pattern,
    measured from real households in all five cities.

    Daytime:   average of the third of households that use
               the largest share of electricity during the day
    Nighttime: average of the third that use the smallest share
    """

    shares = pd.concat(
        [
            daytime_share(
                household_hourly_profiles(
                    load_reference_data(city)
                )
            )
            for city in CITIES
        ]
    ).sort_values()

    third = max(1, len(shares) // 3)

    return {
        "Daytime": float(shares.iloc[-third:].mean()),
        "Nighttime": float(shares.iloc[:third].mean()),
        "households": int(len(shares))
    }


def create_consumption_profile(city, usage_pattern):

    if usage_pattern not in USAGE_PATTERNS:
        raise ValueError("Invalid usage pattern.")

    df = load_reference_data(city)

    # Give each selected household equal weight
    profile = household_hourly_profiles(df).mean(axis=0)

    if usage_pattern == "Typical":
        return profile / profile.sum()

    # Rescale daytime and nighttime hours so the profile
    # matches the daytime share seen in real households
    # with this usage pattern
    target = pattern_targets()[usage_pattern]
    current = daytime_share(profile)

    day = profile.index.isin(list(DAYTIME_HOURS))

    profile = profile.copy()
    profile[day] *= target / current
    profile[~day] *= (1 - target) / (1 - current)

    # Ensure all 24 hourly fractions sum to one
    return profile / profile.sum()


def create_seasonal_shares(city):
    """
    Share of annual consumption that falls in each month
    of the reference period, measured from real households.
    The 12 shares sum to one.
    """

    df = load_reference_data(city)

    # Average hourly use per household and month, so missing
    # hours do not make a month look smaller
    hourly_mean = (
        df.groupby(["month", "household"])
        ["consumption_kwh"]
        .mean()
        .groupby(level="month")
        .mean()
    )

    hours_in_month = pd.Series(
        [month.days_in_month * 24 for month in hourly_mean.index],
        index=hourly_mean.index
    )

    monthly_energy = hourly_mean * hours_in_month

    return monthly_energy / monthly_energy.sum()


if __name__ == "__main__":

    targets = pattern_targets()

    print(
        "Households used for pattern targets:",
        targets["households"]
    )

    for city in CITIES:

        print("\nCity:", city)

        print(
            "Households with complete data:",
            load_reference_data(city)["household"].nunique()
        )

        for pattern in USAGE_PATTERNS:

            profile = create_consumption_profile(
                city,
                pattern
            )

            print(
                f"{pattern:<10}",
                "daytime share:",
                round(daytime_share(profile) * 100, 2),
                "%"
            )

        shares = create_seasonal_shares(city)

        print(
            "Highest month:",
            shares.idxmax(),
            "| Lowest month:",
            shares.idxmin()
        )
