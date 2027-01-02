# GridMind
<img width="1493" height="640" alt="logo" src="https://github.com/user-attachments/assets/3cc21a3d-3700-4664-8f5d-902177d74bc0" />

**Open intelligence for the Brazilian energy sector.**

GridMind is a source-available project designed to collect, process, analyze, and explore publicly available data from the Brazilian electricity sector.

The project combines data engineering, analytical modeling, APIs, interactive dashboards, and artificial intelligence to make energy-sector information more accessible, structured, and useful.

## Project Vision

Build a self-hosted intelligence platform for the Brazilian electricity sector, enabling users to explore public energy data through reproducible pipelines, analytical queries, APIs, dashboards, and AI-powered interactions.

## Initial Scope

The first development milestone focuses on **Distributed Generation (MMGD)** in Brazil, using public data from ANEEL.

### Current Capabilities

- ANEEL public dataset ingestion through its CKAN API.
- Source dataset validation and Parquet generation.
- Data transformation and standardization using DuckDB.
- Privacy-conscious processing, excluding personal identification data from the analytical dataset.
- Analytical dataset generation in Parquet format.
- National and state-level indicators.
- Analysis by generation modality, energy source, consumption class, and electricity distributor.
- Cross-dimensional analysis, including state × modality, state × consumption class, and distributor × modality.
- Market concentration indicators, including CR4, CR10, and HHI.
- Market shares by installed capacity and project count for states, modalities, and distributors.
- State market profiles combining territorial breadth, average project size, leading modality, and distributor concentration.
- Statistical power outlier detection using a stratified log-IQR methodology.
- Centralized DuckDB query connection management.
- Dataset quality assessment with 19 validation checks and JSON reporting.
- Application service layer separating business orchestration from HTTP.
- Versioned REST API exposing analytics, filter options, and quality assessment.
- Global multi-select filters for state (UF), generation modality, consumption class, and distributor.
- Consistent filter behavior across analytics: OR within each selected dimension and AND across dimensions.
- Interactive Streamlit dashboard with Overview, Market, Generation, and Data Quality sections.
- Interactive charts and tables for indicators, market concentration, distributors, modalities, and energy sources.
- Interactive API documentation through OpenAPI, Swagger UI, and ReDoc.

### Planned Capabilities

- Integration with additional electricity-sector datasets.
- Geographic visualizations.
- AI-powered data exploration and regulatory knowledge retrieval.
- Expanded analytical models and data quality rules.

## API

The API is built with FastAPI and exposes the following endpoints:

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | API health check |
| GET | `/api/v1/analytics/filters` | Available values for global filters |
| GET | `/api/v1/analytics/national` | National indicators |
| GET | `/api/v1/analytics/states` | Indicators by state |
| GET | `/api/v1/analytics/modalities` | Indicators by modality |
| GET | `/api/v1/analytics/states/modalities` | State and modality |
| GET | `/api/v1/analytics/distributors` | Indicators by distributor |
| GET | `/api/v1/analytics/energy-sources` | Indicators by energy source |
| GET | `/api/v1/analytics/consumption-classes` | Indicators by consumption class |
| GET | `/api/v1/analytics/consumption-classes/modalities` | Consumption class and modality |
| GET | `/api/v1/analytics/states/consumption-classes` | State and consumption class |
| GET | `/api/v1/analytics/distributors/modalities` | Distributor and modality |
| GET | `/api/v1/analytics/market-concentration` | Distributor market concentration |
| GET | `/api/v1/analytics/market-intelligence` | Market shares and state market profiles |
| GET | `/api/v1/analytics/power-outliers` | Statistical power outlier analysis |
| GET | `/api/v1/quality` | Dataset quality assessment |

### Global Analytics Filters

All analytics endpoints accept the following optional query parameters:

- `ufs`: one or more state codes.
- `modalidades`: one or more generation modalities.
- `classes_consumo`: one or more consumption classes.
- `distribuidoras`: one or more distributor codes.

Selections within the same dimension use OR logic; different dimensions are combined with AND logic. Parameters can be repeated to select multiple values. For example:

```text
/api/v1/analytics/national?ufs=SP&ufs=MG&modalidades=GERACAO_COMPARTILHADA
```

The filter options endpoint returns the available values from the current dataset. Dataset quality assessment intentionally runs against the full dataset and is not affected by analytics filters.


The market intelligence endpoint returns market shares by installed capacity and project count for states, modalities, and distributors. It also provides state profiles with territorial breadth, average project size, leading modality, and distributor concentration.

State profiles describe observed MMGD activity in the dataset. They are not penetration rates because the source does not provide the total number of consumers or municipalities as denominators.

