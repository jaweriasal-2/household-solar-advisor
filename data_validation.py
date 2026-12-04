
import zipfile
import csv
import io
from pathlib import PurePosixPath
from config import CITIES, HOUSEHOLD_ZIP, WEATHER_ZIP


def inspect_dataset(zip_path, dataset_name):
    print(f"\n{'=' * 60}")
    print(dataset_name)
    print('=' * 60)

    with zipfile.ZipFile(zip_path, "r") as archive:

        csv_files = [
            item for item in archive.infolist()
            if item.filename.lower().endswith(".csv")
        ]

        print("Total CSV files:", len(csv_files))

        for city in CITIES:
            city_files = [
                item for item in csv_files
                if city.lower() in item.filename.lower()
            ]

            unique_files = {}
            for item in city_files:
                filename = PurePosixPath(item.filename).name.lower()
                unique_files.setdefault(filename, item)

            print(f"\nCity: {city}")
            print("CSV files:", len(city_files))
            print("Unique filenames:", len(unique_files))

            if not unique_files:
                print("No data found.")
                continue

            sample = next(iter(unique_files.values()))

            with archive.open(sample) as raw:
                with io.TextIOWrapper(raw, encoding="utf-8-sig") as file:
                    reader = csv.reader(file)

                    columns = next(reader, [])
                    first_row = next(reader, [])
                    second_row = next(reader, [])

                    print("Sample file:", sample.filename)
                    print("Columns:", columns)
                    print("First row:", first_row)
                    print("Second row:", second_row)


def inspect_solar_radiation():
    print("\nSOLAR RADIATION VALIDATION")
    print("=" * 60)

    with zipfile.ZipFile(WEATHER_ZIP, "r") as archive:

        for city in CITIES:
            filename = f"weather_dataset/{city}.csv"

            with archive.open(filename) as raw:
                with io.TextIOWrapper(raw, encoding="utf-8-sig") as file:

                    reader = csv.DictReader(file)
                    radiation_values = []
                    daily_readings = []

                    for row in reader:
                        value = row["Solar Radiation"]

                        if value.strip():
                            radiation = float(value)
                            radiation_values.append(radiation)

                            if row["datetime"].startswith("2023-07-01"):
                                daily_readings.append(
                                    (row["datetime"], radiation)
                                )

                    print(f"\nCity: {city}")
                    print("Total readings:", len(radiation_values))
                    print("Minimum radiation:", min(radiation_values))
                    print("Maximum radiation:", max(radiation_values))
                    print("Average radiation:",
                          round(sum(radiation_values) /
                                len(radiation_values), 2))

                    print("\nSample daily radiation:")
                    for timestamp, radiation in daily_readings:
                        print(timestamp, ":", radiation)

if __name__ == "__main__":

    inspect_dataset(
        HOUSEHOLD_ZIP,
        "HOUSEHOLD ELECTRICITY DATASET"
    )

    inspect_dataset(
        WEATHER_ZIP,
        "WEATHER AND SOLAR DATASET"
    )

    inspect_solar_radiation()