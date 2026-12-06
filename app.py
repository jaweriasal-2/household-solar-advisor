from pathlib import Path

import pandas as pd
import streamlit as st

from config import (
    CITIES,
    SOLAR_SYSTEM_SIZES,
    DEFAULT_ELECTRICITY_RATE,
    INSTALLATION_COSTS,
    PROCESSED_DIR,
    WEATHER_ZIP
)

from historical_simulation import (
    simulate_household,
    compare_system_sizes
)

from visualizations import (
    monthly_energy_chart,
    hourly_energy_chart,
    electricity_source_chart,
    electricity_cost_chart,
    system_savings_chart,
    system_payback_chart
)


# ----------------------------------------
# PAGE CONFIGURATION
# ----------------------------------------

st.set_page_config(
    page_title="Household Solar Advisor",
    page_icon="☀️",
    layout="wide"
)


# ----------------------------------------
# WEBSITE STYLING
# ----------------------------------------

st.markdown(
    """
    <style>

    .main-title {
        font-size: 38px;
        font-weight: 700;
        color: #25845c;
        margin-bottom: 5px;
    }

    .subtitle {
        font-size: 17px;
        color: #64748b;
        margin-bottom: 25px;
    }

    .hero-box {
        background: #eaf5ee;
        padding: 24px;
        border-radius: 12px;
        border-left: 5px solid #25845c;
        margin-bottom: 20px;
        color: #174d35;
    }

    [data-testid="stMetric"] {
        border: 1px solid #d5ded8;
        padding: 15px;
        border-radius: 10px;
    }

    .stButton > button,
    .stFormSubmitButton > button {
        background-color: #25845c;
        color: white;
        border-radius: 8px;
        font-weight: 600;
    }

    </style>
    """,
    unsafe_allow_html=True
)


# ----------------------------------------
# HELPER FUNCTIONS
# ----------------------------------------

def money(value):
    return f"Rs. {value:,.2f}"


def energy_value(value):
    return f"{value:,.2f} kWh"


def check_data_files(city):

    required_files = [
        PROCESSED_DIR
        / f"{city.lower()}_processed.csv",
        WEATHER_ZIP
    ]

    missing = [
        str(path)
        for path in required_files
        if not Path(path).exists()
    ]

    return missing


def get_recommendation(comparison):

    valid = comparison.copy()

    valid["payback_period"] = pd.to_numeric(
        valid["payback_period"],
        errors="coerce"
    )

    valid = valid.dropna(
        subset=["payback_period"]
    )

    valid = valid[
        valid["payback_period"] >= 0
    ]

    if valid.empty:
        return None

    index = valid["payback_period"].idxmin()

    return valid.loc[index]


# ----------------------------------------
# WEBSITE HEADER
# ----------------------------------------

st.markdown(
    """
    <div class="main-title">
        ☀️ Household Solar Advisor
    </div>

    <div class="subtitle">
        Explore solar energy generation,
        electricity savings and financial
        payback for your household.
    </div>
    """,
    unsafe_allow_html=True
)

st.markdown(
    """
    <div class="hero-box">
        <h3>Make informed solar energy decisions</h3>
        Compare 3 kW, 5 kW and 10 kW solar
        systems using historical household
        electricity and weather data from
        five Pakistani cities.
    </div>
    """,
    unsafe_allow_html=True
)


# ----------------------------------------
# USER INPUTS
# ----------------------------------------

