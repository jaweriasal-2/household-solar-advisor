
import streamlit as st
import plotly.express as px


def show_visualizations(results, comparison):

    monthly = results["monthly_data"]
    hourly = results["hourly_data"]

    # ---------------- MONTHLY ENERGY ----------------

    st.subheader("Monthly Solar Energy Analysis")

    monthly_energy = monthly[
        [
            "month",
            "consumption_kwh",
            "solar_generation",
            "direct_solar_use",
            "grid_imports",
            "excess_solar"
        ]
    ].melt(
        id_vars="month",
        var_name="Energy Type",
        value_name="Energy (kWh)"
    )

    monthly_energy["Energy Type"] = (
        monthly_energy["Energy Type"].map({
            "consumption_kwh": "Household Consumption",
            "solar_generation": "Solar Generation",
            "direct_solar_use": "Direct Solar Usage",
            "grid_imports": "Grid Imports",
            "excess_solar": "Excess Solar"
        })
    )

    fig1 = px.line(
        monthly_energy,
        x="month",
        y="Energy (kWh)",
        color="Energy Type",
        markers=True,
        title="Monthly Household Energy and Solar Generation"
    )

    fig1.update_layout(
        xaxis_title="Month",
        yaxis_title="Energy (kWh)",
        legend_title="Energy Category"
    )

    st.plotly_chart(
        fig1,
        use_container_width=True
    )

    # ---------------- ELECTRICITY COSTS ----------------

    st.subheader("Monthly Electricity Bill Comparison")

    cost_data = monthly[
        ["month", "cost_without_solar", "cost_with_solar"]
    ].melt(
        id_vars="month",
        var_name="Bill Type",
        value_name="Cost (PKR)"
    )

    cost_data["Bill Type"] = cost_data["Bill Type"].map({
        "cost_without_solar": "Without Solar",
        "cost_with_solar": "With Solar"
    })

    fig2 = px.bar(
        cost_data,
        x="month",
        y="Cost (PKR)",
        color="Bill Type",
        barmode="group",
        title="Estimated Monthly Electricity Bills"
    )

    fig2.update_layout(
        xaxis_title="Month",
        yaxis_title="Electricity Cost (PKR)"
    )

    st.plotly_chart(
        fig2,
        use_container_width=True
    )

    # ---------------- HOURLY ENERGY ----------------

    st.subheader("Daily Electricity Usage Pattern")

    hourly_data = hourly[
        [
            "hour",
            "consumption_kwh",
            "solar_generation"
        ]
    ].melt(
        id_vars="hour",
        var_name="Energy Type",
        value_name="Energy (kWh)"
    )

    hourly_data["Energy Type"] = (
        hourly_data["Energy Type"].map({
            "consumption_kwh": "Household Consumption",
            "solar_generation": "Solar Generation"
        })
    )

    fig3 = px.line(
        hourly_data,
        x="hour",
        y="Energy (kWh)",
        color="Energy Type",
        markers=True,
        title="Average Hourly Electricity Consumption and Solar Generation"
    )

    fig3.update_layout(
        xaxis_title="Hour of Day",
        yaxis_title="Average Energy (kWh)",
        xaxis=dict(
            tickmode="linear",
            tick0=0,
            dtick=2
        )
    )

    st.plotly_chart(
        fig3,
        use_container_width=True
    )

    # ---------------- SYSTEM SIZE COMPARISON ----------------

    st.subheader("Solar System Size Comparison")

    fig4 = px.bar(
        comparison,
        x="system_size_kw",
        y="monthly_generation_kwh",
        text="monthly_generation_kwh",
        title="Monthly Solar Generation by System Size",
        labels={
            "system_size_kw": "Solar System Size (kW)",
            "monthly_generation_kwh": "Monthly Generation (kWh)"
        }
    )

    fig4.update_traces(
        texttemplate="%{text:.1f}",
        textposition="outside"
    )

    st.plotly_chart(
        fig4,
        use_container_width=True
    )
