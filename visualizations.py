"""Chart functions for the Household Solar Advisor dashboard.

Every function takes plain data (dictionaries or DataFrames shaped like the
output of historical_simulation.py) and returns a Plotly figure. app.py only
has to call st.plotly_chart(figure) on the result.
"""

import plotly.graph_objects as go

# Colour palette used across all charts
SOLAR = "#F59E0B"    # solar generation and direct solar use
GRID = "#475569"     # grid electricity and household consumption
TEAL = "#0F766E"     # savings and the "with solar" bill
MUTED = "#94A3B8"    # system sizes that are not selected


def _style(fig, title, height=360):
    """Apply the shared layout to every chart."""
    fig.update_layout(
        title=dict(text=title, x=0),
        height=height,
        margin=dict(l=10, r=10, t=60, b=10),
        legend=dict(orientation="h", y=-0.2, x=0),
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
    )
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(gridcolor="rgba(148,163,184,0.25)", zeroline=False)
    return fig


def cost_comparison_chart(finances):
    """Monthly electricity bill without solar versus with solar."""
    labels = ["Without solar", "With solar"]
    values = [finances["cost_without_solar"], finances["cost_with_solar"]]

    fig = go.Figure(
        go.Bar(
            x=labels,
            y=values,
            marker_color=[GRID, TEAL],
            text=[f"Rs. {value:,.0f}" for value in values],
            textposition="outside",
            cliponaxis=False,
        )
    )
    fig.update_yaxes(
        title_text="Monthly electricity cost (Rs.)",
        rangemode="tozero",
    )
    return _style(fig, "Monthly electricity cost before and after solar")


def hourly_chart(hourly):
    """Typical day: household consumption versus solar generation.

    `hourly` needs the columns: hour, consumption_kwh, solar_generation.
    """
    hours = hourly["hour"].tolist()

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=hours,
            y=hourly["solar_generation"].tolist(),
            name="Solar generation",
            mode="lines",
            line=dict(color=SOLAR, width=3),
            fill="tozeroy",
            fillcolor="rgba(245, 158, 11, 0.18)",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=hours,
            y=hourly["consumption_kwh"].tolist(),
            name="Household consumption",
            mode="lines",
            line=dict(color=GRID, width=3),
        )
    )
    fig.update_xaxes(title_text="Hour of day", dtick=2)
    fig.update_yaxes(
        title_text="Average energy per hour (kWh)",
        rangemode="tozero",
    )
    return _style(fig, "Typical day: consumption versus solar generation")


def energy_split_chart(energy):
    """Share of consumption met directly by solar versus bought from the grid.

    `energy` needs the keys: direct_solar_use, grid_imports.
    """
    fig = go.Figure(
        go.Pie(
            labels=["Direct solar use", "Electricity from the grid"],
            values=[energy["direct_solar_use"], energy["grid_imports"]],
            hole=0.55,
            marker=dict(colors=[SOLAR, GRID]),
            textinfo="label+percent",
            sort=False,
        )
    )
    _style(fig, "Where your electricity comes from")
    fig.update_layout(showlegend=False)
    return fig


def system_comparison_chart(comparison, selected_size):
    """Annual savings for the 3, 5 and 10 kW systems.

    `comparison` needs the columns: system_size_kw, annual_savings,
    payback_period. The selected size is highlighted.
    """
    sizes = comparison["system_size_kw"].tolist()
    savings = comparison["annual_savings"].tolist()
    paybacks = comparison["payback_period"].tolist()

    labels = [f"{size} kW" for size in sizes]
    colors = [TEAL if size == selected_size else MUTED for size in sizes]

    texts = []
    for saving, payback in zip(savings, paybacks):
        # payback is None or NaN when the system never pays itself back
        if payback is not None and payback == payback:
            texts.append(f"Rs. {saving:,.0f}<br>{payback:.2f} yr payback")
        else:
            texts.append(f"Rs. {saving:,.0f}")

    fig = go.Figure(
        go.Bar(
            x=labels,
            y=savings,
            marker_color=colors,
            text=texts,
            textposition="outside",
            cliponaxis=False,
        )
    )
    fig.update_yaxes(title_text="Annual savings (Rs.)", rangemode="tozero")
    return _style(fig, "Annual savings by system size")
