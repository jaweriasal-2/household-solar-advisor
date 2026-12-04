
import pandas as pd
import numpy as np

from config import CITIES, PROCESSED_DIR


def load_city_data(city):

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


def create_consumption_profile(city, usage_pattern):

    df = load_city_data(city)

    # Use a common historical reference period
    start = pd.Timestamp("2023-11-01")
    end = pd.Timestamp("2024-11-01")

    df = df[
        (df["datetime"] >= start)
        & (df["datetime"] < end)
    ].copy()

    expected_hours = int(
        (end - start).total_seconds() / 3600
    )

    # Select households with at least 90% coverage
    household_counts = (
        df.groupby("household")["datetime"]
        .nunique()
    )

    valid_households = household_counts[
        household_counts >= expected_hours * 0.90
    ].index

    df = df[
        df["household"].isin(valid_households)
    ]

    if df.empty:
        raise ValueError(
            f"Insufficient household data for {city}"
        )

    # Calculate average consumption by household and hour
    household_profiles = (
        df.groupby(["household", "hour"])
        ["consumption_kwh"]
        .mean()
        .unstack()
        .reindex(columns=range(24))
        .dropna()
    )

    # Exclude households with zero total consumption
    totals = household_profiles.sum(axis=1)
    household_profiles = household_profiles[totals > 0]

    if household_profiles.empty:
        raise ValueError("No valid household profiles.")

    # Normalize each household separately
    household_profiles = household_profiles.div(
        household_profiles.sum(axis=1),
        axis=0
    )

    # Give each selected household equal weight
    profile = household_profiles.mean(axis=0)

    # Adjust usage according to the selected pattern
    weights = np.ones(24)

    if usage_pattern == "Daytime":
        weights[6:18] = 1.5
        weights[:6] = 0.7
        weights[18:] = 0.7

    elif usage_pattern == "Nighttime":
        weights[6:18] = 0.7
        weights[:6] = 1.5
        weights[18:] = 1.5

    elif usage_pattern != "Balanced":
        raise ValueError("Invalid usage pattern.")

    profile = profile * weights

    # Ensure all 24 hourly fractions sum to one
    profile = profile / profile.sum()

    return profile


if __name__ == "__main__":

    for city in CITIES:

        print("\nCity:", city)

        for pattern in [
            "Daytime",
            "Nighttime",
            "Balanced"
        ]:

            profile = create_consumption_profile(
                city,
                pattern
            )

            print("\nPattern:", pattern)

            print(
                "Daytime consumption:",
                round(profile.loc[6:17].sum() * 100, 2),
                "%"
            )

            print(
                "Nighttime consumption:",
                round(
                    (1 - profile.loc[6:17].sum()) * 100,
                    2
                ),
                "%"
            )

            print(
                "Total proportion:",
                round(profile.sum(), 6)
            )
