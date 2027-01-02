import duckdb
import pytest

from gridmind.ingestion.aneel import validate_dataset


def test_validate_dataset_returns_metadata(tmp_path):
    file_path = tmp_path / "sample.parquet"

    connection = duckdb.connect()
    connection.execute("""
        COPY (
            SELECT
                1 AS CodEmpreendimento,
                'SP' AS SigUF,
                10.5 AS MdaPotenciaInstaladaKW
            UNION ALL
            SELECT
                2,
                'RJ',
                20.0
        )
        TO ?
        (FORMAT PARQUET)
    """, [str(file_path)])
    connection.close()

    result = validate_dataset(file_path)

    assert result["row_count"] == 2
    assert result["column_count"] == 3
    assert "SigUF" in result["columns"]


def test_validate_dataset_raises_when_file_is_missing(tmp_path):
    missing_file = tmp_path / "missing.parquet"

    with pytest.raises(FileNotFoundError):
        validate_dataset(missing_file)
