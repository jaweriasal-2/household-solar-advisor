import pandas as pd
import plotly.express as px
import plotly.graph_objects as go


GREEN = "#25845C"
GOLD = "#D5A132"
BLUE = "#5276B8"
GREY = "#94A3B8"


def style_chart(fig):
    fig.update_layout(
        template="plotly_white",
        font=dict(
            family="Arial",
            size=13
        ),
        margin=dict(
            l=20,
            r=20,
            t=60,
            b=20
        ),
        legend=dict(
            orientation="h",
            y=-0.2
        ),
        hovermode="closest"
    )

    return fig


def monthly_energy_chart(monthly_data):

    fig = go.Figure()

    fig.add_trace(
        go.Scatter(
            x=monthly_data["month"],
            y=monthly_data["consumption_kwh"],
            name="Electricity you use",
            mode="lines+markers",
            line=dict(color=BLUE, width=3)
        )
    )

    fig.add_trace(
        go.Scatter(
            x=monthly_data["month"],
            y=monthly_data["solar_generation"],
            name="Solar made by panels",
            mode="lines+markers",
            line=dict(color=GREEN, width=3)
        )
    )

    fig.add_trace(
        go.Scatter(
            x=monthly_data["month"],
            y=monthly_data["direct_solar_use"],
            name="Solar used at home",
            mode="lines+markers",
            line=dict(color=GOLD, width=2)
        )
    )

    fig.update_layout(
        title="Electricity through the year",
        xaxis_title="Month",
        yaxis_title="Units per month (kWh)"
    )

    return style_chart(fig)


def hourly_energy_chart(hourly_data):

    fig = go.Figure()

    fig.add_trace(
        go.Scatter(
            x=hourly_data["hour"],
            y=hourly_data["consumption_kwh"],
            name="Electricity you use",
            mode="lines+markers",
            line=dict(color=BLUE, width=3)
        )
    )

    fig.add_trace(
        go.Scatter(
            x=hourly_data["hour"],
            y=hourly_data["solar_generation"],
            name="Solar made by panels",
            mode="lines+markers",
            line=dict(color=GREEN, width=3)
        )
    )

    fig.update_layout(
        title="A typical day",
        xaxis_title="Hour of the day (0 = midnight, 12 = noon)",
        yaxis_title="Units per hour (kWh)"
    )

    fig.update_xaxes(
        tickmode="linear",
        dtick=2
    )

    return style_chart(fig)


def electricity_source_chart(energy):

    fig = go.Figure(
        data=[
            go.Pie(
                labels=[
                    "Solar used at home",
                    "Bought from the grid"
                ],
                values=[
                    energy["direct_solar_use"],
                    energy["grid_imports"]
                ],
                hole=0.55,
                marker=dict(
                    colors=[GREEN, BLUE]
                )
            )
        ]
    )

    fig.update_layout(
        title="Where your electricity would come from"
    )

    return style_chart(fig)


def electricity_cost_chart(finances):

    fig = go.Figure(
        data=[
            go.Bar(
                x=[
                    "Bill without solar",
                    "Bill with solar"
                ],
                y=[
                    finances["cost_without_solar"],
                    finances["cost_with_solar"]
                ],
                marker_color=[GREY, GREEN],
                text=[
                    f"Rs {finances['cost_without_solar']:,.0f}",
                    f"Rs {finances['cost_with_solar']:,.0f}"
                ],
                textposition="auto"
            )
        ]
    )

    fig.update_layout(
        title="Your monthly bill",
        yaxis_title="Rupees per month"
    )

    return style_chart(fig)


def system_savings_chart(comparison):

    data = comparison.copy()

    data["System"] = (
        data["system_size_kw"].astype(str)
        + " kW"
    )

    fig = px.bar(
        data,
        x="System",
        y="monthly_savings",
        color_discrete_sequence=[GREEN],
        text_auto=",.0f",
        title="How much you save each month",
        labels={
            "monthly_savings": "Rupees saved per month",
            "System": "System size"
        }
    )

    return style_chart(fig)


def survey_bar_chart(counts, title, sort=True):
    """
    Horizontal bar chart of survey answers, labelled with
    the share of respondents.
    """

    data = counts.copy()

    if sort:
        data = data.sort_values("count")
    else:
        # Keep the given order from top to bottom
        data = data.iloc[::-1]

    data["label"] = (
        data["count"].astype(str)
        + " ("
        + (data["share"] * 100).round(0).astype(int).astype(str)
        + "%)"
    )

    fig = go.Figure(
        data=[
            go.Bar(
                x=data["count"],
                y=data["answer"],
                orientation="h",
                marker_color=GREEN,
                text=data["label"],
                textposition="auto"
            )
        ]
    )

    fig.update_layout(
        title=title,
        xaxis_title="Respondents",
        height=max(260, 55 * len(data) + 110)
    )

    return style_chart(fig)


def system_payback_chart(comparison):

    data = comparison.copy()

    data["payback_period"] = pd.to_numeric(
        data["payback_period"],
        errors="coerce"
    )

    data = data.dropna(
        subset=["payback_period"]
    )

    data["System"] = (
        data["system_size_kw"].astype(str)
        + " kW"
    )

    if data.empty:

        fig = go.Figure()

        fig.add_annotation(
            text="No system pays for itself at these figures",
            showarrow=False
        )

        fig.update_layout(
            title="Years for the system to pay for itself"
        )

        return style_chart(fig)

    fig = px.bar(
        data,
        x="System",
        y="payback_period",
        color_discrete_sequence=[GOLD],
        text_auto=".1f",
        title="Years for the system to pay for itself",
        labels={
            "payback_period": "Years",
            "System": "System size"
        }
    )

    return style_chart(fig)
