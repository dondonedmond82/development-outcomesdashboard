# Development Outcomes Indicator Dashboard and Target Tracker

Interactive dashboard that pulls World Bank development indicators for Sub-Saharan Africa, checks data quality and tracks progress toward targets for education, jobs, climate, gender and youth. Built with Python, pandas, Plotly Dash/Streamlit and DuckDB/PostgreSQL, with scheduled data refresh and automated tests.

- **Year:** 2026
- **Location:** Bangui, Central African Republic (remote)
- **Type:** Independent portfolio project (open source, public data)
- **Author:** Edmond Dondon, Data Scientist & Dashboard Developer

---

## Features

- **Automatic data collection:** pulls World Development Indicators (WDI) for Sub-Saharan African countries through the World Bank Data API.
- **Outcome indicators:** groups indicators into five outcome areas: education, jobs, climate, gender and youth.
- **Indicator quality checks:** tests each series for coverage, missing values, outliers and breaks in series, and flags problems in the dashboard.
- **Target tracking:** compares the latest values with baselines and targets and shows whether each country is on track, off track or has too little data.
- **Interactive dashboard:** filters by country, outcome area, indicator and year, with charts made for senior decision makers.
- **Scheduled refresh:** a scheduled job reloads the data so the dashboard stays current.
- **Reproducible workflow:** Git version control, pinned requirements, automated tests and documented notebooks.

## Tech stack

| Layer | Tools |
|---|---|
| Data source | World Bank Data API (World Development Indicators) |
| Processing | Python, pandas |
| Storage / SQL | DuckDB (local) or PostgreSQL |
| Dashboard | Plotly Dash / Streamlit |
| Scheduling | Scheduled data refresh (cron or task scheduler) |
| Quality | pytest, Git/GitHub |

## Project structure

```
development-outcomes-dashboard/
├── app/                  # Dashboard (Dash / Streamlit)
├── pipeline/
│   ├── extract.py        # Calls to the World Bank Data API
│   ├── transform.py      # Cleaning and grouping into outcome areas
│   ├── quality.py        # Coverage, missing values, outliers, breaks in series
│   ├── targets.py        # Baselines, targets and on-track logic
│   └── load.py           # Writes to DuckDB / PostgreSQL
├── config/
│   ├── indicators.yaml   # Indicator codes per outcome area
│   └── targets.yaml      # Baselines and targets
├── notebooks/            # Documented exploration notebooks
├── tests/                # Automated tests
├── requirements.txt
└── README.md
```

## Getting started

### 1. Clone the repository

```bash
git clone https://github.com/dondonedmond82/development-outcomes-dashboard.git
cd development-outcomes-dashboard
```

### 2. Create an environment and install the requirements

```bash
python -m venv .venv
source .venv/bin/activate        # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Load the data

```bash
python -m pipeline.run
```

This downloads the indicators from the World Bank Data API, runs the quality checks and target calculations, and saves the results to the database. DuckDB is used by default; to use PostgreSQL, set a connection string:

```bash
export DATABASE_URL=postgresql://user:password@localhost:5432/outcomes
```

### 4. Start the dashboard

```bash
# Plotly Dash
python app/main.py

# or Streamlit
streamlit run app/streamlit_app.py
```

Then open the address shown in the terminal in your browser.

### 5. Run the tests

```bash
pytest
```

## Scheduled refresh

To refresh the data automatically, schedule the pipeline. For example, to run it every day at 06:00 with cron:

```
0 6 * * * cd /path/to/development-outcomes-dashboard && .venv/bin/python -m pipeline.run
```

## Data quality checks

| Check | What it looks for |
|---|---|
| Coverage | Share of countries and years with a value |
| Missing values | Gaps in each series |
| Outliers | Values far from the usual range of the series |
| Breaks in series | Sudden jumps that may come from a change in method or source |

Indicators that fail a check are flagged in the dashboard so users know which figures to treat with care.

## Background

This project builds on KPI dashboard work delivered for NewGlobe Education (Power BI on AWS SQL) and for FAO operational reporting.

## Data source and licence

Data comes from the World Bank's World Development Indicators, which are published as open data. Please follow the World Bank's terms of use when reusing the data.

## Contact

Edmond Dondon, Data Scientist & Dashboard Developer, Bangui, Central African Republic
GitHub: [dondonedmond82](https://github.com/dondonedmond82)
