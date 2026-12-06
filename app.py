
import streamlit as st

from config import CITIES, SOLAR_SYSTEM_SIZES
from historical_simulation import (
    simulate_household,
    compare_system_sizes
)
from visualizations import show_visualizations


# ---------------- PAGE SETTINGS ----------------

st.set_page_config(
    page_title="Household Solar Advisor",
    page_icon="☀️",
    layout="wide"
)

# ---------------- WEBSITE HEADER ----------------

st.title("☀️ Household Solar Advisor")

st.markdown(
    """
    ### Make a smarter decision about solar energy.

    Estimate solar electricity generation, household savings,
    and the payback period for a solar installation in Pakistan.

    Our estimates use historical household electricity consumption
    and weather data.
    """
)

st.divider()


# ---------------- USER INPUTS ----------------

st.header("1. Household Information")

with st.form("solar_advisor_form"):

    col1, col2 = st.columns(2)

    with col1:
        city = st.selectbox(
            "Select your city",
            CITIES
        )

        monthly_consumption = st.number_input(
            "Monthly electricity consumption (units/kWh)",
            min_value=1.0,
            max_value=10000.0,
            value=500.0,
            step=50.0
        )

        usage_pattern = st.selectbox(
            "When does your household use electricity?",
            ["Daytime", "Nighttime", "Balanced"]
        )

    with col2:
        electricity_rate = st.number_input(
            "Electricity price per unit (PKR)",
            min_value=1.0,
            max_value=1000.0,
            value=40.0,
            step=1.0
        )

        system_size = st.selectbox(
            "Choose solar system capacity",
            SOLAR_SYSTEM_SIZES,
            format_func=lambda size: f"{size} kW"
        )

    submitted = st.form_submit_button(
        "☀️ Calculate My Solar Benefits",
        use_container_width=True
    )


# ---------------- CALCULATIONS ----------------

if submitted:

    try:
        with st.spinner(
            "Analysing historical weather and electricity data..."
        ):

            results = simulate_household(
                city=city,
                monthly_consumption=monthly_consumption,
                usage_pattern=usage_pattern,
                electricity_rate=electricity_rate,
                system_size=system_size
            )

            comparison = compare_system_sizes(
                city=city,
                monthly_consumption=monthly_consumption,
                usage_pattern=usage_pattern,
                electricity_rate=electricity_rate
            )

        st.success("Your solar analysis is ready!")

        st.divider()

        # ---------------- RESULTS ----------------

        st.header("2. Your Solar Results")

        energy = results["monthly_energy"]
        finances = results["finances"]

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Monthly Solar Generation",
            f'{energy["solar_generation"]:,.1f} kWh'
        )

        col2.metric(
            "Monthly Electricity Savings",
            f'Rs. {finances["monthly_savings"]:,.0f}'
        )

        if finances["payback_period"] is not None:
            payback = f'{finances["payback_period"]:.2f} years'
        else:
            payback = "Not available"

        col3.metric(
            "Estimated Payback Period",
            payback
        )

        st.subheader("Energy Breakdown")

        col1, col2 = st.columns(2)

        col1.metric(
            "Direct Solar Usage",
            f'{energy["direct_solar_use"]:,.1f} kWh'
        )

        col2.metric(
            "Electricity Imported from Grid",
            f'{energy["grid_imports"]:,.1f} kWh'
        )

        col1, col2 = st.columns(2)

        col1.metric(
            "Excess Solar Energy",
            f'{energy["excess_solar"]:,.1f} kWh'
        )

        col2.metric(
            "Estimated Installation Cost",
            f'Rs. {finances["installation_cost"]:,.0f}'
        )

        st.divider()

        # ---------------- BILL COMPARISON ----------------

        st.header("3. Electricity Cost Comparison")

        col1, col2 = st.columns(2)

        col1.metric(
            "Monthly Bill Without Solar",
            f'Rs. {finances["cost_without_solar"]:,.0f}'
        )

        col2.metric(
            "Monthly Bill With Solar",
            f'Rs. {finances["cost_with_solar"]:,.0f}'
        )

        st.metric(
            "Estimated Reduction in Electricity Cost",
            f'{finances["savings_percentage"]:.1f}%'
        )

        st.divider()

        # ---------------- CHARTS ----------------

        st.header("4. Visual Analysis")

        show_visualizations(results, comparison)

        st.divider()

        # ---------------- SYSTEM COMPARISON ----------------

        st.header("5. Compare Solar System Sizes")

        st.markdown(
            "Compare the estimated performance and cost of "
            "3 kW, 5 kW and 10 kW solar systems."
        )

        display_comparison = comparison.rename(
            columns={
                "system_size_kw": "System Size (kW)",
                "monthly_generation_kwh": "Monthly Generation (kWh)",
                "monthly_grid_imports_kwh": "Monthly Grid Imports (kWh)",
                "monthly_savings": "Monthly Savings (PKR)",
                "annual_savings": "Annual Savings (PKR)",
                "installation_cost": "Installation Cost (PKR)",
                "payback_period": "Payback Period (Years)"
            }
        )

        st.dataframe(
            display_comparison.round(2),
            use_container_width=True,
            hide_index=True
        )

        st.divider()

        st.caption(
            "Disclaimer: These are estimates based on historical "
            "data and project assumptions. Actual solar performance, "
            "electricity bills and installation costs may vary. "
            "Export earnings, taxes and fixed charges are not included."
        )

    except FileNotFoundError:
        st.error(
            "Required dataset files could not be found. "
            "Please check that the original household and weather "
            "ZIP files are placed in the locations specified in config.py."
        )

    except ValueError as error:
        st.error(f"Unable to calculate results: {error}")

    except Exception as error:
        st.error(
            "Something went wrong while running the simulation. "
            f"Technical details: {error}"
        )


# ---------------- FOOTER ----------------

else:
    st.info(
        "Enter your household information above and click "
        "'Calculate My Solar Benefits' to view your results."
    )

st.divider()

st.caption(
    "Household Solar Advisor | ICT Semester Project"
)
