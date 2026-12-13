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
            name="Household demand",
            mode="lines+markers",
            line=dict(color=BLUE, width=3)
        )
    )

    fig.add_trace(
        go.Scatter(
            x=monthly_data["month"],
            y=monthly_data["solar_generation"],
            name="Solar generation",
            mode="lines+markers",
            line=dict(color=GREEN, width=3)
        )
    )

    fig.add_trace(
        go.Scatter(
            x=monthly_data["month"],
            y=monthly_data["direct_solar_use"],
            name="Direct solar use",
            mode="lines+markers",
            line=dict(color=GOLD, width=2)
        )
    )

    fig.update_layout(
        title="Monthly Energy Comparison",
        xaxis_title="Month",
        yaxis_title="Energy (kWh)"
    )

    return style_chart(fig)


def hourly_energy_chart(hourly_data):

    fig = go.Figure()

    fig.add_trace(
        go.Scatter(
            x=hourly_data["hour"],
            y=hourly_data["consumption_kwh"],
            name="Household demand",
            mode="lines+markers",
            line=dict(color=BLUE, width=3)
        )
    )

    fig.add_trace(
        go.Scatter(
            x=hourly_data["hour"],
            y=hourly_data["solar_generation"],
            name="Solar generation",
            mode="lines+markers",
            line=dict(color=GREEN, width=3)
        )
    )

    fig.update_layout(
        title="Typical Hourly Energy Pattern",
        xaxis_title="Hour of the day",
        yaxis_title="Average hourly energy (kWh)"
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
                    "Direct solar consumption",
                    "Grid electricity"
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
        title="Sources of Household Electricity"
    )

    return style_chart(fig)


def electricity_cost_chart(finances):

    fig = go.Figure(
        data=[
            go.Bar(
                x=[
                    "Without solar",
                    "With solar"
                ],
                y=[
                    finances["cost_without_solar"],
                    finances["cost_with_solar"]
                ],
                marker_color=[GREY, GREEN],
                text=[
                    round(
                        finances["cost_without_solar"], 2
                    ),
                    round(
                        finances["cost_with_solar"], 2
                    )
                ],
                textposition="auto"
            )
        ]
    )

    fig.update_layout(
        title="Monthly Electricity Cost",
        yaxis_title="Cost (PKR)"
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
        text_auto=".2f",
        title="Monthly Savings by System Capacity",
        labels={
            "monthly_savings": "Monthly savings (PKR)"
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
            text="No estimated payback available",
            showarrow=False
        )

        fig.update_layout(
            title="Estimated Payback Period"
        )

        return style_chart(fig)

    fig = px.bar(
        data,
        x="System",
        y="payback_period",
        color_discrete_sequence=[GOLD],
        text_auto=".2f",
        title="Estimated Payback Period",
        labels={
            "payback_period": "Payback (years)"
        }
    )

    return style_chart(fig)
