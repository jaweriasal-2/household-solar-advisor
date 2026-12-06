"""Household Solar Advisor - Streamlit website interface.

Run with:  python -m streamlit run app.py

The dashboard currently shows clearly labelled SAMPLE results. The sample data
has exactly the same shape as the output of historical_simulation.py, so
connecting the real modules later only means setting USE_REAL_SIMULATION = True.
"""

import pandas as pd
import streamlit as st

from config import (
    CITIES,
    DEFAULT_ELECTRICITY_RATE,
    INSTALLATION_COSTS,
    SOLAR_SYSTEM_SIZES,
)
import visualizations as viz

st.set_page_config(
    page_title="Household Solar Advisor",
    page_icon="☀️",
    layout="wide",
)

# Integration switch: set to True once the simulation modules are connected.
USE_REAL_SIMULATION = False


# ---------------------------------------------------------------------------
# Sample data (same shape as the real simulation output)
# ---------------------------------------------------------------------------

# Sample monthly results for a 500 kWh household at Rs. 40 per unit.
SAMPLE_BY_SIZE = {
    3: {
        "solar_generation": 396, "direct_solar_use": 280,
        "grid_imports": 220, "excess_solar": 116,
        "cost_without_solar": 20000, "cost_with_solar": 8800,
        "monthly_savings": 11200, "annual_savings": 134400,
        "installation_cost": 425000, "payback_period": 3.16,
        "savings_percentage": 56.0,
    },
    5: {
        "solar_generation": 660, "direct_solar_use": 350,
        "grid_imports": 150, "excess_solar": 310,
        "cost_without_solar": 20000, "cost_with_solar": 6000,
        "monthly_savings": 14000, "annual_savings": 168000,
        "installation_cost": 750000, "payback_period": 4.46,
        "savings_percentage": 70.0,
    },
    10: {
        "solar_generation": 1320, "direct_solar_use": 415,
        "grid_imports": 85, "excess_solar": 905,
        "cost_without_solar": 20000, "cost_with_solar": 3400,
        "monthly_savings": 16600, "annual_savings": 199200,
        "installation_cost": 1125000, "payback_period": 5.65,
        "savings_percentage": 83.0,
    },
}
SAMPLE_CONSUMPTION = 500

# Rough shape of a typical day (24 hourly values, one per hour from 0 to 23)
SAMPLE_CONSUMPTION_SHAPE = [
    0.5, 0.4, 0.4, 0.4, 0.4, 0.5, 0.7, 0.9, 0.9, 0.8, 0.8, 0.8,
    0.9, 0.9, 0.8, 0.8, 0.9, 1.1, 1.4, 1.6, 1.5, 1.3, 1.0, 0.7,
]
SAMPLE_SOLAR_SHAPE = (
    [0.0] * 6
    + [0.2, 0.9, 1.8, 2.6, 3.2, 3.5, 3.6, 3.4, 2.9, 2.2, 1.4, 0.6, 0.1]
    + [0.0] * 5
)


def _scale_to_total(shape, total):
    """Scale a list of values so that they add up to `total`."""
    factor = total / sum(shape)
    return [value * factor for value in shape]


def sample_results(city, pattern, size):
    """Sample result dictionary shaped like simulate_household()'s output."""
    numbers = SAMPLE_BY_SIZE[size]

    hourly = pd.DataFrame({
        "hour": list(range(24)),
        "consumption_kwh": _scale_to_total(
            SAMPLE_CONSUMPTION_SHAPE, SAMPLE_CONSUMPTION / 30
        ),
        "solar_generation": _scale_to_total(
            SAMPLE_SOLAR_SHAPE, numbers["solar_generation"] / 30
        ),
    })

    return {
        "city": city,
        "usage_pattern": pattern,
        "system_size": size,
        "monthly_energy": {
            "consumption_kwh": SAMPLE_CONSUMPTION,
            "solar_generation": numbers["solar_generation"],
            "direct_solar_use": numbers["direct_solar_use"],
            "grid_imports": numbers["grid_imports"],
            "excess_solar": numbers["excess_solar"],
        },
        "finances": {
            "cost_without_solar": numbers["cost_without_solar"],
            "cost_with_solar": numbers["cost_with_solar"],
            "monthly_savings": numbers["monthly_savings"],
            "annual_savings": numbers["annual_savings"],
            "installation_cost": numbers["installation_cost"],
            "payback_period": numbers["payback_period"],
            "savings_percentage": numbers["savings_percentage"],
        },
        "hourly_data": hourly,
    }


def sample_comparison():
    """Sample table shaped like compare_system_sizes()'s output."""
    rows = []
    for size, numbers in SAMPLE_BY_SIZE.items():
        rows.append({
            "system_size_kw": size,
            "monthly_generation_kwh": numbers["solar_generation"],
            "monthly_grid_imports_kwh": numbers["grid_imports"],
            "monthly_savings": numbers["monthly_savings"],
            "annual_savings": numbers["annual_savings"],
            "installation_cost": numbers["installation_cost"],
            "payback_period": numbers["payback_period"],
        })
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# Real simulation (used after integration)
# ---------------------------------------------------------------------------

