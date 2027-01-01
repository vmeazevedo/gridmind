# GridMind
<img width="1493" height="640" alt="logo" src="https://github.com/user-attachments/assets/3cc21a3d-3700-4664-8f5d-902177d74bc0" />

**Open intelligence for the Brazilian energy sector.**

GridMind is a source-available project designed to collect, process, analyze, and explore publicly available data from the Brazilian electricity sector.

The project combines data engineering, analytical modeling, and artificial intelligence to make energy-sector information more accessible, structured, and useful.

## Project Vision

Build a self-hosted intelligence platform for the Brazilian electricity sector, enabling users to explore public energy data through reproducible pipelines, analytical queries, APIs, and AI-powered interactions.

## Initial Scope

The first development milestone focuses on **Distributed Generation (MMGD)** in Brazil.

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
- Statistical power outlier detection using a stratified log-IQR methodology.

### Planned Capabilities

- Dedicated data quality assessment and reporting.
- Reusable analytical query layer.
- Query and exploration APIs.
- Integration with additional electricity-sector datasets.
- Interactive dashboards and geographic visualizations.
- AI-powered data exploration and regulatory knowledge retrieval.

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
- pytest

### Planned Technologies

- FastAPI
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

**Early development — MMGD ingestion, transformation, and analytical capabilities implemented.**

The initial analytics layer is operational, covering national indicators, regional and segment analysis, distributor market concentration, and statistical outlier detection.

Dedicated data quality reporting, APIs, dashboards, additional data sources, and AI capabilities remain under development.

## License

This project is licensed under the **MIT + No Claude License (MITNC-1.0)**.

This is a source-available license with additional restrictions. It is not an OSI-approved Open Source license.

See the [LICENSE](LICENSE) file for details.
