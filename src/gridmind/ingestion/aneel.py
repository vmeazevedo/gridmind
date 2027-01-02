from pathlib import Path
from tempfile import TemporaryDirectory

import duckdb

from gridmind.ingestion.http import fetch


DATASET_ID = "relacao-de-empreendimentos-de-geracao-distribuida"

API_URL = (
    "https://dadosabertos.aneel.gov.br/api/3/action/"
    f"package_show?id={DATASET_ID}"
)

RESOURCE_NAME = "empreendimento-geracao-distribuida.parquet"

RAW_DIR = Path("data/raw")
RAW_FILE = RAW_DIR / "aneel_mmgd.parquet"


def get_dataset_metadata() -> dict:
    result = fetch(API_URL, timeout=30)

    if not result.get("success"):
        raise RuntimeError("ANEEL API returned an unsuccessful response.")

    return result["result"]


def download_dataset(force: bool = False, *, destination: Path | None = None) -> Path:
    target = destination or RAW_FILE
    if target.is_file() and not force:
        return target

    metadata = get_dataset_metadata()

    resource = next(
        (
            item
            for item in metadata["resources"]
            if item["name"] == RESOURCE_NAME
        ),
        None,
    )

    if resource is None:
        raise RuntimeError(f"Resource not found: {RESOURCE_NAME}")

    target.parent.mkdir(parents=True, exist_ok=True)

    with TemporaryDirectory(dir=target.parent) as directory:
        staged = Path(directory) / target.name
        fetch(resource["url"], timeout=300, destination=staged)
        if not validate_dataset(staged)["row_count"]:
            raise ValueError("Empty ANEEL dataset")
        staged.replace(target)

    return target


def validate_dataset(file_path: Path = RAW_FILE) -> dict:
    if not file_path.exists():
        raise FileNotFoundError(file_path)

    connection = duckdb.connect()

    try:
        file = str(file_path.resolve())

        row_count = connection.execute(
            "SELECT COUNT(*) FROM read_parquet(?)",
            [file],
        ).fetchone()[0]

        columns = connection.execute(
            "DESCRIBE SELECT * FROM read_parquet(?)",
            [file],
        ).fetchall()

        return {
            "file": str(file_path),
            "row_count": row_count,
            "column_count": len(columns),
            "columns": [column[0] for column in columns],
        }
    finally:
        connection.close()
