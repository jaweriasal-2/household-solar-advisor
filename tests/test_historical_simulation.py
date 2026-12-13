
import pytest
import numpy as np

from config import CITIES, USAGE_PATTERNS, REFERENCE_START, REFERENCE_END, MIN_MONTHLY_COVERAGE
import pandas as pd

from consumption_profiles import (
    create_consumption_profile,
    create_seasonal_shares,
    load_reference_data,
    pattern_targets,
    daytime_share
)
from historical_simulation import (
    simulate_household,
    compare_system_sizes
)


@pytest.mark.parametrize("city", CITIES)
@pytest.mark.parametrize(
    "pattern",
    USAGE_PATTERNS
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
        "Typical",
        40,
        size,
        seasonal=False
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
        "Typical",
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
            "Skardu", 500, "Typical", 40, 5
        )


def test_invalid_consumption():

    with pytest.raises(ValueError):
        simulate_household(
            "Islamabad", -500, "Typical", 40, 5
        )


def test_invalid_pattern():

    with pytest.raises(ValueError):
        create_consumption_profile(
            "Islamabad", "Invalid"
        )


def test_invalid_rate():

    with pytest.raises(ValueError):
        simulate_household(
            "Islamabad", 500, "Typical", 0, 5
        )


def test_invalid_system_size():

    with pytest.raises(ValueError):
        simulate_household(
            "Islamabad", 500, "Typical", 40, 7
        )


@pytest.mark.parametrize("city", CITIES)
def test_only_complete_households_used(city):

    df = load_reference_data(city)

    hours = pd.date_range(
        REFERENCE_START, REFERENCE_END,
        freq="h", inclusive="left"
    )
    expected = pd.Series(1, index=hours).groupby(
        hours.to_period("M")
    ).sum()

    coverage = (
        df.groupby(["household", "month"])["datetime"]
        .nunique()
        .unstack(fill_value=0)
        .reindex(columns=expected.index, fill_value=0)
        .div(expected, axis=1)
    )

    assert (coverage >= MIN_MONTHLY_COVERAGE).all().all()


def test_pattern_daytime_shares():

    targets = pattern_targets()

    assert targets["Nighttime"] < targets["Daytime"]

    for city in CITIES:
        assert daytime_share(
            create_consumption_profile(city, "Daytime")
        ) == pytest.approx(targets["Daytime"])
        assert daytime_share(
            create_consumption_profile(city, "Nighttime")
        ) == pytest.approx(targets["Nighttime"])


@pytest.mark.parametrize("city", CITIES)
def test_seasonal_simulation(city):

    shares = create_seasonal_shares(city)

    assert len(shares) == 12
    assert shares.sum() == pytest.approx(1)
    assert (shares > 0).all()

    result = simulate_household(
        city, 500, "Typical", 40, 5, seasonal=True
    )

    monthly = result["monthly_data"]

    # Yearly total is preserved, but months differ
    assert monthly["consumption_kwh"].sum() == pytest.approx(6000)
    assert monthly["consumption_kwh"].std() > 1


def test_export_rate_adds_savings():

    without = simulate_household(
        "Lahore", 500, "Typical", 40, 10, export_rate=0
    )
    with_export = simulate_household(
        "Lahore", 500, "Typical", 40, 10, export_rate=15
    )

    extra = (
        with_export["finances"]["monthly_savings"]
        - without["finances"]["monthly_savings"]
    )

    assert extra == pytest.approx(
        without["monthly_energy"]["excess_solar"] * 15,
        abs=0.02
    )

    assert (
        with_export["finances"]["payback_period"]
        < without["finances"]["payback_period"]
    )


def test_invalid_export_rate():

    with pytest.raises(ValueError):
        simulate_household(
            "Islamabad", 500, "Typical", 40, 5, export_rate=-1
        )