@st.cache_data(show_spinner="Running the historical simulation...")
def run_real_simulation(city, consumption, pattern, rate, size):
    from historical_simulation import compare_system_sizes, simulate_household

    result = simulate_household(city, consumption, pattern, rate, size)
    comparison = compare_system_sizes(city, consumption, pattern, rate)
    return result, comparison


def get_results(city, consumption, pattern, rate, size):
    """Return (result, comparison) from the real simulation or the sample."""
    if USE_REAL_SIMULATION:
        return run_real_simulation(city, consumption, pattern, rate, size)
    return sample_results(city, pattern, size), sample_comparison()


# ---------------------------------------------------------------------------
# Formatting helpers
# ---------------------------------------------------------------------------

def kwh(value):
    return f"{value:,.0f} kWh"


def rupees(value):
    return f"Rs. {value:,.0f}"


def years(value):
    if value is None or value != value:
        return "No payback"
    return f"{value:.2f} years"


# ---------------------------------------------------------------------------
# Results dashboard
# ---------------------------------------------------------------------------

def show_dashboard(output):
    result = output["result"]
    comparison = output["comparison"]
    energy = result["monthly_energy"]
    finances = result["finances"]

    st.header(
        f"Results for {result['city']} - {result['system_size']} kW system"
    )

    if not USE_REAL_SIMULATION:
        st.warning(
            "These are sample values. The solar and financial calculations "
            "will be connected during integration."
        )

    st.subheader("Monthly energy")
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Solar generation", kwh(energy["solar_generation"]))
    col2.metric("Direct solar use", kwh(energy["direct_solar_use"]))
    col3.metric("Electricity from the grid", kwh(energy["grid_imports"]))
    col4.metric("Excess solar", kwh(energy["excess_solar"]))

    st.subheader("Monthly electricity cost")
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Cost without solar", rupees(finances["cost_without_solar"]))
    col2.metric("Cost with solar", rupees(finances["cost_with_solar"]))
    col3.metric("Monthly savings", rupees(finances["monthly_savings"]))
    col4.metric("Annual savings", rupees(finances["annual_savings"]))

    st.subheader("Investment")
    col1, col2, col3 = st.columns(3)
    col1.metric("Installation cost", rupees(finances["installation_cost"]))
    col2.metric("Payback period", years(finances["payback_period"]))
    col3.metric("Bill reduction", f"{finances['savings_percentage']:.0f}%")

    st.header("Charts")

    left, right = st.columns(2)
    with left:
        st.plotly_chart(viz.cost_comparison_chart(finances))
    with right:
        st.plotly_chart(viz.hourly_chart(result["hourly_data"]))

    left, right = st.columns(2)
    with left:
        st.plotly_chart(viz.energy_split_chart(energy))
    with right:
        st.plotly_chart(
            viz.system_comparison_chart(comparison, result["system_size"])
        )


# ---------------------------------------------------------------------------
# Page
# ---------------------------------------------------------------------------

st.title("Household Solar Advisor")
st.write(
    "Estimate how much electricity a solar system could generate for your "
    "home, how much it could save on your monthly bill, and how long it "
    "takes to pay for itself. Estimates use real household electricity "
    "data and historical weather for five Pakistani cities."
)

st.header("Household information")
left, right = st.columns(2)
with left:
    city = st.selectbox("City", CITIES)
    consumption = st.number_input(
        "Monthly electricity consumption (kWh)",
        min_value=1.0,
        max_value=5000.0,
        value=500.0,
        step=10.0,
    )
with right:
    pattern = st.radio(
        "When do you use most of your electricity?",
        ["Daytime", "Nighttime", "Balanced"],
        index=2,
        horizontal=True,
    )
    rate = st.number_input(
        "Electricity price (Rs. per unit)",
        min_value=1.0,
        max_value=200.0,
        value=float(DEFAULT_ELECTRICITY_RATE),
        step=1.0,
    )

st.header("Solar system")
size = st.radio(
    "System size",
    SOLAR_SYSTEM_SIZES,
    format_func=lambda s: f"{s} kW system - {rupees(INSTALLATION_COSTS[s])}",
    horizontal=True,
)

if st.button("Calculate Solar Benefits", type="primary"):
    try:
        result, comparison = get_results(
            city, consumption, pattern, rate, size
        )
        st.session_state["output"] = {
            "result": result,
            "comparison": comparison,
        }
    except Exception as error:
        st.session_state.pop("output", None)
        st.error(f"The calculation could not be completed: {error}")

output = st.session_state.get("output")
if output is None:
    st.info(
        "Enter your household details above and press "
        "Calculate Solar Benefits to see your results."
    )
else:
    show_dashboard(output)

with st.expander("Assumptions and limitations"):
    st.write(
        "- Solar panels are assumed to perform at 80% of their rated "
        "capacity.\n"
        "- Financial calculations use a single simplified electricity "
        "rate.\n"
        "- Battery storage is not included.\n"
        "- Earnings from excess solar electricity are not included.\n"
        "- Taxes and fixed electricity charges are excluded.\n"
        "- Results are estimates, not guaranteed outcomes."
    )