from pathlib import Path

import pandas as pd
import streamlit as st

from config import (
    CITIES,
    PROVIDERS,
    SOLAR_SYSTEM_SIZES,
    USAGE_PATTERNS,
    DEFAULT_ELECTRICITY_RATE,
    DEFAULT_EXPORT_RATE,
    INSTALLATION_COSTS,
    PROCESSED_DIR,
    REFERENCE_START,
    REFERENCE_END
)

from consumption_profiles import pattern_targets

from historical_simulation import (
    simulate_household,
    compare_system_sizes
)

from survey_analysis import (
    load_survey,
    count_answers,
    count_multi_select,
    key_indicators
)

from visualizations import (
    survey_bar_chart,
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
        PROCESSED_DIR
        / f"{city.lower()}_weather.csv"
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


def render_survey():

    try:
        survey = load_survey()
    except FileNotFoundError:
        st.warning("Survey data file could not be found.")
        return

    kpi = key_indicators(survey)

    st.subheader("What households told us")

    st.caption(
        f"Google Forms survey, December 2026: "
        f"{kpi['responses']} valid responses (consent given, "
        "exact duplicates removed). Multi-select questions are "
        "shown as a share of respondents, so they can total "
        "more than 100%."
    )

    k1, k2, k3, k4 = st.columns(4)

    k1.metric(
        "Highly concerned about bills",
        f"{kpi['high_concern']:.0%}",
        help="Rated their concern 4 or 5 out of 5."
    )

    k2.metric(
        "Already have solar",
        f"{kpi['has_solar']:.0%}"
    )

    k3.metric(
        "Willing to shift use to daytime",
        f"{kpi['willing_to_shift']:.0%}"
    )

    k4.metric(
        "Average usefulness of this tool",
        f"{kpi['average_usefulness']:.1f} / 5"
    )

    challenges = count_multi_select(survey, "challenges")
    peak = count_answers(survey, "peak_usage_time")
    features = count_multi_select(survey, "useful_features")
    shift = count_answers(
        survey,
        "shift_to_daytime",
        order=["Yes", "Maybe", "No"]
    )

    left, right = st.columns(2)

    with left:
        st.plotly_chart(
            survey_bar_chart(
                challenges,
                "Challenges when considering solar"
            ),
            width="stretch"
        )

        st.plotly_chart(
            survey_bar_chart(
                shift,
                "Willing to shift activities to daytime?",
                sort=False
            ),
            width="stretch"
        )

    with right:
        st.plotly_chart(
            survey_bar_chart(
                features,
                "Features households want in a solar website"
            ),
            width="stretch"
        )

        st.plotly_chart(
            survey_bar_chart(
                peak,
                "When does your household use the most electricity?"
            ),
            width="stretch"
        )

    top_challenge = challenges.iloc[0]
    top_feature = features.iloc[0]
    day_peak = peak.loc[
        peak["answer"].str.startswith(("Morning", "Afternoon")),
        "share"
    ].sum()
    night_peak = peak.loc[
        peak["answer"].str.startswith(("Evening", "Night")),
        "share"
    ].sum()

    st.markdown(
        f"""
        **How the survey shaped the app**

        - **{top_challenge['answer']}** was the most common
          challenge ({top_challenge['share']:.0%} of respondents),
          so the app shows installation cost and payback for every
          system size.
        - **{top_feature['answer']}** was the most requested feature
          ({top_feature['share']:.0%}), so results start with an
          energy breakdown and hourly demand chart.
        - {night_peak:.0%} of households use the most electricity in
          the evening or at night and only {day_peak:.0%} in the
          day, when solar is generated. This is why the app models
          usage patterns: nighttime users save noticeably less.
        - {kpi['willing_to_shift']:.0%} would shift some use to the
          daytime, which the Daytime pattern lets them test.
        """
    )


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
        five Pakistani cities, informed by a survey
        of 48 households.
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
            "Average monthly electricity consumption (kWh)",
            min_value=1.0,
            max_value=1000000.0,
            value=500.0,
            step=10.0,
            help=(
                "Enter your average monthly units "
                "across the year (the yearly total on "
                "your bill history divided by 12)."
            )
        )

        seasonal = st.checkbox(
            "Apply seasonal variation",
            value=True,
            help=(
                "Use more electricity in summer and less "
                "in winter, following the real households "
                "in your city. Your yearly total stays "
                "the same."
            )
        )

        usage_pattern = st.selectbox(
            "Household usage pattern",
            USAGE_PATTERNS,
            index=0,
            help=(
                "Typical: the average of real households "
                "in your city. Daytime / Nighttime: matched "
                "to the real households that use the most / "
                "least electricity between 6 am and 6 pm."
            )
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

        export_rate = st.number_input(
            "Export rate for excess solar (Rs./kWh)",
            min_value=0.0,
            max_value=10000.0,
            value=float(DEFAULT_EXPORT_RATE),
            step=1.0,
            help=(
                "The rate your distribution company pays "
                "for solar units sent to the grid. Leave at "
                "0 if you have no export meter, in which "
                "case excess solar is wasted."
            )
        )

        submitted = st.form_submit_button(
            "Calculate Solar Estimates",
            width="stretch"
        )

    st.caption(
        "1 electricity unit = 1 kWh  \n"
        f"Distribution company for {city}: "
        f"{PROVIDERS[city]}"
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
                system_size=system_size,
                export_rate=export_rate,
                seasonal=seasonal
            )

            comparison = compare_system_sizes(
                city=city,
                monthly_consumption=monthly_consumption,
                usage_pattern=usage_pattern,
                electricity_rate=electricity_rate,
                export_rate=export_rate,
                seasonal=seasonal
            )

        st.session_state["solar_results"] = {
            "result": result,
            "comparison": comparison,
            "city": city,
            "monthly_consumption": monthly_consumption,
            "usage_pattern": usage_pattern,
            "system_size": system_size,
            "electricity_rate": electricity_rate,
            "export_rate": export_rate,
            "seasonal": seasonal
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

    st.divider()

    render_survey()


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
        f"Rs. {saved['electricity_rate']:,.2f}/kWh | "
        f"Export Rs. {saved['export_rate']:,.2f}/kWh | "
        + (
            "Seasonal variation on"
            if saved["seasonal"]
            else "Constant monthly use"
        )
    )

    tab1, tab2, tab3, tab4, tab5 = st.tabs(
        [
            "Energy Results",
            "Financial Results",
            "System Comparison",
            "Detailed Data",
            "Survey Findings"
        ]
    )

    with tab5:
        render_survey()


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
            "Excess solar energy is not stored. "
            "It earns income only if you entered "
            "an export rate."
        )

        st.plotly_chart(
            monthly_energy_chart(
                result["monthly_data"]
            ),
            width="stretch"
        )

        st.plotly_chart(
            hourly_energy_chart(
                result["hourly_data"]
            ),
            width="stretch"
        )

        st.plotly_chart(
            electricity_source_chart(
                energy
            ),
            width="stretch"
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

        f7, f8 = st.columns(2)

        f7.metric(
            "Estimated Electricity Cost Reduction",
            f"{finances['savings_percentage']:.2f}%"
        )

        f8.metric(
            "Monthly Export Income",
            money(finances["export_income"])
        )

        st.plotly_chart(
            electricity_cost_chart(
                finances
            ),
            width="stretch"
        )

        st.caption(
            "Financial estimates exclude taxes, "
            "fixed charges, slab tariffs and "
            "battery costs. 'Cost with solar' is the "
            "net bill after any export income."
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
                "as its recommendation criterion. "
                "With no export rate, excess solar is "
                "worth nothing, which favours smaller "
                "systems. Larger systems save more per "
                "month but take longer to pay back."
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
                    "monthly_excess_kwh":
                        "Monthly excess solar (kWh)",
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
            width="stretch",
            hide_index=True
        )

        st.plotly_chart(
            system_savings_chart(
                comparison
            ),
            width="stretch"
        )

        st.plotly_chart(
            system_payback_chart(
                comparison
            ),
            width="stretch"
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
            width="stretch",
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

    targets = pattern_targets()

    st.write(
        f"""
        The Household Solar Advisor uses real smart-meter data
        from the REWD-P dataset (10 households in each of five
        cities). Only households with at least 90% of hourly
        readings in every month of the reference period
        ({targets['households']} of 50) are used to build the
        consumption profiles.

        **Hourly profile.** Each household's average use in each
        hour of the day is normalised, and the city profile is
        the equal-weighted average. For the Daytime and Nighttime
        patterns, daytime (6 am to 6 pm) and nighttime hours are
        rescaled so the daytime share matches the real
        households that use the most or least electricity during
        the day: {targets['Daytime']:.1%} and
        {targets['Nighttime']:.1%} of daily use.

        **Seasonal variation.** Each month's share of annual
        consumption is measured from the same households, so
        summer months (air conditioning) carry more of the
        yearly total. The user's figure is treated as the
        average month, so the yearly total is unchanged.

        **Solar generation.** Historical hourly solar radiation
        for {REFERENCE_START} to {REFERENCE_END} (exclusive)
        is converted into generation for the selected system.
        Demand and generation are compared for every hour, then
        aggregated into monthly and annual results.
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

    st.latex(
        r"Savings=(E_{demand}-E_{grid})\times r_{import}"
        r"+E_{excess}\times r_{export}"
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
        width="stretch"
    )

    st.caption(
        "Planning figures checked against published 2026 "
        "market ranges for Pakistan. Real quotes vary by "
        "installer, panel and inverter brand, and city."
    )


with st.expander(
    "Assumptions and Limitations",
    expanded=False
):

    st.markdown(
        """
        - Historical weather period: November 2023 to October 2024.
          This is a single year, so an unusually cloudy or smoggy
          season can affect results. Estimated yields (about 1,450 to
          1,600 kWh per kW per year) sit at the cautious end of
          published ranges for Pakistan.
        - Household data is from 2023–24. Usage habits may have
          changed since then as rooftop solar spread rapidly.
          Electricity rates and installation costs are user inputs
          based on 2026 sources, so they are kept current.
        - Solar system performance factor: 80%.
        - Seasonal and hourly consumption shapes come from a small
          sample of real households (3 to 8 per city) and may not
          match every home.
        - Electricity pricing uses a simplified flat rate; real bills
          use slab tariffs, fixed charges and taxes, which are excluded.
        - Export income uses one flat rate; real net-metering or
          net-billing terms differ and change over time.
        - Battery storage and panel degradation are not included.
        - Installation costs are assumed planning values.
        - Actual solar performance and costs may vary.
        """
    )

    st.warning(
        "This application is an educational "
        "decision-support prototype, not a "
        "professional installation quotation."
    )


with st.expander(
    "Ethics, Privacy and Responsible Use",
    expanded=False
):

    st.markdown(
        """
        **Privacy.** The app does not ask for names, addresses,
        account numbers or bill images. Inputs stay in your browser
        session and are not stored or sent anywhere; they are cleared
        when the page is closed.

        **Dataset privacy.** REWD-P households are identified only by
        city and a house number. No personal details are used, and
        individual households are never shown; results use averages
        across several homes.

        **Survey consent.** Our survey asked every respondent for
        voluntary consent for academic use before any question.
        Only consenting responses are analysed, results are shown as
        totals, and timestamps are removed from the data in the app.

        **Copyright and credit.** Household and weather data belong to
        the LUMS Energy Institute and are credited below. Code, charts
        and text are our own work; open-source libraries (Streamlit,
        pandas, Plotly) are used under their licences.

        **Information accuracy.** Every figure is an estimate built on
        stated assumptions. Results are shown with their assumptions,
        and the app recommends getting professional quotes before any
        purchase.

        **Responsible use.** The tool should support, not replace, advice
        from qualified installers. It must not be used to pressure
        households into a purchase or to present estimates as
        guaranteed savings.
        """
    )


with st.expander(
    "Dataset Sources",
    expanded=False
):

    st.markdown(
        "- [LUMS Energy Institute: Residential Energy and Weather "
        "Data – Pakistan (REWD-P)]"
        "(https://lei.lums.edu.pk/datasets/residential-energy-and-weather-data-pakistan.html)\n"
        "- [REWD-P on Kaggle]"
        "(https://www.kaggle.com/datasets/vohraak/residential-energy-and-weather-data-pakistan)\n"
        "- Household solar survey: Google Forms, December 2026, "
        "48 valid responses"
    )


st.caption(
    "Household Solar Advisor | "
    "Applications of ICT Project"
)
