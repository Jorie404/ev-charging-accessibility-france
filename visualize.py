"""Create an interactive dashboard from the integrated datasets."""

from pathlib import Path
from html import escape

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import plotly.io as pio


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"

stats = pd.read_csv(DATA_DIR / "city_statistics.csv")
points = pd.read_csv(DATA_DIR / "charging_points.csv")

cities = stats["city"].tolist()

TEAL = "#167D8D"
GREEN = "#39A88E"
BLUE = "#497DB8"
RED = "#D66A65"
GRAY = "#C4CBD3"
ORANGE = "#D89A48"
NAVY = "#203647"

CONFIG = {
    "responsive": True,
    "displaylogo": False,
    "scrollZoom": True,
}


def style_chart(fig, height=380):
    """Apply a common style to the charts."""

    fig.update_layout(
        template="plotly_white",
        height=height,
        font=dict(
            family="Arial, sans-serif",
            size=12,
            color=NAVY,
        ),
        paper_bgcolor="white",
        plot_bgcolor="white",
        margin=dict(l=65, r=20, t=30, b=115),
        legend=dict(
            orientation="h",
            yanchor="top",
            y=-0.38,
            xanchor="left",
            x=0,
        ),
        hoverlabel=dict(bgcolor="white"),
    )

    return fig


def create_map():
    """Display charging points with a city selection menu."""

    fig = px.scatter_map(
        points,
        lat="latitude",
        lon="longitude",
        color="pmr_status",
        hover_name="station_name",
        hover_data={
            "city": True,
            "address": True,
            "power_kw": ":.2f",
            "pmr_status": True,
            "card_payment": True,
            "latitude": False,
            "longitude": False,
        },
        color_discrete_map={
            "Accessible": GREEN,
            "Reserved PMR": BLUE,
            "Not accessible": RED,
            "Unknown": GRAY,
        },
        labels={
            "city": "City",
            "address": "Address",
            "power_kw": "Power (kW)",
            "pmr_status": "PMR accessibility",
            "card_payment": "Card payment",
        },
        map_style="carto-positron",
        center={"lat": 46.5, "lon": 2.5},
        zoom=4.8,
    )

    fig.update_traces(
        marker=dict(size=8, opacity=0.8)
    )

    buttons = [
        dict(
            label="All cities",
            method="relayout",
            args=[{
                "map.center": {"lat": 46.5, "lon": 2.5},
                "map.zoom": 4.8,
            }],
        )
    ]

    for city in cities:
        group = points[points["city"] == city]

        buttons.append(dict(
            label=city,
            method="relayout",
            args=[{
                "map.center": {
                    "lat": float(group["latitude"].median()),
                    "lon": float(group["longitude"].median()),
                },
                "map.zoom": 11.5,
            }],
        ))

    fig.update_layout(
        height=540,
        margin=dict(l=0, r=0, t=65, b=35),
        font=dict(family="Arial", color=NAVY),
        legend=dict(
            title=None,
            orientation="h",
            x=0,
            y=-0.03,
        ),
        updatemenus=[dict(
            buttons=buttons,
            direction="down",
            x=0,
            y=1.12,
            xanchor="left",
            yanchor="top",
            showactive=True,
        )],
    )

    return fig


def create_density_chart():
    """Compare charging points per 10,000 inhabitants."""

    colors = [
        ORANGE if city == "Saint-Étienne" else TEAL
        for city in cities
    ]

    fig = go.Figure(go.Bar(
        x=stats["city"],
        y=stats["points_per_10000"],
        marker_color=colors,
        text=stats["points_per_10000"],
        textposition="outside",
        customdata=stats[
            ["charging_points", "population"]
        ].values,
        hovertemplate=(
            "%{x}<br>"
            "Points per 10,000: %{y:.2f}<br>"
            "Charging points: %{customdata[0]:,}<br>"
            "Population: %{customdata[1]:,}"
            "<extra></extra>"
        ),
    ))

    style_chart(fig)

    fig.update_yaxes(
        title="Charging points / 10,000 inhabitants",
        range=[0, stats["points_per_10000"].max() * 1.2],
    )

    fig.update_xaxes(title_text="City", tickangle=-35, automargin=True)

    return fig


