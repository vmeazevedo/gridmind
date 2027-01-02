import duckdb
import pytest

from gridmind.analytics.temporal import get_temporal_analysis


def _write_snapshot(path, rows):
    connection = duckdb.connect()
    try:
        connection.execute("""
            CREATE TABLE data (
                empreendimento_codigo VARCHAR,
                potencia_instalada_kw DOUBLE,
                uf VARCHAR,
                municipio_codigo VARCHAR,
                distribuidora_codigo VARCHAR
            )
        """)
        connection.executemany(
            "INSERT INTO data VALUES (?, ?, ?, ?, ?)",
            rows,
        )
        connection.execute("COPY data TO ? (FORMAT PARQUET)", [str(path)])
    finally:
        connection.close()


def test_daily_snapshots_are_preserved_and_compared(tmp_path):
    _write_snapshot(tmp_path / "2027-01-01.parquet", [
        ("A", 10.0, "SP", "1", "D1"),
        ("B", 20.0, "RJ", "2", "D2"),
    ])
    _write_snapshot(tmp_path / "2027-01-02.parquet", [
        ("A", 12.0, "SP", "1", "D1"),
        ("C", 8.0, "MG", "3", "D3"),
    ])

    report = get_temporal_analysis(tmp_path)

    assert report["quantidade_snapshots"] == 2
    assert report["quantidade_competencias"] == 1
    assert report["ultima_captura"] == "2027-01-02"
    assert len(report["serie"]) == 1
    assert report["serie"][0]["snapshot_id"] == "2027-01-02"

    comparison = report["comparacao_recente"]
    assert comparison["empreendimentos_adicionados"] == 1
    assert comparison["empreendimentos_removidos"] == 1
    assert comparison["empreendimentos_com_potencia_alterada"] == 1
    assert comparison["variacao_liquida_potencia_mw"] == pytest.approx(-0.01)


def test_monthly_snapshot_remains_compatible(tmp_path):
    _write_snapshot(tmp_path / "2027-01.parquet", [
        ("A", 10.0, "SP", "1", "D1"),
    ])

    report = get_temporal_analysis(tmp_path)

    assert report["status"] == "available"
    assert report["serie"][0]["mes"] == "2027-01"
    assert report["serie"][0]["total_empreendimentos"] == 1


def test_no_snapshots_returns_empty_report(tmp_path):
    report = get_temporal_analysis(tmp_path)
    assert report["status"] == "no_snapshots"
    assert report["serie"] == []
