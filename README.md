# GridMind
<img width="1493" height="640" alt="logo" src="https://github.com/user-attachments/assets/3cc21a3d-3700-4664-8f5d-902177d74bc0" />

**Open intelligence for the Brazilian energy sector.**

GridMind is a source-available project designed to collect, process, analyze, and explore publicly available data from the Brazilian electricity sector.

## Project Vision

Build a self-hosted intelligence platform for the Brazilian electricity sector, enabling users to explore public energy data through reproducible pipelines, analytical queries, APIs, dashboards, and AI-powered interactions.

## Current Capabilities

- ANEEL public dataset ingestion through its CKAN API.
- Data validation, Parquet generation, DuckDB transformations and analytical models.
- National and state-level indicators; modality, energy source, consumption class and distributor analysis.
- Cross-dimensional analytics, market shares, CR4, CR10 and HHI.
- Statistical power outlier detection using stratified log-IQR.
- Dataset quality assessment and versioned REST API.
- Eight-section NiceGUI dashboard with global filters, dark visual system, Plotly charts and data tables.
- Interactive API documentation through OpenAPI, Swagger UI and ReDoc.

## API

The API is built with FastAPI. The processed dataset is expected at \`data/processed/aneel_mmgd.parquet\`.

| Method | Endpoint | Description |
|---|---|---|
| GET | \`/health\` | API health check |
| GET | \`/api/v1/analytics/filters\` | Available global filter values |
| GET | \`/api/v1/analytics/national\` | National indicators |
| GET | \`/api/v1/analytics/states\` | Indicators by state |
| GET | \`/api/v1/analytics/modalities\` | Indicators by modality |
| GET | \`/api/v1/analytics/states/modalities\` | State and modality |
| GET | \`/api/v1/analytics/distributors\` | Indicators by distributor |
| GET | \`/api/v1/analytics/energy-sources\` | Indicators by energy source |
| GET | \`/api/v1/analytics/consumption-classes\` | Indicators by consumption class |
| GET | \`/api/v1/analytics/consumption-classes/modalities\` | Consumption class and modality |
| GET | \`/api/v1/analytics/states/consumption-classes\` | State and consumption class |
| GET | \`/api/v1/analytics/distributors/modalities\` | Distributor and modality |
| GET | \`/api/v1/analytics/market-concentration\` | Distributor market concentration |
| GET | \`/api/v1/analytics/market-intelligence\` | Market shares and state profiles |
| GET | \`/api/v1/analytics/power-outliers\` | Statistical power outliers |
| GET | \`/api/v1/analytics/temporal\` | Monthly snapshot series |
| GET | \`/api/v1/analytics/geography\` | Geographic analytics |
| GET | \`/api/v1/quality\` | Dataset quality assessment |

All analytics endpoints accept optional repeated parameters: \`ufs\`, \`modalidades\`, \`classes_consumo\`, and \`distribuidoras\`. Selections within a dimension use OR logic; dimensions are combined with AND logic. Quality assessment always evaluates the complete dataset.

## Installation

Requires Python 3.11 or newer.

\`\`\`powershell
git clone https://github.com/vmeazevedo/gridmind.git
cd gridmind
python -m venv .venv
.venv\\Scripts\\Activate.ps1
python -m pip install -e ".[api,dashboard,dev]"
\`\`\`

## Running the API

\`\`\`powershell
python -m uvicorn gridmind.api.app:app --reload
\`\`\`

The API is available at \`http://127.0.0.1:8000\`. Dataset-dependent endpoints require the processed ANEEL Parquet file.

## Running the Dashboard

Start the API first, then launch the NiceGUI dashboard in a second terminal:

\`\`\`powershell
$env:GRIDMIND_API_URL = "http://127.0.0.1:8000"
python -m gridmind.dashboard.app
\`\`\`

The dashboard opens at \`http://127.0.0.1:8501\`. Configure \`GRIDMIND_API_URL\`, \`GRIDMIND_DASHBOARD_HOST\`, or \`GRIDMIND_DASHBOARD_PORT\` as needed. The API remains an independent FastAPI service.

## Tests

\`\`\`powershell
python -m pytest -q
\`\`\`

## Technology

Python 3.11+, DuckDB, Parquet, FastAPI, NiceGUI, Plotly, Uvicorn and pytest.

## Principles

- Public data only and privacy-conscious processing.
- Self-hosted by default and low operational cost.
- Reproducible pipelines and deployments.
- No mandatory dependency on proprietary cloud services.

## License

This project is licensed under the **MIT + No Claude License (MITNC-1.0)**. This is a source-available license with additional restrictions and is not an OSI-approved Open Source license. See [LICENSE](LICENSE).