def create_pmr_chart():
    """Show accessibility categories, including unknown values."""

    fig = go.Figure()

    categories = [
        ("pmr_accessible_pct", "Accessible", GREEN),
        ("pmr_reserved_pct", "Reserved PMR", BLUE),
        ("pmr_not_accessible_pct", "Not accessible", RED),
        ("pmr_unknown_pct", "Unknown", GRAY),
    ]

    for column, label, color in categories:
        fig.add_trace(go.Bar(
            x=stats["city"],
            y=stats[column],
            name=label,
            marker_color=color,
            hovertemplate=(
                "%{x}<br>" + label +
                ": %{y:.2f}%<extra></extra>"
            ),
        ))

    style_chart(fig, height=420)

    fig.update_layout(
        barmode="stack",
        margin=dict(l=65, r=20, t=30, b=155),
    )

    fig.update_yaxes(
        title="Share of charging points (%)",
        range=[0, 100.1],
        ticksuffix="%",
    )

    fig.update_xaxes(title_text="City", tickangle=-35, automargin=True)

    return fig


def create_payment_chart():
    """Compare card payment availability."""

    fig = go.Figure()

    categories = [
        ("card_supported_pct", "Supported", GREEN),
        ("card_not_supported_pct", "Not supported", "#8395A7"),
        ("card_unknown_pct", "Unknown", GRAY),
    ]

    for column, label, color in categories:
        fig.add_trace(go.Bar(
            x=stats["city"],
            y=stats[column],
            name=label,
            marker_color=color,
            hovertemplate=(
                "%{x}<br>" + label +
                ": %{y:.2f}%<extra></extra>"
            ),
        ))

    style_chart(fig, height=420)

    fig.update_layout(
        barmode="stack",
        margin=dict(l=65, r=20, t=30, b=155),
    )

    fig.update_yaxes(
        title="Share of charging points (%)",
        range=[0, 100.1],
        ticksuffix="%",
    )

    fig.update_xaxes(title_text="City", tickangle=-35, automargin=True)

    return fig


def create_power_chart():
    """Compare the share of fast charging points."""

    fig = go.Figure(go.Bar(
        x=stats["city"],
        y=stats["fast_charging_pct"],
        marker_color=ORANGE,
        text=[
            f"{value:.1f}%"
            for value in stats["fast_charging_pct"]
        ],
        textposition="outside",
        customdata=stats[
            ["fast_charging_points", "average_power_kw"]
        ].values,
        hovertemplate=(
            "%{x}<br>"
            "Fast charging: %{y:.2f}%<br>"
            "Fast charging points: %{customdata[0]}<br>"
            "Average power: %{customdata[1]:.2f} kW"
            "<extra></extra>"
        ),
    ))

    style_chart(fig)

    fig.update_yaxes(
        title="Share of fast charging points (%)",
        ticksuffix="%",
        range=[
            0,
            stats["fast_charging_pct"].max() * 1.2
        ],
    )

    fig.update_xaxes(title_text="City", tickangle=-35, automargin=True)

    return fig


def create_table():
    """Create the city comparison table."""

    table = pd.DataFrame({
        "City": stats["city"],
        "Population (inhabitants)": stats["population"].map(
            lambda x: f"{x:,}"
        ),
        "Charging stations": stats["charging_stations"],
        "Charging points": stats["charging_points"],
        "Points / 10,000 inhabitants": stats["points_per_10000"].map(
            lambda x: f"{x:.2f}"
        ),
        "Accessible or reserved (%)": (
            stats["pmr_accessible_pct"]
            + stats["pmr_reserved_pct"]
        ).map(lambda x: f"{x:.1f}%"),
        "Unknown PMR (%)": stats["pmr_unknown_pct"].map(
            lambda x: f"{x:.1f}%"
        ),
        "Card payment (%)": stats["card_supported_pct"].map(
            lambda x: f"{x:.1f}%"
        ),
        "Fast charging (%)": stats["fast_charging_pct"].map(
            lambda x: f"{x:.1f}%"
        ),
    })

    return table.to_html(
        index=False,
        border=0,
        classes="statistics-table",
    )


def chart_html(fig, include_js=False):
    """Convert a Plotly figure into an HTML section."""

    return pio.to_html(
        fig,
        full_html=False,
        include_plotlyjs=include_js,
        config=CONFIG,
    )


