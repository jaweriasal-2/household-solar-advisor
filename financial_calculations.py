
from math import isfinite

from config import INSTALLATION_COSTS


def calculate_finances(
    consumption,
    grid_imports,
    electricity_rate,
    system_size,
    excess_solar=0.0,
    export_rate=0.0
):
    # Validate inputs
    if consumption < 0 or grid_imports < 0 or excess_solar < 0:
        raise ValueError("Energy values cannot be negative.")

    if grid_imports > consumption:
        raise ValueError("Grid imports cannot exceed consumption.")

    if electricity_rate <= 0:
        raise ValueError("Electricity rate must be positive.")

    if not isfinite(export_rate) or export_rate < 0:
        raise ValueError("Export rate cannot be negative.")

    if system_size not in INSTALLATION_COSTS:
        raise ValueError("Unsupported solar system size.")

    # Income from excess solar sent to the grid
    export_income = excess_solar * export_rate

    # Monthly electricity costs (with solar = net bill)
    cost_without_solar = consumption * electricity_rate
    cost_with_solar = (
        grid_imports * electricity_rate
        - export_income
    )

    # Estimated savings
    monthly_savings = cost_without_solar - cost_with_solar
    annual_savings = monthly_savings * 12

    # Installation cost
    installation_cost = INSTALLATION_COSTS[system_size]

    # Simple payback period in years
    if annual_savings > 0:
        payback_period = installation_cost / annual_savings
    else:
        payback_period = None

    # Percentage reduction in electricity cost
    if cost_without_solar > 0:
        savings_percentage = (
            monthly_savings / cost_without_solar
        ) * 100
    else:
        savings_percentage = 0

    return {
        "cost_without_solar": round(cost_without_solar, 2),
        "cost_with_solar": round(cost_with_solar, 2),
        "export_income": round(export_income, 2),
        "monthly_savings": round(monthly_savings, 2),
        "annual_savings": round(annual_savings, 2),
        "installation_cost": installation_cost,
        "payback_period": (
            round(payback_period, 2)
            if payback_period is not None
            else None
        ),
        "savings_percentage": round(savings_percentage, 2)
    }


if __name__ == "__main__":
    results = calculate_finances(
        consumption=500,
        grid_imports=150,
        electricity_rate=40,
        system_size=5
    )

    for key, value in results.items():
        print(key, ":", value)
