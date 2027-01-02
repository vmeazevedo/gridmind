import duckdb
import pytest

from gridmind.query import QueryEngine


def create_parquet(path):
    connection = duckdb.connect()
    try:
        destination = str(path.resolve()).replace("'", "''")
        connection.execute(
            f"COPY (SELECT 42 AS value) TO '{destination}' "
            "(FORMAT PARQUET)"
        )
    finally:
        connection.close()


def test_query_engine_executes_parameterized_parquet_query(tmp_path):
    source = tmp_path / "sample.parquet"
    create_parquet(source)

    with QueryEngine(source) as engine:
        result = engine.execute(
            "SELECT value FROM read_parquet(?)",
            [engine.source_parameter],
        ).fetchone()

    assert result == (42,)


def test_query_engine_uses_absolute_source_path(tmp_path):
    source = tmp_path / "sample.parquet"
    create_parquet(source)

    with QueryEngine(source) as engine:
        assert engine.source_parameter == str(source.resolve())


def test_query_engine_raises_when_source_is_missing(tmp_path):
    source = tmp_path / "missing.parquet"

    with pytest.raises(FileNotFoundError):
        with QueryEngine(source):
            pass


def test_query_engine_rejects_execution_outside_context(tmp_path):
    engine = QueryEngine(tmp_path / "sample.parquet")

    with pytest.raises(RuntimeError, match="with statement"):
        engine.execute("SELECT 1")


def test_query_engine_closes_connection_after_context(tmp_path):
    source = tmp_path / "sample.parquet"
    create_parquet(source)

    engine = QueryEngine(source)

    with engine:
        assert engine.execute("SELECT 1").fetchone() == (1,)

    assert engine._connection is None

    with pytest.raises(RuntimeError, match="with statement"):
        engine.execute("SELECT 1")

def test_query_engine_closes_connection_after_query_error(tmp_path):
    source = tmp_path / "sample.parquet"
    create_parquet(source)

    engine = QueryEngine(source)

    with pytest.raises(Exception):
        with engine:
            engine.execute("SELECT * FROM nonexistent_table")

    assert engine._connection is None


def test_query_engine_rejects_double_entry(tmp_path):
    source = tmp_path / "sample.parquet"
    create_parquet(source)

    engine = QueryEngine(source)

    with engine:
        with pytest.raises(RuntimeError, match="already open"):
            engine.__enter__()

    assert engine._connection is None

