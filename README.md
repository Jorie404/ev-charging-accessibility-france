# EV Charging Accessibility in French Cities

## 1. Project overview

This project compares electric vehicle charging infrastructure
in eight French cities: Saint-Étienne, Lyon, Grenoble,
Clermont-Ferrand, Dijon, Rennes, Nantes and Bordeaux.

It combines two open datasets to study charging point density,
accessibility for people with reduced mobility (PMR),
card payment availability and fast charging.

The project was developed for the Data Interoperability and
Semantics course at Mines Saint-Étienne.

## 2. Data sources

- [National IRVE consolidated static dataset](https://www.data.gouv.fr/datasets/base-nationale-des-points-de-recharge-pour-vehicules-electriques-en-france-irve)
  - Downloaded on 23 December 2026.
  - Contains charging point locations and technical information.
- [INSEE - Populations de référence](https://www.data.gouv.fr/datasets/populations-de-reference)
  - Municipal population (PMUN), reference year 2023.

Both datasets are published under Licence Ouverte 2.0.

## 3. Data integration

The datasets are combined using INSEE commune codes.

A specific issue was found for Lyon. Charging points were
registered under both the city code and the codes of its nine
municipal arrondissements. The arrondissement codes were mapped
to the city code 69123. Their population values were also summed.

Missing accessibility and payment information is classified
as unknown instead of being treated as negative information.

Fast charging is defined in this project as a nominal power
of at least 50 kW.

## 4. Results

The integrated dataset contains:

- 8 cities
- 1,983,199 inhabitants
- 4,075 charging points
- 547 charging stations
- 0 duplicate charging point IDs

Bordeaux has the highest charging point density, with 51.53
points per 10,000 inhabitants.

Saint-Étienne has the highest reported card payment availability
(43.80%), while Clermont-Ferrand has the highest share of fast
charging points (41.56%).

PMR accessibility information is unknown for 54.8% of the
charging points. This highlights a limitation of the available
open data.

## 5. Interactive dashboard

The dashboard includes:

- An interactive charging point map with city navigation
- Charging point density comparison
- PMR accessibility comparison
- Card payment comparison
- Fast charging comparison
- A city statistics table

The dashboard represents a data snapshot, not live charging
station availability.

## 6. Project files

| File | Description |
| --- | --- |
| fetch_data.py | Data cleaning, integration and analysis |
| visualize.py | Interactive dashboard generation |
| data/city_statistics.csv | Integrated city statistics |
| data/charging_points.csv | Charging point data for the map |
| index.html | Generated interactive dashboard |
| requirements.txt | Python dependencies |

## 7. How to run

Install the dependencies:

    python -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt

Download the original IRVE consolidated static CSV and the
INSEE municipal population CSV from the data sources above.

Save them as:

    data/raw/irve.csv
    data/raw/population.csv

The population CSV corresponds to the donnees_communes file
from the INSEE download.

Generate the integrated datasets and dashboard:

    python fetch_data.py
    python visualize.py

Start a local HTTP server:

    python -m http.server 8000 --bind 127.0.0.1

Open http://localhost:8000/index.html in a web browser.

An internet connection is required to load the map basemap.
The dashboard should be served over HTTP or HTTPS.

The original datasets are not included in this repository
because of their size.

## 8. Open data reuse

The project is publicly available at:

- [Interactive dashboard](https://jorie404.github.io/ev-charging-accessibility-france/)
- [Official reuse page on data.gouv.fr](https://www.data.gouv.fr/reuses/accessibilite-et-equipements-des-bornes-de-recharge-electrique-dans-les-villes-francaises)

The reuse is registered on data.gouv.fr and linked to both
original datasets: IRVE and INSEE population data.

### Reuse publication screenshot

![Reuse publication on data.gouv.fr](screenshots/reuse_page.jpeg)

## 9. Credits

Data: IRVE and INSEE.

Visualization: Python, pandas and Plotly.

Basemap: CARTO and OpenStreetMap contributors.