def main():
    total_points = int(stats["charging_points"].sum())
    total_stations = int(stats["charging_stations"].sum())
    total_population = int(stats["population"].sum())

    unknown_pmr = (
        stats["pmr_unknown"].sum()
        / total_points * 100
    )

    density_leader = stats.loc[
        stats["points_per_10000"].idxmax()
    ]

    payment_leader = stats.loc[
        stats["card_supported_pct"].idxmax()
    ]

    power_leader = stats.loc[
        stats["fast_charging_pct"].idxmax()
    ]

    print("Creating interactive map...")
    map_html = chart_html(create_map(), include_js=True)

    print("Creating comparison charts...")
    density_html = chart_html(create_density_chart())
    pmr_html = chart_html(create_pmr_chart())
    payment_html = chart_html(create_payment_chart())
    power_html = chart_html(create_power_chart())

    table_html = create_table()

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport"
      content="width=device-width, initial-scale=1.0">

<title>EV Charging Accessibility in French Cities</title>

<style>
* {{
    box-sizing: border-box;
}}

body {{
    margin: 0;
    background: #f2f5f7;
    color: #203647;
    font-family: Arial, Helvetica, sans-serif;
    line-height: 1.6;
}}

header {{
    background: #163e49;
    color: white;
    padding: 46px 6%;
}}

.eyebrow {{
    font-size: 12px;
    letter-spacing: 2px;
    text-transform: uppercase;
    color: #a9ddd5;
    font-weight: bold;
}}

h1 {{
    font-size: clamp(26px, 4vw, 42px);
    line-height: 1.2;
    margin: 12px 0;
}}

header p {{
    max-width: 800px;
    color: #d3e6e9;
    margin-bottom: 0;
}}

main {{
    max-width: 1500px;
    margin: auto;
    padding: 28px 4%;
}}

.kpi-grid {{
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 18px;
    margin-bottom: 24px;
}}

.kpi, .panel {{
    background: white;
    border: 1px solid #e0e6ea;
    border-radius: 12px;
    padding: 22px;
}}

.kpi {{
    border-top: 4px solid #167d8d;
}}

.kpi-label {{
    font-size: 13px;
    color: #627586;
}}

.kpi-value {{
    font-size: clamp(22px, 3vw, 34px);
    font-weight: bold;
    margin: 4px 0;
}}

.panel {{
    margin-bottom: 22px;
    min-width: 0;
}}

.panel h2 {{
    font-size: 20px;
    margin: 0 0 5px;
}}

.subtitle {{
    color: #627586;
    font-size: 13px;
    margin-top: 0;
}}

.chart-grid {{
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 22px;
}}

.insight-grid {{
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 16px;
}}

.insight {{
    padding: 16px;
    background: #f2f7f8;
    border-left: 3px solid #167d8d;
    border-radius: 5px;
}}

.insight strong {{
    color: #167d8d;
}}

.table-container {{
    overflow-x: auto;
}}

.statistics-table {{
    border-collapse: collapse;
    width: 100%;
    font-size: 13px;
    white-space: nowrap;
}}

.statistics-table th {{
    background: #163e49;
    color: white;
    padding: 12px;
    text-align: left;
}}

.statistics-table td {{
    padding: 12px;
    border-bottom: 1px solid #e5eaee;
}}

.statistics-table tr:nth-child(even) {{
    background: #f5f8fa;
}}

a {{
    color: #167d8d;
}}

footer {{
    text-align: center;
    color: #627586;
    padding: 20px;
    font-size: 13px;
}}

@media (max-width: 850px) {{
    .chart-grid, .insight-grid {{
        grid-template-columns: 1fr;
    }}

    .kpi-grid {{
        grid-template-columns: repeat(2, minmax(0, 1fr));
    }}

    .panel {{
        padding: 15px;
    }}
}}
</style>
</head>

<body>

<header>
    <div class="eyebrow">
        Open Data Reuse | Urban Mobility
    </div>

    <h1>EV Charging Accessibility in French Cities</h1>

    <p>
        An interactive comparison of public electric vehicle
        charging infrastructure in eight French cities.
        The dashboard combines national charging point data
        with municipal population data.
    </p>
</header>

<main>

<div class="kpi-grid">
    <div class="kpi">
        <div class="kpi-label">Cities studied</div>
        <div class="kpi-value">{len(stats)}</div>
    </div>

    <div class="kpi">
        <div class="kpi-label">Municipal population</div>
        <div class="kpi-value">{total_population:,}</div>
    </div>

    <div class="kpi">
        <div class="kpi-label">Charging points</div>
        <div class="kpi-value">{total_points:,}</div>
    </div>

    <div class="kpi">
        <div class="kpi-label">Charging stations</div>
        <div class="kpi-value">{total_stations:,}</div>
    </div>
</div>

