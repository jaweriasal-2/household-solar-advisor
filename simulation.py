
import numpy as np

from config import (
    PERFORMANCE_FACTOR,
    REFERENCE_IRRADIANCE,
    SOLAR_SYSTEM_SIZES
)


def _as_scalar_if_possible(values):

    # Return plain numbers for single values and
    # arrays for many values
    if np.ndim(values) == 0:
        return float(values)

    return values


def calculate_solar_generation(
    solar_radiation,
    system_size
):
    """
    Hourly solar generation (kWh) for one value or an
    array of hourly solar radiation readings (W/m²).
    """

    radiation = np.asarray(solar_radiation, dtype=float)

    if not np.all(np.isfinite(radiation)) or np.any(radiation < 0):
        raise ValueError("Invalid solar radiation.")

    if system_size not in SOLAR_SYSTEM_SIZES:
        raise ValueError("Unsupported solar system size.")

    generation = (
        system_size
        * (radiation / REFERENCE_IRRADIANCE)
        * PERFORMANCE_FACTOR
    )

    return _as_scalar_if_possible(generation)


def calculate_energy_balance(
    consumption,
    generation
):
    """
    Hourly energy balance for single values or arrays.
    """

    consumption = np.asarray(consumption, dtype=float)
    generation = np.asarray(generation, dtype=float)

    if (
        not np.all(np.isfinite(consumption))
        or not np.all(np.isfinite(generation))
        or np.any(consumption < 0)
        or np.any(generation < 0)
    ):
        raise ValueError("Invalid energy values.")

    direct_solar_use = np.minimum(consumption, generation)

    grid_imports = np.maximum(0, consumption - generation)

    excess_solar = np.maximum(0, generation - consumption)

    return {
        "consumption": _as_scalar_if_possible(consumption),
        "solar_generation": _as_scalar_if_possible(generation),
        "direct_solar_use": _as_scalar_if_possible(direct_solar_use),
        "grid_imports": _as_scalar_if_possible(grid_imports),
        "excess_solar": _as_scalar_if_possible(excess_solar)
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
