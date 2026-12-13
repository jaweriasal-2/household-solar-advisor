
import numpy as np
import pytest

from simulation import (
    calculate_solar_generation,
    calculate_energy_balance
)

from financial_calculations import calculate_finances


def test_solar_generation():
    result = calculate_solar_generation(800, 5)
    assert result == pytest.approx(3.2)


def test_nighttime_generation():
    assert calculate_solar_generation(0, 5) == 0


def test_negative_radiation():
    with pytest.raises(ValueError):
        calculate_solar_generation(-100, 5)


def test_invalid_system_size():
    with pytest.raises(ValueError):
        calculate_solar_generation(800, 7)


def test_excess_solar():
    result = calculate_energy_balance(2.5, 3.2)

    assert result["direct_solar_use"] == 2.5
    assert result["grid_imports"] == 0
    assert result["excess_solar"] == pytest.approx(0.7)


def test_insufficient_solar():
    result = calculate_energy_balance(5, 2)

    assert result["direct_solar_use"] == 2
    assert result["grid_imports"] == 3
    assert result["excess_solar"] == 0


def test_balanced_energy():
    result = calculate_energy_balance(3, 3)

    assert result["grid_imports"] == 0
    assert result["excess_solar"] == 0


def test_no_solar_generation():
    result = calculate_energy_balance(5, 0)

    assert result["grid_imports"] == 5
    assert result["direct_solar_use"] == 0


def test_financial_calculations():
    result = calculate_finances(500, 150, 40, 5)

    assert result["cost_without_solar"] == 20000
    assert result["cost_with_solar"] == 6000
    assert result["monthly_savings"] == 14000
    assert result["annual_savings"] == 168000
    assert result["payback_period"] == 4.46
    assert result["savings_percentage"] == 70


def test_zero_savings():
    result = calculate_finances(500, 500, 40, 5)

    assert result["monthly_savings"] == 0
    assert result["payback_period"] is None


def test_negative_consumption():
    with pytest.raises(ValueError):
        calculate_finances(-500, 150, 40, 5)


def test_invalid_grid_imports():
    with pytest.raises(ValueError):
        calculate_finances(500, 600, 40, 5)


def test_invalid_electricity_rate():
    with pytest.raises(ValueError):
        calculate_finances(500, 150, 0, 5)


def test_array_generation():
    result = calculate_solar_generation(
        np.array([0, 500, 1000]), 10
    )
    assert result == pytest.approx([0, 4, 8])


def test_array_energy_balance():
    result = calculate_energy_balance(
        np.array([2, 5]), np.array([3, 1])
    )
    assert result["grid_imports"] == pytest.approx([0, 4])
    assert result["excess_solar"] == pytest.approx([1, 0])


def test_export_income():
    result = calculate_finances(
        500, 150, 40, 5, excess_solar=100, export_rate=10
    )

    assert result["export_income"] == 1000
    assert result["cost_with_solar"] == 5000
    assert result["monthly_savings"] == 15000


def test_negative_export_rate():
    with pytest.raises(ValueError):
        calculate_finances(
            500, 150, 40, 5, excess_solar=100, export_rate=-5
        )