with st.sidebar:

    st.header("Household Information")

    with st.form("solar_inputs"):

        city = st.selectbox(
            "Select your city",
            CITIES
        )

        monthly_consumption = st.number_input(
            "Monthly electricity consumption (kWh)",
            min_value=1.0,
            max_value=1000000.0,
            value=500.0,
            step=10.0,
            help=(
                "Enter the monthly electricity "
                "units from your electricity bill."
            )
        )

        usage_pattern = st.selectbox(
            "Household usage pattern",
            [
                "Daytime",
                "Nighttime",
                "Balanced"
            ],
            index=2
        )

        system_size = st.selectbox(
            "Solar system capacity (kW)",
            SOLAR_SYSTEM_SIZES,
            index=1
        )

        electricity_rate = st.number_input(
            "Electricity rate (Rs./kWh)",
            min_value=0.01,
            max_value=10000.0,
            value=float(
                DEFAULT_ELECTRICITY_RATE
            ),
            step=1.0
        )

        submitted = st.form_submit_button(
            "Calculate Solar Estimates",
            use_container_width=True
        )

    st.caption(
        "1 electricity unit = 1 kWh"
    )

    st.info(
        "The installation costs and "
        "electricity rate are simplified "
        "estimates for educational purposes."
    )


# ----------------------------------------
# RUN SIMULATION
# ----------------------------------------