Temporal analysis is based on immutable monthly snapshots of the complete processed ANEEL Parquet dataset. Each snapshot is stored under `data/snapshots/aneel_mmgd/AAAA-MM.parquet`, with a JSON metadata file containing capture time, row count, installed capacity, file size, and SHA-256. Run `python scripts/snapshot_aneel.py` after the monthly data ingestion and transformation to capture the current month. Existing snapshots are never overwritten unless `--replace` is explicitly used. The temporal API compares observed stock between available snapshots; these differences are not necessarily monthly new connections because cadastral corrections and removals can also change the stock. The historical series starts with the first snapshot collected by GridMind; no historical snapshots are fabricated.

The outlier endpoint also accepts:

- `min_group_size` (default: `30`, minimum: `1`).
- `extreme_threshold_kw` (default: `4000.0`, must be positive).

Interactive documentation is available at `/docs` (Swagger UI) and `/redoc`.

## Dashboard

The interactive dashboard is built with Streamlit and Plotly. It includes:

- **Overview:** national indicators, state comparisons, generation modalities, and market concentration.
- **Market:** distributor rankings, market shares, CR4, CR10, and HHI.
- **Generation:** analysis by modality and energy source.
- **Data Quality:** on-demand execution of dataset validation checks.

Global multi-select filters are available in the sidebar and apply to the Overview, Market, and Generation sections. The Data Quality section always evaluates the complete dataset.

## Installation

Requires Python 3.11 or newer.

Clone the repository and create a virtual environment:

```bash
git clone https://github.com/vmeazevedo/gridmind.git
cd gridmind

python -m venv .venv
```

Activate it:

**Windows PowerShell**
```powershell
.venv\\Scripts\\Activate.ps1
```

**Linux / macOS**
```bash
source .venv/bin/activate
```

Install the API, dashboard, and development dependencies:

```bash
python -m pip install -e ".[api,dashboard,dev]"
```

## Running the API

The API expects the processed ANEEL dataset at:

`data/processed/aneel_mmgd.parquet`

After generating the dataset through the ingestion and transformation pipeline, start the development server:

```bash
python -m uvicorn gridmind.api.app:app --reload
```

By default, the server is available at `http://127.0.0.1:8000`.

Check `http://127.0.0.1:8000/health` and open `http://127.0.0.1:8000/docs` for the interactive API documentation.

The API does not load or validate the dataset at startup. Dataset-dependent operations return HTTP 503 when the processed dataset is unavailable.

## Running the Dashboard

Start the API first, then launch Streamlit in a second terminal:

```bash
python -m streamlit run src/gridmind/dashboard/app.py
```

The dashboard is available at `http://localhost:8501` and connects to the API at `http://127.0.0.1:8000` by default.

To use a different API address, set the `GRIDMIND_API_URL` environment variable before starting the dashboard.

**Windows PowerShell**
```powershell
$env:GRIDMIND_API_URL = "http://127.0.0.1:8000"
python -m streamlit run src/gridmind/dashboard/app.py
```

**Linux / macOS**
```bash
export GRIDMIND_API_URL="http://127.0.0.1:8000"
python -m streamlit run src/gridmind/dashboard/app.py
```

## Running Tests

Run the complete test suite:

```bash
python -m pytest -q
```

Run tests with warnings treated as errors:

```bash
python -m pytest -q -W error
```

## Data Sources

The project prioritizes publicly available datasets from:

- ANEEL — Brazilian Electricity Regulatory Agency.
- ONS — Brazilian National System Operator.
- CCEE — Brazilian Chamber of Electric Energy Commercialization.

## Technology

### Current Stack

- Python 3.11+
- DuckDB
- Parquet
- FastAPI
- Streamlit
- Plotly
- Uvicorn
- Pydantic
- pytest
- HTTPX2 (HTTP test client)

### Planned Technologies

- Docker
- Open-weight language models
- Retrieval-Augmented Generation (RAG)

The technology stack may evolve as the project develops.

## Principles

- Source-available development.
- Public data only.
- Privacy-conscious data processing.
- Self-hosted by default.
- Low operational cost.
- Reproducible pipelines and deployments.
- No mandatory dependency on proprietary cloud services.

## Project Status

**Early development — ANEEL MMGD ingestion, transformation, analytics, data quality assessment, query engine, REST API, and interactive dashboard implemented.**

The initial data platform is operational, covering ingestion, processing, analytical queries, global analytics filters, quality assessment, API access, and interactive dashboard exploration.

Additional data sources, geographic visualizations, and AI capabilities remain under development.

## License

This project is licensed under the **MIT + No Claude License (MITNC-1.0)**.

This is a source-available license with additional restrictions. It is not an OSI-approved Open Source license.

See the [LICENSE](LICENSE) file for details.
