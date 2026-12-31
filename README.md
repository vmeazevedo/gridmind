# GridMind

**Open intelligence for the Brazilian energy sector.**

GridMind is a source-available project designed to collect, process, analyze, and explore publicly available data from the Brazilian electricity sector.

The project combines data engineering, analytics, and artificial intelligence to make energy-sector information more accessible, structured, and useful.

## Project Vision

Build a self-hosted intelligence platform for the Brazilian electricity sector, enabling users to explore public energy data through reproducible pipelines, analytical queries, APIs, and AI-powered interactions.

## Initial Scope

The first development milestone focuses on **Distributed Generation (MMGD)** in Brazil.

Current capabilities:

- ANEEL public dataset ingestion through its CKAN API.
- Parquet dataset validation.
- Data transformation using DuckDB.
- Standardized analytical dataset generation.
- Data quality checks, including duplicate detection and sensitive-column exclusion.

Planned capabilities:

- Analytical models and indicators.
- Query and exploration APIs.
- Integration with additional electricity-sector datasets.
- AI-powered data exploration.

## Data Sources

The project prioritizes publicly available datasets from:

- ANEEL — Brazilian Electricity Regulatory Agency.
- ONS — Brazilian National System Operator.
- CCEE — Brazilian Chamber of Electric Energy Commercialization.

## Technology

Current stack:

- Python 3.11+
- DuckDB
- Parquet
- pytest

Planned technologies:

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

**Early development — MMGD ingestion and transformation pipelines implemented.**

The project is under active development. APIs, analytical models, and AI capabilities have not yet been implemented.

## License

This project is licensed under the **MIT + No Claude License (MITNC-1.0)**.

This is a source-available license with additional restrictions. It is not an OSI-approved Open Source license.

See the [LICENSE](LICENSE) file for details.
