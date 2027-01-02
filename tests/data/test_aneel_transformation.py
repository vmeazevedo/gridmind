import duckdb
import pytest

from gridmind.transformation.aneel import validate_processed_dataset


def create_parquet(path, query):
    connection = duckdb.connect()
    connection.execute(
        f"COPY ({query}) TO '{path.as_posix()}' (FORMAT PARQUET)"
    )
    connection.close()


def test_validate_processed_dataset_returns_metadata(tmp_path):
    file_path = tmp_path / "valid.parquet"

    create_parquet(
        file_path,
        """
        SELECT 1 AS empreendimento_codigo, 'SP' AS uf
        UNION ALL
        SELECT 2, 'RJ'
        """,
    )

    result = validate_processed_dataset(file_path)

    assert result["row_count"] == 2
    assert result["empreendimentos_unicos"] == 2
    assert result["column_count"] == 2
    assert result["status"] == "OK"


def test_validate_processed_dataset_rejects_duplicates(tmp_path):
    file_path = tmp_path / "duplicates.parquet"

    create_parquet(
        file_path,
        """
        SELECT 1 AS empreendimento_codigo
        UNION ALL
        SELECT 1
        """,
    )

    with pytest.raises(ValueError, match="Duplicate"):
        validate_processed_dataset(file_path)


def test_validate_processed_dataset_rejects_sensitive_columns(tmp_path):
    file_path = tmp_path / "sensitive.parquet"

    create_parquet(
        file_path,
        """
        SELECT
            1 AS empreendimento_codigo,
            '12345678900' AS NumCPFCNPJ
        """,
    )

    with pytest.raises(ValueError, match="Sensitive columns"):
        validate_processed_dataset(file_path)


def test_validate_processed_dataset_rejects_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        validate_processed_dataset(tmp_path / "missing.parquet")
