from pathlib import Path
from tempfile import TemporaryDirectory

import duckdb
import requests


DATASET_ID = "relacao-de-empreendimentos-de-geracao-distribuida"

API_URL = (
    "https://dadosabertos.aneel.gov.br/api/3/action/"
    f"package_show?id={DATASET_ID}"
)

RESOURCE_NAME = "empreendimento-geracao-distribuida.parquet"

RAW_DIR = Path("data/raw")
RAW_FILE = RAW_DIR / "aneel_mmgd.parquet"


def get_dataset_metadata() -> dict:
    response = requests.get(API_URL, timeout=30)
    response.raise_for_status()

    result = response.json()

    if not result.get("success"):
        raise RuntimeError("ANEEL API returned an unsuccessful response.")

    return result["result"]


def download_dataset(force: bool = False) -> Path:
    if RAW_FILE.is_file() and not force:
        return RAW_FILE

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

    RAW_DIR.mkdir(parents=True, exist_ok=True)

    with TemporaryDirectory(dir=RAW_DIR) as directory:
        staged = Path(directory) / RAW_FILE.name
        with requests.get(resource["url"], timeout=300, stream=True) as response:
            response.raise_for_status()
            with staged.open("wb") as output:
                for chunk in response.iter_content(1024 * 1024):
                    output.write(chunk)
        if not validate_dataset(staged)["row_count"]:
            raise ValueError("Empty ANEEL dataset")
        staged.replace(RAW_FILE)

    return RAW_FILE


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
