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

PATTERN_LABELS = {
    "Typical": "Mixed, or not sure",
    "Daytime": "Mostly in the daytime",
    "Nighttime": "Mostly in the evening and at night"
}

PATTERN_HELP = (
    "Solar panels only make electricity while the sun is up, "
    "so savings depend on when your home uses power.  \n"
    "**Mostly in the daytime:** someone is home in the day, "
    "or you run the washing machine, water pump or iron "
    "in the day.  \n"
    "**Mostly in the evening and at night:** the home is "
    "empty in the day and busy after sunset.  \n"
    "**Mixed, or not sure:** the average of real homes in "
    "your city."
)


def money(value):
    # Whole rupees: these are estimates, so paisa add nothing
    return f"Rs {value:,.0f}"


def short_number(value):
    # 40 instead of 40.00, but 38.95 stays 38.95
    return f"{value:,.2f}".rstrip("0").rstrip(".")


def units(value):
    return f"{value:,.0f} units"


def years_text(value):
    # Kept short so it fits in the metric boxes
    if value is None or pd.isna(value):
        return "Never"
    return f"{value:.1f} years"


def bill_cut_text(percentage):
    # Over 100% means net metering pays more than the bill
    if percentage >= 100:
        return "All of it"
    return f"{percentage:.0f}%"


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


def plain_summary(saved):
    """
    The main answer in everyday words, built from the
    same numbers as the detailed tabs.
    """

    result = saved["result"]
    energy = result["monthly_energy"]
    finances = result["finances"]
    size = saved["system_size"]

    made = energy["solar_generation"]
    used = energy["direct_solar_use"]
    unused = energy["excess_solar"]
    used_share = used / made if made > 0 else 0

    lines = []

    if finances["cost_with_solar"] <= 0:
        lines.append(
            f"### A {size} kW solar system could wipe out your "
            f"monthly electricity bill of about "
            f"**{money(finances['cost_without_solar'])}**, and the "
            f"electricity company would pay you about "
            f"**{money(-finances['cost_with_solar'])}** a month on top."
        )
    else:
        lines.append(
            f"### A {size} kW solar system could cut your monthly "
            f"electricity bill from about "
            f"**{money(finances['cost_without_solar'])}** to about "
            f"**{money(finances['cost_with_solar'])}**."
        )

    if finances["payback_period"] is not None:
        lines.append(
            f"That saves about **{money(finances['monthly_savings'])} "
            f"a month** ({money(finances['annual_savings'])} a year). "
            f"The system costs about "
            f"{money(finances['installation_cost'])}, so it would "
            f"**pay for itself in about "
            f"{finances['payback_period']:.1f} years**."
        )
    else:
        lines.append(
            "At these figures the system would not save enough "
            "to pay for itself."
        )

    if saved["export_rate"] > 0:
        unused_text = (
            f"sent to the grid, earning about "
            f"{money(finances['export_income'])} a month."
        )
    else:
        unused_text = (
            "**wasted**, because the panels make it when your "
            "home does not need it and you have no net meter "
            "to sell it."
        )

    lines.append(
        f"**Why:** the panels would make about {units(made)} a "
        f"month. Your home would use {units(used)} of them "
        f"({used_share:.0%}) as they are made. The other "
        f"{units(unused)} would be {unused_text}"
    )

    if used_share < 0.6:
        lines.append(
            "**Tip:** most solar power is made between about "
            "10 am and 3 pm. Running the washing machine, water "
            "pump or iron at midday lets you use more of it and "
            "save more."
        )

    return "\n\n".join(lines)


def comparison_summary(comparison):

    fastest = get_recommendation(comparison)
    biggest = comparison.loc[
        comparison["monthly_savings"].idxmax()
    ]

    parts = []

    if fastest is not None:
        parts.append(
            f"**Quickest to pay for itself:** "
            f"{int(fastest['system_size_kw'])} kW "
            f"(about {fastest['payback_period']:.1f} years)"
        )

    parts.append(
        f"**Biggest monthly saving:** "
        f"{int(biggest['system_size_kw'])} kW "
        f"(about {money(biggest['monthly_savings'])} a month)"
    )

    return parts


