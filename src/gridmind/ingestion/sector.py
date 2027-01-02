"""Import public electricity indicators into independent local Parquet files."""

import csv
import math
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

import duckdb
import requests
from openpyxl import load_workbook


PROCESSED = Path("data/processed")
CCEE_HOST = "https://dadosabertos.ccee.org.br"


@dataclass(frozen=True)
class Source:
    title: str
    unit: str
    dimension: str
    page: str
    download: str | None = None


SOURCES = {
    "ccee": Source(
        "CCEE · PLD médio mensal", "R$/MWh", "Submercado",
        f"{CCEE_HOST}/dataset/pld_media_mensal",
    ),
    "ons": Source(
        "ONS · Carga mensal", "MW médios", "Subsistema",
        "https://dados.ons.org.br/dataset/carga-mensal",
        "https://ons-aws-prod-opendata.s3.amazonaws.com/dataset/carga_energia_me/CARGA_MENSAL.csv",
    ),
    "epe": Source(
        "EPE · Consumo mensal nacional", "MWh", "Classe",
        "https://www.epe.gov.br/pt/publicacoes-dados-abertos/publicacoes/consumo-de-energia-eletrica",
        "https://www.epe.gov.br/sites-pt/publicacoes-dados-abertos/publicacoes/Documents/"
        "CONSUMO%20MENSAL%20DE%20ENERGIA%20EL%C3%89TRICA%20POR%20CLASSE.xlsx",
    ),
    "aneel_siga": Source(
        "ANEEL · SIGA · Potência fiscalizada em operação", "kW", "UF principal",
        "https://dadosabertos.aneel.gov.br/dataset/siga-sistema-de-informacoes-de-geracao-da-aneel",
        "https://dadosabertos.aneel.gov.br/dataset/6d90b77c-c5f5-4d81-bdec-7bc619494bb9/"
        "resource/11ec447d-698d-4ab8-977f-b424d5deee6a/download/siga-empreendimentos-geracao.csv",
    ),
}


def download_files(source: str, directory: Path) -> list[Path]:
    urls = [SOURCES[source].download]
    if source == "ccee":
        catalog = requests.get(
            f"{CCEE_HOST}/api/3/action/package_show?id=pld_media_mensal", timeout=30
        )
        catalog.raise_for_status()
        urls = [
            resource["url"] for resource in catalog.json()["result"]["resources"]
            if resource["format"].upper() == "CSV"
            and resource["name"].lower().startswith("pld_media_mensal_")
        ]
    paths = []
    for index, url in enumerate(urls):
        path = directory / f"{index}.{'xlsx' if source == 'epe' else 'csv'}"
        with requests.get(url, stream=True, timeout=120) as response:
            response.raise_for_status()
            with path.open("wb") as output:
                for block in response.iter_content(1024 * 256):
                    output.write(block)
        paths.append(path)
    return paths


def csv_rows(path: Path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        delimiter = ";" if ";" in stream.readline() else ","
        stream.seek(0)
        yield from csv.DictReader(stream, delimiter=delimiter, strict=True)


def number(raw: str) -> float:
    value = float(raw.replace(",", "."))
    if not math.isfinite(value):
        raise ValueError(f"Invalid value: {raw}")
    return value


def ccee_rows(path: Path):
    for row in csv_rows(path):
        period = datetime.strptime(row["MES_REFERENCIA"], "%Y%m").date()
        yield period, row["SUBMERCADO"].strip(), number(row["PLD_MEDIA_MES"]), False


def ons_rows(path: Path):
    for row in csv_rows(path):
        period = date.fromisoformat(row["din_instante"]).replace(day=1)
        value = number(row["val_cargaenergiamwmed"])
        # The ONS file includes future months with zero load.
        if value != 0:
            yield period, row["id_subsistema"].strip(), value, False


def siga_rows(path: Path):
    totals = defaultdict(float)
    for row in csv_rows(path):
        if row["DscFaseUsina"] == "Operação":
            day = date.fromisoformat(row["DatGeracaoConjuntoDados"])
            totals[day, row["SigUFPrincipal"].strip()] += number(row["MdaPotenciaFiscalizadaKw"])
    for (day, state), value in totals.items():
        yield day, state, round(value, 6), False


def epe_rows(path: Path):
    workbook = load_workbook(path, read_only=True, data_only=True)
    try:
        for sheet in ("TOTAL", "RESIDENCIAL", "INDUSTRIAL", "COMERCIAL", "OUTROS"):
            label = "TOTAL BRASIL" if sheet == "TOTAL" else f"TOTAL {sheet}"
            found = False
            years = months = ()
            for index, row in enumerate(workbook[sheet].values):
                if index == 1 and "(MWh)" not in str(row[0]):
                    raise ValueError(f"Unexpected unit in {sheet}")
                if row[0] == label:
                    found = True
                    if months[1:13] != tuple("JAN FEV MAR ABR MAI JUN JUL AGO SET OUT NOV DEZ".split()):
                        raise ValueError(f"Unexpected month columns in {sheet}")
                    for month, value in enumerate(row[1:13], 1):
                        if value in (None, ""):
                            continue
                        year = str(years[month])
                        yield date(int(year.rstrip("*")), month, 1), sheet, float(value), "*" in year
                years, months = months, row
            if not found:
                raise ValueError(f"Missing {label}")
    finally:
        workbook.close()


READERS = {"ons": ons_rows, "ccee": ccee_rows, "aneel_siga": siga_rows, "epe": epe_rows}


def ingest(source: str, files: list[Path] | None = None) -> int:
    reader = READERS[source]
    PROCESSED.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=PROCESSED) as temp:
        directory = Path(temp)
        if files is None:
            files = download_files(source, directory)
        records = []
        for path in files:
            rows = list(reader(path))
            if not rows:
                raise ValueError(f"No observations in {path.name}")
            records.extend(rows)
        if not records:
            raise ValueError(f"No resources found for {source}")
        if any(not label or not math.isfinite(value) for _, label, value, _ in records):
            raise ValueError(f"Invalid observation in {source}")
        parquet = directory / "series.parquet"
        with duckdb.connect() as db:
            db.execute("""
                CREATE TABLE series (
                    period DATE, category VARCHAR, value DOUBLE, provisional BOOLEAN,
                    PRIMARY KEY (period, category)
                )
            """)
            db.executemany("INSERT INTO series VALUES (?, ?, ?, ?)", records)
            db.execute("""
                COPY (SELECT *, ?::TIMESTAMPTZ AS imported_at FROM series
                      ORDER BY period DESC, category)
                TO ? (FORMAT PARQUET)
            """, [datetime.now(timezone.utc), str(parquet)])
        parquet.replace(PROCESSED / f"{source}.parquet")
        return len(records)
