import duckdb
import pytest

from gridmind.analytics.temporal import get_temporal_analysis


def _write_snapshot(path, rows):
    connection = duckdb.connect()
    try:
        connection.execute(
            """
            CREATE TABLE data (
                empreendimento_codigo VARCHAR,
                potencia_instalada_kw DOUBLE,
                uf VARCHAR,
                municipio_codigo VARCHAR,
                distribuidora_codigo VARCHAR
            )
            """
        )
        connection.executemany(
            "INSERT INTO data VALUES (?, ?, ?, ?, ?)",
            rows,
        )
        connection.execute(
            "COPY data TO ? (FORMAT PARQUET)",
            [str(path)],
        )
    finally:
        connection.close()


def test_temporal_analysis_compares_full_monthly_snapshots(tmp_path):
    _write_snapshot(
        tmp_path / "2026-11.parquet",
        [
            ("A", 10.0, "SP", "1", "D1"),
            ("B", 20.0, "RJ", "2", "D2"),
        ],
    )
    _write_snapshot(
        tmp_path / "2026-12.parquet",
        [
            ("A", 12.0, "SP", "1", "D1"),
            ("B", 20.0, "RJ", "2", "D2"),
            ("C", 8.0, "MG", "3", "D3"),
        ],
    )

    report = get_temporal_analysis(tmp_path)

    assert report["status"] == "available"
    assert report["quantidade_snapshots"] == 2
    assert report["primeiro_snapshot"] == "2026-11"
    assert report["ultimo_snapshot"] == "2026-12"

    first, latest = report["serie"]
    assert first["total_empreendimentos"] == 2
    assert first["potencia_total_mw"] == 0.03
    assert first["variacao_empreendimentos"] is None

    assert latest["total_empreendimentos"] == 3
    assert latest["potencia_total_mw"] == 0.04
    assert latest["variacao_empreendimentos"] == 1
    assert latest["variacao_potencia_mw"] == pytest.approx(0.01)


def test_temporal_analysis_without_snapshots(tmp_path):
    report = get_temporal_analysis(tmp_path)

    assert report["status"] == "no_snapshots"
    assert report["quantidade_snapshots"] == 0
    assert report["serie"] == []