GLOSSARY = """
- **Unit (kWh):** how electricity is measured on your bill. One unit is
  one kilowatt-hour (kWh), about what a ceiling fan uses in 13 hours.
- **kW (system size):** how big a solar system is. A 5 kW system makes
  more electricity than a 3 kW one, and costs more.
- **Solar made:** the electricity your panels would produce.
- **Solar used at home:** the part of that electricity your home uses
  as it is made. Only this part lowers your bill when you have no net meter.
- **The grid:** electricity bought from your distribution company
  (for example IESCO or LESCO), as you do today.
- **Unused solar (excess):** solar electricity made when your home does
  not need it, for example at noon when nobody is home.
- **Net metering / export rate:** an arrangement where the electricity
  company pays you for unused solar sent back to the grid. Without it,
  unused solar is wasted.
- **Pays for itself in (payback period):** how many years of savings it
  takes to earn back what the system cost.
- **Seasonal change:** homes in Pakistan use more electricity in summer
  (fans, air conditioners), and panels make different amounts each month.
"""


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
        Find out how much solar panels could save your
        household, and how long they take to pay for
        themselves.
    </div>
    """,
    unsafe_allow_html=True
)

st.markdown(
    """
    <div class="hero-box">
        <h3>Is solar worth it for your home?</h3>
        Answer a few questions about your electricity bill.
        We compare 3 kW, 5 kW and 10 kW systems using a full
        year of real sunshine and household electricity data
        from five Pakistani cities. No technical knowledge
        needed.
    </div>
    """,
    unsafe_allow_html=True
)


# ----------------------------------------
# USER INPUTS
# ----------------------------------------

with st.sidebar:

    st.header("About your home")

    price_method = st.radio(
        "How do you want to tell us what you pay for electricity?",
        ["My price per unit", "My total monthly bill"],
        help=(
            "Choose 'My total monthly bill' if you don't know your "
            "price per unit; we work it out as bill ÷ units."
        )
    )

    with st.form("solar_inputs"):

        city = st.selectbox(
            "Which city do you live in?",
            CITIES
        )

        monthly_consumption = st.number_input(
            "Electricity units used in a month",
            min_value=1,
            max_value=1000000,
            value=500,
            step=10,
            help=(
                "Look for 'Units consumed' on your electricity "
                "bill. Use an average month: if your units are "
                "much higher in summer, add a summer and a winter "
                "bill and divide by 2."
            )
        )

        seasonal = st.checkbox(
            "I use more electricity in summer",
            value=True,
            help=(
                "Recommended. Most homes use more in summer "
                "(fans, air conditioners). The app then spreads "
                "your yearly use the way real homes in your city "
                "do. Untick to use the same amount every month."
            )
        )

        usage_pattern = st.selectbox(
            "When does your home use the most electricity?",
            USAGE_PATTERNS,
            index=0,
            format_func=lambda value: PATTERN_LABELS[value],
            help=PATTERN_HELP
        )

        system_size = st.selectbox(
            "Solar system size",
            SOLAR_SYSTEM_SIZES,
            index=1,
            format_func=lambda value: f"{value} kW",
            help=(
                "Installers describe systems by size in kW. "
                "Bigger systems make more electricity but cost "
                "more. Not sure? Keep 5 kW: the results also "
                "compare all three sizes."
            )
        )

        if price_method == "My price per unit":

            electricity_rate = st.number_input(
                "Price you pay per unit (Rs)",
                min_value=1,
                max_value=10000,
                value=int(DEFAULT_ELECTRICITY_RATE),
                step=1,
                help=(
                    "Not sure? Leave Rs 40, or choose 'My total "
                    "monthly bill' above."
                )
            )
            bill_amount = 0

        else:

            bill_amount = st.number_input(
                "Your total monthly electricity bill (Rs)",
                min_value=0,
                max_value=100000000,
                value=0,
                step=500,
                help=(
                    "The amount on your bill for the same month as "
                    "the units above. Bills include taxes and fixed "
                    "charges, so this can slightly overstate savings."
                )
            )
            electricity_rate = None

        export_rate = st.number_input(
            "Net metering: price paid for extra solar (Rs per unit)",
            min_value=0,
            max_value=10000,
            value=int(DEFAULT_EXPORT_RATE),
            step=1,
            help=(
                "Leave at 0 if you do not have a net meter "
                "(most homes). With a net meter, the electricity "
                "company pays you for solar you do not use; enter "
                "the rate it pays."
            )
        )

        submitted = st.form_submit_button(
            "Show my solar estimate",
            width="stretch"
        )

    st.caption(
        "1 unit = 1 kWh  \n"
        f"Electricity company in {city}: "
        f"{PROVIDERS[city]}"
    )

    st.info(
        "These are estimates for guidance, not a quote. "
        "Prices and installation costs vary."
    )


# ----------------------------------------
# RUN SIMULATION
# ----------------------------------------

if submitted:

    st.session_state.pop(
        "solar_results", None
    )

    # Work out the price per unit from the bill, if chosen
    rate_from_bill = price_method == "My total monthly bill"

    if rate_from_bill:

        if bill_amount <= 0:
            st.warning(
                "Please enter your total monthly bill in the form, "
                "or choose 'My price per unit'."
            )
            st.stop()

        electricity_rate = bill_amount / monthly_consumption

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
            "Working out your estimate..."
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
            "rate_from_bill": rate_from_bill,
            "export_rate": export_rate,
            "seasonal": seasonal
        }

    except Exception as error:

        st.error(
            "Sorry, the estimate could not be "
            f"worked out: {error}"
        )

        st.stop()


# ----------------------------------------
# INITIAL WEBSITE VIEW
# ----------------------------------------

if "solar_results" not in st.session_state:

    st.subheader(
        "How it works"
    )

    a, b, c = st.columns(3)

    with a:
        st.markdown("### 1. Tell us about your home")
        st.write(
            "Your city, the units on your electricity "
            "bill, and when you use the most power."
        )

    with b:
        st.markdown("### 2. We simulate a year of sunshine")
        st.write(
            "Using real hourly sunshine records for your "
            "city and real household usage patterns."
        )

    with c:
        st.markdown("### 3. See your savings")
        st.write(
            "Your new bill, monthly savings, and how many "
            "years the system takes to pay for itself."
        )

    st.info(
        "Fill in the form on the left and press "
        "**Show my solar estimate**. On a phone, tap the "
        "**>** arrow at the top left to open the form."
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

    rate_note = (
        "worked out from your bill"
        if saved.get("rate_from_bill")
        else "per unit"
    )

    st.caption(
        f"Your answers: {saved['city']} · "
        f"{saved['monthly_consumption']:,.0f} units a month · "
        f"{PATTERN_LABELS[saved['usage_pattern']].lower()} · "
        f"{saved['system_size']} kW system · "
        f"Rs {short_number(saved['electricity_rate'])} {rate_note}"
        + (
            f" · net metering Rs {short_number(saved['export_rate'])} per unit"
            if saved["export_rate"] > 0
            else " · no net metering"
        )
        + (
            " · more use in summer"
            if saved["seasonal"]
            else " · same use every month"
        )
    )

    # ------------------------------------
    # THE ANSWER IN PLAIN WORDS
    # ------------------------------------

    with st.container(border=True):

        st.markdown(plain_summary(saved))

        s1, s2, s3 = st.columns(3)

        s1.metric(
            "You save each month",
            money(finances["monthly_savings"])
        )

        s2.metric(
            "Pays for itself in",
            years_text(finances["payback_period"])
        )

        s3.metric(
            "Your bill goes down by",
            bill_cut_text(finances["savings_percentage"]),
            help=(
                "'All of it' means net metering would pay you "
                "more than your bill."
            )
        )

        st.markdown(
            "  \n".join(comparison_summary(comparison))
            + "  \nSee **Compare sizes** below for the details."
        )

    st.caption(
        "Estimates based on past weather and typical homes. "
        "Get quotes from two or three installers before you "
        "buy."
    )

    with st.expander("New to solar? What these words mean"):
        st.markdown(GLOSSARY)

    tab1, tab2, tab3, tab4, tab5 = st.tabs(
        [
            "Your electricity",
            "Your money",
            "Compare sizes",
            "Month by month",
            "Survey findings"
        ]
    )

    with tab5:
        render_survey()


    # ------------------------------------
    # ENERGY RESULTS
    # ------------------------------------

    with tab1:

        st.subheader(
            "Where your electricity would come from "
            "(average month)"
        )

        c1, c2, c3 = st.columns(3)

        c1.metric(
            "Units your home uses",
            units(energy["consumption_kwh"])
        )

        c2.metric(
            "Solar made by your panels",
            units(energy["solar_generation"])
        )

        c3.metric(
            "Solar used at home",
            units(energy["direct_solar_use"]),
            help=(
                "Solar electricity your home uses as it is "
                "made. This is what lowers your bill."
            )
        )

        c4, c5, c6 = st.columns(3)

        c4.metric(
            "Still bought from the grid",
            units(energy["grid_imports"]),
            help="Units you would still buy from your electricity company."
        )

        c5.metric(
            "Unused solar",
            units(energy["excess_solar"]),
            help=(
                "Solar made when your home does not need it. "
                "Wasted without net metering."
            )
        )

        solar_share = (
            energy["direct_solar_use"]
            / energy["consumption_kwh"]
            * 100
        )

        c6.metric(
            "Your use covered by solar",
            f"{solar_share:.0f}%"
        )

        st.markdown(
            "**Through the year.** Panels make more in some "
            "months than others, and homes use more in summer. "
            "The gap between the lines is what you still buy "
            "from the grid or what goes unused."
        )

        st.plotly_chart(
            monthly_energy_chart(
                result["monthly_data"]
            ),
            width="stretch"
        )

        st.markdown(
            "**Through a typical day.** The green curve is when "
            "your panels make electricity, the blue line is when "
            "your home uses it. Where green is above blue, solar "
            "is left over; where blue is above green, you buy "
            "from the grid."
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

        st.subheader("Your bill and savings (average month)")

        f1, f2, f3 = st.columns(3)

        f1.metric(
            "Bill without solar",
            money(finances["cost_without_solar"])
        )

        f2.metric(
            "Bill with solar",
            money(finances["cost_with_solar"]),
            help=(
                "A minus amount means the electricity company "
                "would pay you, because net metering income is "
                "more than what you buy."
            )
        )

        f3.metric(
            "You save each month",
            money(finances["monthly_savings"])
        )

        f4, f5, f6 = st.columns(3)

        f4.metric(
            "You save each year",
            money(finances["annual_savings"])
        )

        f5.metric(
            "System cost (estimate)",
            money(finances["installation_cost"])
        )

        f6.metric(
            "Pays for itself in",
            years_text(finances["payback_period"]),
            help=(
                "System cost ÷ yearly savings. After this, "
                "the savings are yours to keep."
            )
        )

        f7, f8 = st.columns(2)

        f7.metric(
            "Your bill goes down by",
            bill_cut_text(finances["savings_percentage"]),
            help=(
                "'All of it' means net metering would pay you "
                "more than your bill."
            )
        )

        f8.metric(
            "Paid to you for unused solar",
            money(finances["export_income"]),
            help="Only with net metering."
        )

        st.plotly_chart(
            electricity_cost_chart(
                finances
            ),
            width="stretch"
        )

        st.caption(
            "Not included: taxes, fixed charges, tiered "
            "(slab) prices and batteries."
        )


    # ------------------------------------
    # SYSTEM COMPARISON
    # ------------------------------------

    with tab3:

        st.subheader(
            "Which size suits you?"
        )

        for line in comparison_summary(comparison):
            st.markdown("- " + line)

        if saved["export_rate"] > 0:
            st.write(
                "With net metering, unused solar earns money, "
                "so bigger systems become better value."
            )
        else:
            st.write(
                "Bigger systems save more each month, but they "
                "cost more, and without net metering much of "
                "their extra electricity goes unused. That is "
                "why they take longer to pay for themselves. "
                "Choose based on your budget: quick payback, or "
                "the biggest saving."
            )

        comparison_table = pd.DataFrame({
            "Size": comparison["system_size_kw"].astype(int).astype(str) + " kW",
            "Solar made": comparison["monthly_generation_kwh"].round(0).astype(int),
            "Bought from grid": comparison["monthly_grid_imports_kwh"].round(0).astype(int),
            "Unused solar": comparison["monthly_excess_kwh"].round(0).astype(int),
            "Save per month (Rs)": comparison["monthly_savings"].round(0).astype(int),
            "Save per year (Rs)": comparison["annual_savings"].round(0).astype(int),
            "System cost (Rs)": comparison["installation_cost"].astype(int),
            "Pays for itself in (years)": pd.to_numeric(
                comparison["payback_period"], errors="coerce"
            ).round(1)
        })

        # Thousands separators for reading; the download keeps plain numbers
        display_comparison = comparison_table.copy()
        for column in display_comparison.columns[1:-1]:
            display_comparison[column] = display_comparison[column].map("{:,}".format)

        st.caption("Energy figures are units (kWh) per month.")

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
            "Download this comparison (CSV)",
            data=comparison_table.to_csv(
                index=False
            ).encode("utf-8"),
            file_name="solar_size_comparison.csv",
            mime="text/csv"
        )


    # ------------------------------------
    # MONTH BY MONTH
    # ------------------------------------

    with tab4:

        st.subheader(
            "Your year in total"
        )

        a1, a2, a3 = st.columns(3)

        a1.metric(
            "Units used in a year",
            units(annual["consumption_kwh"])
        )

        a2.metric(
            "Solar made in a year",
            units(annual["solar_generation"])
        )

        a3.metric(
            "Still bought from grid in a year",
            units(annual["grid_imports"])
        )

        st.subheader(
            "Month by month"
        )

        monthly_data = result["monthly_data"]

        monthly_display = pd.DataFrame({
            "Month": pd.to_datetime(monthly_data["month"]).dt.strftime("%b %Y"),
            "Units used": monthly_data["consumption_kwh"].round(0).astype(int),
            "Solar made": monthly_data["solar_generation"].round(0).astype(int),
            "Solar used at home": monthly_data["direct_solar_use"].round(0).astype(int),
            "Bought from grid": monthly_data["grid_imports"].round(0).astype(int),
            "Unused solar": monthly_data["excess_solar"].round(0).astype(int),
            "Bill without solar (Rs)": monthly_data["cost_without_solar"].round(0).astype(int),
            "Bill with solar (Rs)": monthly_data["cost_with_solar"].round(0).astype(int),
            "You save (Rs)": monthly_data["monthly_savings"].round(0).astype(int)
        })

        monthly_readable = monthly_display.copy()
        for column in monthly_readable.columns[1:]:
            monthly_readable[column] = monthly_readable[column].map("{:,}".format)

        st.caption("Energy figures are units (kWh); money is rupees.")

        st.dataframe(
            monthly_readable,
            width="stretch",
            hide_index=True
        )

        st.download_button(
            "Download month by month (CSV)",
            data=monthly_display.to_csv(
                index=False
            ).encode("utf-8"),
            file_name="solar_month_by_month.csv",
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
