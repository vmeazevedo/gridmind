import duckdb
import pytest

from gridmind.analytics.aneel import (
    get_national_summary,
    get_summary_by_state,
)


def create_parquet(path):
    connection = duckdb.connect()

    connection.execute(
        f"""
        COPY (
            SELECT
                '001' AS empreendimento_codigo,
                100.0 AS potencia_instalada_kw,
                '3550308' AS municipio_codigo,
                'SP' AS uf,
                'D1' AS distribuidora_codigo

            UNION ALL

            SELECT
                '002', 300.0, '3304557', 'RJ', 'D2'
        )
        TO '{path.as_posix()}'
        (FORMAT PARQUET)
        """
    )

    connection.close()


def test_get_national_summary_returns_correct_metrics(tmp_path):
    file_path = tmp_path / "analytics.parquet"
    create_parquet(file_path)

    result = get_national_summary(file_path)

    assert result["total_empreendimentos"] == 2
    assert result["potencia_total_mw"] == pytest.approx(0.4)
    assert result["potencia_media_kw"] == pytest.approx(200.0)
    assert result["municipios"] == 2
    assert result["estados"] == 2
    assert result["distribuidoras"] == 2


def test_get_national_summary_raises_when_file_is_missing(tmp_path):
    with pytest.raises(FileNotFoundError):
        get_national_summary(tmp_path / "missing.parquet")


def test_get_summary_by_state_returns_correct_metrics(tmp_path):
    file_path = tmp_path / "states.parquet"
    connection = duckdb.connect()

    connection.execute(
        f"""
        COPY (
            SELECT 'SP' AS uf, 100.0 AS potencia_instalada_kw
            UNION ALL
            SELECT 'SP', 300.0
            UNION ALL
            SELECT 'RJ', 200.0
        )
        TO '{file_path.as_posix()}'
        (FORMAT PARQUET)
        """
    )
    connection.close()

    result = get_summary_by_state(file_path)

    assert len(result) == 2
    assert result[0]["uf"] == "SP"
    assert result[0]["total_empreendimentos"] == 2
    assert result[0]["potencia_total_mw"] == pytest.approx(0.4)
    assert result[0]["potencia_media_kw"] == pytest.approx(200.0)
    assert result[1]["uf"] == "RJ"
    assert result[1]["total_empreendimentos"] == 1
    assert result[0]["potencia_total_mw"] > result[1]["potencia_total_mw"]

def test_get_summary_by_modality_returns_correct_metrics(tmp_path):
    file_path = tmp_path / "modalities.parquet"
    connection = duckdb.connect()

    connection.execute(
        f"""
        COPY (
            SELECT 'Geracao na propria UC' AS modalidade,
                   100.0 AS potencia_instalada_kw
            UNION ALL
            SELECT 'Geracao na propria UC', 300.0
            UNION ALL
            SELECT 'Compartilhada', 500.0
            UNION ALL
            SELECT 'Auto consumo remoto', 200.0
        )
        TO '{file_path.as_posix()}'
        (FORMAT PARQUET)
        """
    )
    connection.close()

    from gridmind.analytics.aneel import get_summary_by_modality

    result = get_summary_by_modality(file_path)

    assert len(result) == 3
    assert result[0]["modalidade"] == "Compartilhada"
    assert result[0]["total_empreendimentos"] == 1
    assert result[0]["potencia_total_mw"] == pytest.approx(0.5)
    assert result[1]["modalidade"] == "Geracao na propria UC"
    assert result[1]["total_empreendimentos"] == 2
    assert result[1]["potencia_total_mw"] == pytest.approx(0.4)
    assert result[1]["potencia_media_kw"] == pytest.approx(200.0)
    assert result[0]["potencia_total_mw"] > result[1]["potencia_total_mw"]
