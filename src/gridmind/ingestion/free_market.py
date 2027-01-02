"""Read EPE's monthly consumption and consumer counts by market and state."""

import math
import unicodedata
from datetime import date, datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

import duckdb
from openpyxl import load_workbook

from gridmind.ingestion import sector


MONTHS = "JAN FEV MAR ABR MAI JUN JUL AGO SET OUT NOV DEZ".split()
STATES = {
    "RONDONIA": "RO", "ACRE": "AC", "AMAZONAS": "AM", "RORAIMA": "RR",
    "PARA": "PA", "AMAPA": "AP", "TOCANTINS": "TO", "MARANHAO": "MA",
    "PIAUI": "PI", "CEARA": "CE", "RIO GRANDE DO NORTE": "RN", "PARAIBA": "PB",
    "PERNAMBUCO": "PE", "ALAGOAS": "AL", "SERGIPE": "SE", "BAHIA": "BA",
    "MINAS GERAIS": "MG", "ESPIRITO SANTO": "ES", "RIO DE JANEIRO": "RJ",
    "SAO PAULO": "SP", "PARANA": "PR", "SANTA CATARINA": "SC",
    "RIO GRANDE DO SUL": "RS", "MATO GROSSO DO SUL": "MS", "MATO GROSSO": "MT",
    "GOIAS": "GO", "DISTRITO FEDERAL": "DF",
}
SHEETS = {
    "CONSUMO LIVRE POR UF": "consumo_livre_mwh",
    "CONSUMO CATIVO POR UF": "consumo_cativo_mwh",
    "CONSUMO POR UF": "consumo_total_mwh",
    "CONSUMIDORES LIVRES POR UF": "consumidores_livres",
    "CONSUMIDORES CATIVOS POR UF": "consumidores_cativos",
}


def read_sheet(sheet):
    # Rows 2, 5 and 6 contain units, years and month names. Row 7 is Brazil.
    rows = sheet.iter_rows(min_row=2, max_row=7 + len(STATES), values_only=True)
    title = str(next(rows)[0])
    unit = "Número de consumidores" if sheet.title.startswith("CONSUMIDORES") else "(MWh)"
    if unit not in title:
        raise ValueError(f"Unidade inesperada em {sheet.title}")
    next(rows)
    next(rows)
    years, months, totals = next(rows), next(rows), next(rows)
    if totals[0] != "TOTAL POR UF":
        raise ValueError(f"Total nacional ausente em {sheet.title}")

    state_rows = list(rows)
    columns = {}
    for index, raw in enumerate(totals[1:], 1):
        if raw in (None, "") and all(row[index] in (None, "") for row in state_rows):
            continue
        year = str(years[index])
        month = MONTHS.index(months[index]) + 1
        period = date(int(year.rstrip("*")), month, 1)
        if period in columns:
            raise ValueError(f"Mês duplicado em {sheet.title}: {period}")
        columns[period] = (index, "*" in year)

    values = {}
    for row in [totals, *state_rows]:
        name = unicodedata.normalize("NFD", str(row[0]).strip().upper())
        name = "".join(char for char in name if not unicodedata.combining(char))
        uf = "BR" if name == "TOTAL POR UF" else STATES[name]
        for period, (index, preliminary) in columns.items():
            key = period, uf
            if key in values:
                raise ValueError(f"UF duplicada em {sheet.title}: {uf}")
            raw = row[index]
            value = None if raw in (None, "") else float(raw)
            if value is not None and (not math.isfinite(value) or value < 0):
                raise ValueError(f"Valor inválido em {sheet.title}: {uf} {period}")
            values[key] = value, preliminary
    if not columns or len(values) != len(columns) * (len(STATES) + 1):
        raise ValueError(f"Cobertura incompleta em {sheet.title}")
    return values


def read_market(path: Path):
    workbook = load_workbook(path, read_only=True, data_only=True)
    try:
        sheets = [read_sheet(workbook[name]) for name in SHEETS]
    finally:
        workbook.close()
    if any(sheet.keys() != sheets[0].keys() for sheet in sheets[1:]):
        raise ValueError("Os meses e UFs das abas da EPE divergem")
    for key in sheets[0]:
        values, flags = zip(*(sheet[key] for sheet in sheets))
        yield (*key, *values, any(flags))


def ingest_market(files: list[Path] | None = None, *, destination: Path | None = None) -> int:
    processed = destination or sector.PROCESSED
    processed.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=processed) as temp:
        directory = Path(temp)
        if files is None:
            files = sector.download_files("epe", directory)
        if len(files) != 1:
            raise ValueError("Informe uma planilha da EPE")
        records = list(read_market(files[0]))
        output = directory / "epe_market.parquet"
        with duckdb.connect() as db:
            db.execute("""
                CREATE TABLE market (
                    period DATE, uf VARCHAR, consumo_livre_mwh DOUBLE,
                    consumo_cativo_mwh DOUBLE, consumo_total_mwh DOUBLE,
                    consumidores_livres DOUBLE, consumidores_cativos DOUBLE,
                    provisional BOOLEAN, PRIMARY KEY (period, uf)
                )
            """)
            db.executemany("INSERT INTO market VALUES (?, ?, ?, ?, ?, ?, ?, ?)", records)
            db.execute("""
                COPY (SELECT *, ?::TIMESTAMPTZ AS imported_at FROM market ORDER BY period DESC, uf)
                TO ? (FORMAT PARQUET)
            """, [datetime.now(timezone.utc), str(output)])
        output.replace(processed / output.name)
        return len(records)
