
import pytest
import numpy as np

from config import CITIES
from consumption_profiles import create_consumption_profile
from historical_simulation import (
    simulate_household,
    compare_system_sizes
)


@pytest.mark.parametrize("city", CITIES)
@pytest.mark.parametrize(
    "pattern",
    ["Daytime", "Nighttime", "Balanced"]
)
def test_consumption_profiles(city, pattern):

    profile = create_consumption_profile(city, pattern)

    assert len(profile) == 24
    assert profile.sum() == pytest.approx(1)
    assert (profile >= 0).all()
    assert np.isfinite(profile).all()


@pytest.mark.parametrize("city", CITIES)
@pytest.mark.parametrize("size", [3, 5, 10])
def test_historical_simulation(city, size):

    result = simulate_household(
        city,
        500,
        "Balanced",
        40,
        size
    )

    energy = result["monthly_energy"]
    annual = result["annual_energy"]
    finances = result["finances"]
    monthly = result["monthly_data"]

    assert energy["consumption_kwh"] == pytest.approx(500)

    assert annual["consumption_kwh"] == pytest.approx(6000)

    assert len(monthly) == 12

    assert energy["consumption_kwh"] == pytest.approx(
        energy["direct_solar_use"]
        + energy["grid_imports"]
    )

    assert energy["solar_generation"] == pytest.approx(
        energy["direct_solar_use"]
        + energy["excess_solar"]
    )

    assert (
        monthly["consumption_kwh"]
        .sub(500).abs() < 0.000001
    ).all()

    assert 0 <= finances["savings_percentage"] <= 100

    assert finances["monthly_savings"] >= 0

    assert finances["annual_savings"] == pytest.approx(
        monthly["monthly_savings"].sum(),
        abs=0.02
    )


def test_system_comparison():

    comparison = compare_system_sizes(
        "Islamabad",
        500,
        "Balanced",
        40
    )

    assert len(comparison) == 3

    assert comparison["system_size_kw"].tolist() == [
        3, 5, 10
    ]

    assert comparison[
        "monthly_generation_kwh"
    ].is_monotonic_increasing


def test_invalid_city():

    with pytest.raises(ValueError):
        simulate_household(
            "Skardu", 500, "Balanced", 40, 5
        )


def test_invalid_consumption():

    with pytest.raises(ValueError):
        simulate_household(
            "Islamabad", -500, "Balanced", 40, 5
        )


def test_invalid_pattern():

    with pytest.raises(ValueError):
        create_consumption_profile(
            "Islamabad", "Invalid"
        )


def test_invalid_rate():

    with pytest.raises(ValueError):
        simulate_household(
            "Islamabad", 500, "Balanced", 0, 5
        )


def test_invalid_system_size():

    with pytest.raises(ValueError):
        simulate_household(
            "Islamabad", 500, "Balanced", 40, 7
        )
