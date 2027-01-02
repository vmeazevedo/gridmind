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
- NiceGUI dashboard with MMGD filters, public sector indicators, Plotly charts and data tables.
- Interactive API documentation through OpenAPI, Swagger UI and ReDoc.

## Public sector indicators

Run from the repository root after installation. The **Fontes públicas** dashboard
page and the sources API read local Parquet files in `data/processed`.

| ID | Publication | Indicator |
|---|---|---|
| `ccee` | [CCEE PLD](https://dadosabertos.ccee.org.br/dataset/pld_media_mensal) | Monthly average price per submarket in R$/MWh |
| `ons` | [ONS Carga Mensal](https://dados.ons.org.br/dataset/carga-mensal) | Monthly average load per subsystem in MW, excluding zero placeholders |
| `epe` | [EPE Consumo](https://www.epe.gov.br/pt/publicacoes-dados-abertos/publicacoes/consumo-de-energia-eletrica) | National monthly consumption in MWh, total and four classes. Asterisks mark preliminary values |
| `aneel_siga` | [ANEEL SIGA](https://dadosabertos.aneel.gov.br/dataset/siga-sistema-de-informacoes-de-geracao-da-aneel) | Inspected capacity in kW for operating plants by principal state on the publication date |

```powershell
python scripts/ingest_sector.py all
python scripts/ingest_sector.py ons
python scripts/ingest_sector.py ccee --files data/raw/pld_media_mensal_2025.csv data/raw/pld_media_mensal_2026.csv
```

Each successful import replaces the corresponding series. Include all desired years
when importing CCEE files locally. The automatic CCEE importer requests all CSV
resources in the public catalog. If the portal returns HTTP 403, use official CSVs
obtained through authorized access. Local imports also support ONS and SIGA CSVs
and the EPE workbook. A failed import preserves the previous file. The batch
continues with the other sources and exits with code 1 if any import failed.

Monthly dates use the first of the reference month. The EPE total already includes
the individual classes. Each series has its own coverage and units. Open Energy
is planned for a future phase subject to API availability and explicit consent.

## Free-market analytics

The **Mercado livre** page uses the [EPE monthly consumption workbook](https://www.epe.gov.br/pt/publicacoes-dados-abertos/publicacoes/consumo-de-energia-eletrica).
Refresh the five state-level sheets from the project root with either command.

```powershell
python scripts/ingest_sector.py epe_market
python scripts/ingest_sector.py epe_market --files data/raw/consumo_epe.xlsx
```

The `all` batch includes this import. The importer writes
`data/processed/epe_market.parquet` using the national row and 27 individual
states for each month. Asterisks in the workbook mark preliminary periods.
Coverage can lag the national class series. The dashboard defaults to the latest
month shared by all five sheets. Select Brazil or a UF, a reference month and a
history length. The regional selector narrows the state comparison.

- `GET /api/v1/analytics/free-market?uf=SP&period=2025-01&months=24` returns a
  monthly series and a comparison of all UFs for that month. Defaults are
  `BR`, the latest month and 24 observations (range 1–120).
- Free-market consumption share uses the published consumption total. Consumer
  share uses free consumers divided by free plus captive consumers. Average
  consumption is monthly MWh per consumer in the same segment.
- Net changes measure the difference in consumer stocks against the preceding
  month or the same month one year earlier. Individual migrations cannot be
  inferred from the net change. Consumption growth uses the prior year's month
  as the percentage base. The annual change in share uses percentage points.
  Missing inputs and zero denominators produce null indicators.
- `GET /api/v1/quality/free-market` checks missing values, energy balance,
  fractional counts, consumption with zero customers, state sums against
  published national values and gaps in the calendar. The **Qualidade** page
  lists counts and examples. The importer preserves missing cells and rejects
  duplicate keys, negative or non-finite figures and inconsistent sheet coverage
  before replacing the previous dataset.

## API

Use `GET /api/v1/sources` for the catalog, units and local availability.
`GET /api/v1/sources/{source}?periods=12` returns the latest 1–120 reference
periods with all categories and UTC import time. Unknown or unavailable sources return 404.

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