if submitted:

    st.session_state.pop(
        "solar_results", None
    )

    missing = check_data_files(city)

    if missing:

        st.error(
            "The required dataset files "
            "could not be found."
        )

        for filename in missing:
            st.write(filename)

        st.stop()

    try:

        with st.spinner(
            "Calculating historical solar estimates..."
        ):

            result = simulate_household(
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

        st.session_state["solar_results"] = {
            "result": result,
            "comparison": comparison,
            "city": city,
            "monthly_consumption": monthly_consumption,
            "usage_pattern": usage_pattern,
            "system_size": system_size,
            "electricity_rate": electricity_rate
        }

    except Exception as error:

        st.error(
            "The simulation could not be "
            f"completed: {error}"
        )

        st.stop()


# ----------------------------------------
# INITIAL WEBSITE VIEW
# ----------------------------------------

if "solar_results" not in st.session_state:

    st.subheader(
        "How does the Solar Advisor work?"
    )

    a, b, c = st.columns(3)

    with a:
        st.markdown("### 1. Enter Information")
        st.write(
            "Select your city, monthly "
            "electricity consumption and "
            "usage pattern."
        )

    with b:
        st.markdown("### 2. Simulate Solar")
        st.write(
            "The system estimates solar "
            "generation using historical "
            "weather data."
        )

    with c:
        st.markdown("### 3. Compare Results")
        st.write(
            "Explore electricity savings, "
            "installation costs and estimated "
            "financial payback."
        )

    st.info(
        "Enter your household information "
        "in the sidebar and click "
        "'Calculate Solar Estimates' to begin."
    )


# ----------------------------------------
# RESULTS DASHBOARD
# ----------------------------------------

if "solar_results" in st.session_state:

    saved = st.session_state["solar_results"]

    result = saved["result"]
    comparison = saved["comparison"]

    energy = result["monthly_energy"]
    annual = result["annual_energy"]
    finances = result["finances"]

    st.success(
        "Solar simulation completed successfully."
    )

    st.caption(
        f"Results for {saved['city']} | "
        f"{saved['monthly_consumption']:,.0f} kWh/month | "
        f"{saved['usage_pattern']} usage | "
        f"{saved['system_size']} kW system | "
        f"Rs. {saved['electricity_rate']:,.2f}/kWh"
    )

    tab1, tab2, tab3, tab4 = st.tabs(
        [
            "Energy Results",
            "Financial Results",
            "System Comparison",
            "Detailed Data"
        ]
    )


    # ------------------------------------
    # ENERGY RESULTS
    # ------------------------------------

    with tab1:

        st.subheader(
            "Average Monthly Energy Estimates"
        )

        c1, c2, c3 = st.columns(3)

        c1.metric(
            "Household Consumption",
            energy_value(
                energy["consumption_kwh"]
            )
        )

        c2.metric(
            "Solar Generation",
            energy_value(
                energy["solar_generation"]
            )
        )

        c3.metric(
            "Direct Solar Use",
            energy_value(
                energy["direct_solar_use"]
            )
        )

        c4, c5, c6 = st.columns(3)

        c4.metric(
            "Grid Electricity",
            energy_value(
                energy["grid_imports"]
            )
        )

        c5.metric(
            "Excess Solar Energy",
            energy_value(
                energy["excess_solar"]
            )
        )

        solar_share = (
            energy["direct_solar_use"]
            / energy["consumption_kwh"]
            * 100
        )

        c6.metric(
            "Demand Supplied by Solar",
            f"{solar_share:.2f}%"
        )

        st.caption(
            "Excess solar energy is not "
            "stored or sold in this model."
        )

        st.plotly_chart(
            monthly_energy_chart(
                result["monthly_data"]
            ),
            use_container_width=True
        )

        st.plotly_chart(
            hourly_energy_chart(
                result["hourly_data"]
            ),
            use_container_width=True
        )

        st.plotly_chart(
            electricity_source_chart(
                energy
            ),
            use_container_width=True
        )


    # ------------------------------------
    # FINANCIAL RESULTS
    # ------------------------------------

    with tab2:

        st.subheader("Financial Estimates")

        f1, f2, f3 = st.columns(3)

        f1.metric(
            "Monthly Cost Without Solar",
            money(
                finances["cost_without_solar"]
            )
        )

        f2.metric(
            "Monthly Cost With Solar",
            money(
                finances["cost_with_solar"]
            )
        )

        f3.metric(
            "Average Monthly Savings",
            money(
                finances["monthly_savings"]
            )
        )

        f4, f5, f6 = st.columns(3)

        f4.metric(
            "Estimated Annual Savings",
            money(
                finances["annual_savings"]
            )
        )

        f5.metric(
            "Installation Cost",
            money(
                finances["installation_cost"]
            )
        )

        payback = finances["payback_period"]

        payback_text = (
            f"{payback:.2f} years"
            if payback is not None
            and pd.notna(payback)
            else "Not available"
        )

        f6.metric(
            "Estimated Payback",
            payback_text
        )

        st.metric(
            "Estimated Electricity Cost Reduction",
            f"{finances['savings_percentage']:.2f}%"
        )

        st.plotly_chart(
            electricity_cost_chart(
                finances
            ),
            use_container_width=True
        )

        st.caption(
            "Financial estimates exclude taxes, "
            "fixed charges, battery costs "
            "and electricity export income."
        )


    # ------------------------------------
    # SYSTEM COMPARISON
    # ------------------------------------

    with tab3:

        st.subheader(
            "Compare Solar System Capacities"
        )

        recommendation = get_recommendation(
            comparison
        )

        if recommendation is not None:

            st.success(
                "Shortest estimated payback: "
                f"{int(recommendation['system_size_kw'])} "
                "kW system — "
                f"{recommendation['payback_period']:.2f} "
                "years."
            )

            st.caption(
                "This comparison uses the "
                "shortest estimated payback period "
                "as its recommendation criterion."
            )

        else:

            st.warning(
                "No system has an available "
                "estimated payback period."
            )

        highest_savings = comparison.loc[
            comparison["monthly_savings"].idxmax()
        ]

        st.info(
            "Highest estimated monthly savings: "
            f"{int(highest_savings['system_size_kw'])} "
            "kW system — "
            f"{money(highest_savings['monthly_savings'])}."
        )

        display_comparison = (
            comparison.rename(
                columns={
                    "system_size_kw":
                        "System (kW)",
                    "monthly_generation_kwh":
                        "Monthly generation (kWh)",
                    "monthly_grid_imports_kwh":
                        "Monthly grid usage (kWh)",
                    "monthly_savings":
                        "Monthly savings (Rs.)",
                    "annual_savings":
                        "Annual savings (Rs.)",
                    "installation_cost":
                        "Installation cost (Rs.)",
                    "payback_period":
                        "Payback (years)"
                }
            )
        )

        st.dataframe(
            display_comparison,
            use_container_width=True,
            hide_index=True
        )

        st.plotly_chart(
            system_savings_chart(
                comparison
            ),
            use_container_width=True
        )

        st.plotly_chart(
            system_payback_chart(
                comparison
            ),
            use_container_width=True
        )

        st.download_button(
            "Download System Comparison",
            data=comparison.to_csv(
                index=False
            ).encode("utf-8"),
            file_name="solar_system_comparison.csv",
            mime="text/csv"
        )


    # ------------------------------------
    # DETAILED RESULTS
    # ------------------------------------

    with tab4:

        st.subheader(
            "Annual Energy Estimates"
        )

        a1, a2, a3 = st.columns(3)

        a1.metric(
            "Annual Consumption",
            energy_value(
                annual["consumption_kwh"]
            )
        )

        a2.metric(
            "Annual Solar Generation",
            energy_value(
                annual["solar_generation"]
            )
        )

        a3.metric(
            "Annual Grid Electricity",
            energy_value(
                annual["grid_imports"]
            )
        )

        st.subheader(
            "Monthly Simulation Data"
        )

        monthly_data = result["monthly_data"]

        st.dataframe(
            monthly_data.round(2),
            use_container_width=True,
            hide_index=True
        )

        st.download_button(
            "Download Monthly Results",
            data=monthly_data.to_csv(
                index=False
            ).encode("utf-8"),
            file_name="monthly_solar_results.csv",
            mime="text/csv"
        )


# ----------------------------------------
# METHODOLOGY AND LIMITATIONS
# ----------------------------------------

st.divider()

with st.expander(
    "Project Methodology",
    expanded=False
):

    st.write(
        """
        The Household Solar Advisor uses
        representative consumption profiles
        developed from historical data covering
        50 selected households across five cities.

        Historical hourly solar radiation
        observations are used to estimate solar
        generation for each selected system.

        Electricity demand is compared with
        solar generation for every simulated hour.

        The resulting direct solar consumption,
        grid electricity usage and excess generation
        are aggregated into monthly and annual
        estimates.
        """
    )

    st.latex(
        r"E_{solar}=P"
        r"\times\frac{R}{1000}"
        r"\times0.8\times1h"
    )

    st.latex(
        r"E_{direct}=\min(E_{demand},E_{solar})"
    )


with st.expander(
    "Installation Cost Assumptions",
    expanded=False
):

    cost_table = pd.DataFrame(
        [
            {
                "System Capacity (kW)": size,
                "Estimated Cost (Rs.)": cost
            }
            for size, cost
            in INSTALLATION_COSTS.items()
        ]
    )

    st.dataframe(
        cost_table,
        hide_index=True,
        use_container_width=True
    )


with st.expander(
    "Assumptions and Limitations",
    expanded=False
):

    st.markdown(
        """
        - Historical weather period:
          November 2023 to October 2024.
        - Solar system performance factor: 80%.
        - Monthly electricity consumption is
          assumed constant throughout the year.
        - Usage patterns are representative estimates.
        - Installation costs are assumed values.
        - Electricity pricing uses a simplified
          flat rate.
        - Battery storage is not included.
        - Excess electricity does not generate income.
        - Fixed charges and taxes are excluded.
        - Actual solar performance and costs may vary.
        """
    )

    st.warning(
        "This application is an educational "
        "decision-support prototype, not a "
        "professional installation quotation."
    )


with st.expander(
    "Dataset Sources",
    expanded=False
):

    st.markdown(
        """
        - [LUMS REWD-P Dataset]
          (https://lei.lums.edu.pk/datasets/residential-energy-and-weather-data-pakistan.html)

        - [Kaggle REWD-P Dataset]
          (https://www.kaggle.com/datasets/vohraak/residential-energy-and-weather-data-pakistan)
        """.replace("]\n          (", "](")
    )


st.caption(
    "Household Solar Advisor | "
    "Applications of ICT Project"
)

