
import zipfile
import pandas as pd
import numpy as np
from pathlib import PurePosixPath

from config import (
    CITIES,
    HOUSEHOLD_ZIP,
    WEATHER_ZIP,
    PROCESSED_DIR,
    MIN_READINGS_PER_HOUR
)


def process_weather(city, archive):

    filename = f"weather_dataset/{city}.csv"

    with archive.open(filename) as file:
        df = pd.read_csv(file)

    df.columns = df.columns.str.strip()

    # Convert timestamps into a standard format
    df["datetime"] = pd.to_datetime(
        df["datetime"],
        format="mixed",
        errors="coerce"
    )

    # Convert solar radiation to numeric values
    df["Solar Radiation"] = pd.to_numeric(
        df["Solar Radiation"],
        errors="coerce"
    )

    # Remove invalid readings
    df = df.dropna(
        subset=["datetime", "Solar Radiation"]
    )

    df = df[
        np.isfinite(df["Solar Radiation"])
        & (df["Solar Radiation"] >= 0)
    ]

    df = df[
        df["datetime"] == df["datetime"].dt.floor("h")
    ]

    # Exclude ambiguous duplicate timestamps
    df = df.drop_duplicates()
    df = df.drop_duplicates(
        subset="datetime",
        keep=False
    )

    df = df.sort_values("datetime")

    df = df.rename(
        columns={"Solar Radiation": "solar_radiation"}
    )

    return df[["datetime", "solar_radiation"]]


def process_household(archive, filename):

    with archive.open(filename) as file:

        df = pd.read_csv(
            file,
            usecols=lambda col: col.strip() in [
                "datetime",
                "Usage (kW)"
            ]
        )

    df.columns = df.columns.str.strip()

    df["datetime"] = pd.to_datetime(
        df["datetime"],
        format="mixed",
        errors="coerce"
    )

    df["Usage (kW)"] = pd.to_numeric(
        df["Usage (kW)"],
        errors="coerce"
    )

    original_rows = len(df)

    # Remove invalid and missing readings
    df = df.dropna(
        subset=["datetime", "Usage (kW)"]
    )

    df = df[
        np.isfinite(df["Usage (kW)"])
        & (df["Usage (kW)"] >= 0)
    ]

    # Retain minute-aligned readings
    df = df[
        df["datetime"] == df["datetime"].dt.floor("min")
    ]

    # Remove duplicate readings and conflicting timestamps
    df = df.drop_duplicates()
    df = df.drop_duplicates(
        subset="datetime",
        keep=False
    )

    df = df.sort_values("datetime")

    cleaned_rows = len(df)

    # Estimate energy consumed during each minute
    df["energy_kwh"] = df["Usage (kW)"] / 60

    # Convert minute readings into hourly consumption
    hourly = (
        df.set_index("datetime")
        .resample("h")
        .agg(
            consumption_kwh=("energy_kwh", "sum"),
            reading_count=("energy_kwh", "count")
        )
    )

    # Keep only complete hours
    hourly = hourly[
        hourly["reading_count"] == MIN_READINGS_PER_HOUR
    ]

    hourly = hourly.reset_index()

    return hourly, original_rows, cleaned_rows


def preprocess_all_data():

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    summary = []

    with zipfile.ZipFile(HOUSEHOLD_ZIP) as household_zip:

        with zipfile.ZipFile(WEATHER_ZIP) as weather_zip:

            for city in CITIES:

                print(f"\nProcessing {city}...")
                print("-" * 50)

                weather = process_weather(
                    city,
                    weather_zip
                )

                city_data = []

                # Find household CSV files
                city_files = [
                    item
                    for item in household_zip.infolist()
                    if item.filename.lower().endswith(".csv")
                    and city.lower() in [
                        part.lower()
                        for part in PurePosixPath(
                            item.filename
                        ).parts[:-1]
                    ]
                ]

                # Handle duplicate household filenames
                unique_files = {}

                for item in city_files:

                    name = PurePosixPath(
                        item.filename
                    ).name.lower()

                    if name in unique_files:
                        previous = unique_files[name]

                        if (
                            previous.CRC != item.CRC
                            or previous.file_size != item.file_size
                        ):
                            raise ValueError(
                                f"Conflicting household files: {name}"
                            )

                    else:
                        unique_files[name] = item

                print(
                    "Unique households:",
                    len(unique_files)
                )

                for name, item in unique_files.items():

                    hourly, original, cleaned = (
                        process_household(
                            household_zip,
                            item
                        )
                    )

                    # Match household and weather records
                    merged = pd.merge(
                        hourly,
                        weather,
                        on="datetime",
                        how="inner",
                        validate="one_to_one"
                    )

                    merged["city"] = city
                    merged["household"] = name.replace(
                        ".csv", ""
                    )

                    city_data.append(merged)

                    summary.append({
                        "city": city,
                        "household": name,
                        "original_rows": original,
                        "cleaned_rows": cleaned,
                        "complete_hours": len(hourly),
                        "matched_hours": len(merged)
                    })

                    print(
                        name,
                        "| Original:", original,
                        "| Cleaned:", cleaned,
                        "| Matched hours:", len(merged)
                    )

                if city_data:

                    combined = pd.concat(
                        city_data,
                        ignore_index=True
                    )

                    output_file = (
                        PROCESSED_DIR /
                        f"{city.lower()}_processed.csv"
                    )

                    combined.to_csv(
                        output_file,
                        index=False
                    )

                    print("Saved:", output_file.name)

    summary_df = pd.DataFrame(summary)

    summary_df.to_csv(
        PROCESSED_DIR / "preprocessing_summary.csv",
        index=False
    )

    print("\nData preprocessing completed.")


if __name__ == "__main__":
    preprocess_all_data()