<section class="panel">
    <h2>01. Geographical distribution</h2>

    <p class="subtitle">
        Select a city to zoom in. Hover over a charging point
        to see its address, power, accessibility and payment
        information.
    </p>

    {map_html}
</section>

<div class="chart-grid">

    <section class="panel">
        <h2>02. Charging point density</h2>
        <p class="subtitle">
            Number of charging points per 10,000 inhabitants.
        </p>
        {density_html}
    </section>

    <section class="panel">
        <h2>03. PMR accessibility</h2>
        <p class="subtitle">
            Accessibility for people with reduced mobility.
            Unknown information is shown separately.
        </p>
        {pmr_html}
    </section>

    <section class="panel">
        <h2>04. Card payment</h2>
        <p class="subtitle">
            Share of charging points supporting card payment.
        </p>
        {payment_html}
    </section>

    <section class="panel">
        <h2>05. Fast charging</h2>
        <p class="subtitle">
            Share of points with a nominal power of at least
            50 kW among valid power records.
        </p>
        {power_html}
    </section>

</div>

<section class="panel">
    <h2>06. Key findings</h2>

    <div class="insight-grid">

        <div class="insight">
            <strong>Charging density</strong><br>
            {escape(density_leader["city"])} has the highest
            charging point density, with
            {density_leader["points_per_10000"]:.2f}
            points per 10,000 inhabitants.
        </div>

        <div class="insight">
            <strong>Data completeness</strong><br>
            PMR accessibility is unknown for
            {unknown_pmr:.1f}% of the charging points.
            Unknown does not mean inaccessible.
        </div>

        <div class="insight">
            <strong>Card payment</strong><br>
            {escape(payment_leader["city"])} has the highest
            reported card payment availability
            ({payment_leader["card_supported_pct"]:.1f}%).
        </div>

        <div class="insight">
            <strong>Fast charging</strong><br>
            {escape(power_leader["city"])} has the highest
            share of fast charging points
            ({power_leader["fast_charging_pct"]:.1f}%).
        </div>

    </div>
</section>

<section class="panel">
    <h2>07. City statistics</h2>

    <p class="subtitle">
        Cities are ranked by charging point density.
        Accessibility and payment percentages use all
        charging points as the denominator.
    </p>

    <div class="table-container">
        {table_html}
    </div>
</section>

<section class="panel">
    <h2>Data sources and methodology</h2>

    <p>
        <strong>Charging infrastructure:</strong>
        <a href="https://www.data.gouv.fr/datasets/base-nationale-des-points-de-recharge-pour-vehicules-electriques-en-france-irve"
           target="_blank" rel="noopener">
            National IRVE consolidated static dataset
        </a>.
        Downloaded on 23 December 2026.
    </p>

    <p>
        <strong>Population:</strong>
        <a href="https://www.data.gouv.fr/datasets/populations-de-reference"
           target="_blank" rel="noopener">
            INSEE - Populations de référence
        </a>.
        Municipal population, reference year 2023.
    </p>

    <p>
        The datasets were combined using INSEE commune codes.
        The nine municipal arrondissements of Lyon were
        grouped under the city code 69123.
    </p>

    <p>
        Charging point density uses municipal population,
        not metropolitan population. The two datasets have
        different reference dates. The dashboard is based
        on a downloaded snapshot, not live charging status.
    </p>

    <p>
        Missing accessibility and payment information is
        classified as unknown. Fast charging is defined
        in this project as a nominal power of at least 50 kW.
    </p>

    <p>
        Both datasets are published under
        <a href="https://www.etalab.gouv.fr/licence-ouverte-open-licence/"
           target="_blank" rel="noopener">
            Licence Ouverte 2.0
        </a>.
        Map data &copy; OpenStreetMap contributors. Basemap &copy; CARTO.
    </p>
</section>

</main>

<footer>
    Open Data Reuse Project |
    Data Interoperability and Semantics |
    Mines Saint-Étienne
</footer>

</body>
</html>
"""

    output = BASE_DIR / "index.html"
    output.write_text(html, encoding="utf-8")

    print("\n===== DASHBOARD SUMMARY =====")
    print("Cities:", len(stats))
    print("Charging points:", total_points)
    print("Charging stations:", total_stations)
    print("Population:", total_population)
    print("Interactive maps: 1")
    print("Comparison charts: 4")
    print("Statistics tables: 1")
    print("Output:", output)
    print(f"File size: {output.stat().st_size / 1024 / 1024:.2f} MB")

    print("\nDashboard generation: SUCCESS")


if __name__ == "__main__":
    main()
