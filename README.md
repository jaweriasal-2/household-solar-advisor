# Household Solar Advisor

A data-driven web application that helps Pakistani households estimate solar energy generation, electricity savings and installation payback using real household and weather data.

Built with Python and Streamlit for the *Applications of ICT* semester project (NUST SEECS, BSCS 16).

## What it does

- Simulates 3 kW, 5 kW and 10 kW rooftop solar systems hour by hour over a full year (November 2023 to October 2024) for Islamabad, Lahore, Karachi, Multan and Peshawar.
- Uses real smart-meter data from REWD-P households to model when a home uses electricity across the day (Typical, Daytime or Nighttime pattern) and across the year (seasonal variation).
- Estimates direct solar use, grid electricity, excess solar, monthly bills, savings and simple payback, with an optional export rate for excess solar.
- Gives the answer in plain language first (new bill, monthly saving, years to pay for itself, and why), with a glossary, because 21% of surveyed households named lack of technical knowledge as a barrier. Detailed charts and tables follow for those who want them.
- Users can enter their bill amount instead of the price per unit.
- Shows results from our Google Forms survey of 48 households, which shaped the app's features.

## Project structure

```
app.py                     Streamlit web app
config.py                  Settings, paths and modelling assumptions
data_validation.py         Inspects the raw dataset archives
data_processing.py         Cleans raw data into hourly CSVs (run once)
consumption_profiles.py    Hourly and seasonal profiles from real households
simulation.py              Solar generation and hourly energy balance
historical_simulation.py   Full-year simulation and system comparison
financial_calculations.py  Bills, savings, export income and payback
survey_analysis.py         Cleans and summarises the survey responses
visualizations.py          Plotly charts
tests/                     pytest test suite
data/processed/            Cleaned hourly household and weather data
data/survey/               Anonymised survey responses
.streamlit/config.toml     App colour theme
```

## Setup

Requires Python 3.12 or later.

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # macOS / Linux
pip install -r requirements.txt
```

## Data

The processed data in `data/processed/` is included, so you can go straight to running the app.

To rebuild it from the original dataset:

1. Download the household and weather archives from the [LUMS Energy Institute REWD-P page](https://lei.lums.edu.pk/datasets/residential-energy-and-weather-data-pakistan.html).
2. Save them as `data/raw/rewdp_dataset.zip` and `data/raw/weather_dataset.zip`.
3. Run:

```bash
python data_validation.py    # optional: inspect the archives
python data_processing.py    # writes data/processed/*_processed.csv and *_weather.csv
```

## Run the app

```bash
streamlit run app.py
```

Then open the address shown in the terminal (usually http://localhost:8501).

## Run the tests

```bash
pytest
```

## Method in brief

| Step | Approach |
|---|---|
| Data cleaning | Remove invalid, negative, duplicate and conflicting readings; keep hours with all 60 one-minute readings |
| Household selection | Keep households with at least 90% of hourly readings in every month of the reference period |
| Hourly profile | Average of each household's normalised 24-hour profile; Daytime / Nighttime patterns matched to the third of real households with the highest / lowest daytime share |
| Seasonal shape | Each month's share of annual use, measured from the same households |
| Solar generation | `E = P × (R / 1000) × 0.8 × 1 h` |
| Energy balance | Direct use = min(demand, solar); grid = shortfall; excess = surplus |
| Finances | Savings = avoided grid cost + excess × export rate; payback = installation cost ÷ annual savings |

## Limitations

This is an educational decision-support prototype, not an installation quote. It uses a flat electricity rate, assumed installation costs, no battery storage and no panel degradation, and the profiles come from a small sample of households (3 to 8 per city after quality checks).

## Data sources

- LUMS Energy Institute, *Residential Energy and Weather Data – Pakistan (REWD-P)*: https://lei.lums.edu.pk/datasets/residential-energy-and-weather-data-pakistan.html
- REWD-P on Kaggle: https://www.kaggle.com/datasets/vohraak/residential-energy-and-weather-data-pakistan
- Project survey (Google Forms, December 2026), 48 valid responses, anonymised.

## Team

| Member | Contribution |
|---|---|
| Jaweria Salman | Backend in Python: data cleaning and processing, consumption profiles, solar simulation, financial calculations, tests |
| Maheen Irfan | Spreadsheet work: dataset analysis workbook (data quality, city summary, solar and consumption analysis) and survey analysis workbook |
| Rameen Yasir | Interface: Streamlit web app layout, styling, inputs, results tabs and charts |
