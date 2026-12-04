
from math import isfinite

from config import (
    PERFORMANCE_FACTOR,
    REFERENCE_IRRADIANCE,
    SOLAR_SYSTEM_SIZES
)


def calculate_solar_generation(
    solar_radiation,
    system_size
):
    if not isfinite(solar_radiation) or solar_radiation < 0:
        raise ValueError("Invalid solar radiation.")

    if system_size not in SOLAR_SYSTEM_SIZES:
        raise ValueError("Unsupported solar system size.")

    generation = (
        system_size
        * (solar_radiation / REFERENCE_IRRADIANCE)
        * PERFORMANCE_FACTOR
    )

    return generation


def calculate_energy_balance(
    consumption,
    generation
):
    if (
        not isfinite(consumption)
        or not isfinite(generation)
        or consumption < 0
        or generation < 0
    ):
        raise ValueError("Invalid energy values.")

    direct_solar_use = min(consumption, generation)

    grid_imports = max(0, consumption - generation)

    excess_solar = max(0, generation - consumption)

    return {
        "consumption": consumption,
        "solar_generation": generation,
        "direct_solar_use": direct_solar_use,
        "grid_imports": grid_imports,
        "excess_solar": excess_solar
    }


if __name__ == "__main__":

    generation = calculate_solar_generation(
        solar_radiation=800,
        system_size=5
    )

    results = calculate_energy_balance(
        consumption=2.5,
        generation=generation
    )

    for key, value in results.items():
        print(key, ":", round(value, 3), "kWh")
